import os
import sys
import tempfile
import types

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "instrumentation-tests-secret-key")
os.environ.setdefault("CHROMA_PERSIST_DIR", tempfile.mkdtemp(prefix="rag-eval-test-"))
os.environ.setdefault("AWS_ACCESS_KEY_ID", "test-access-key")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "test-secret-key")
os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("AWS_BUCKET_NAME", "test-bucket")

# Importing the real embedder downloads a model at module load. Route tests use
# deterministic embeddings and never need network access or model weights.
fake_embedder = types.ModuleType("app.services.embedder")
fake_embedder.EMBEDDING_MODEL_NAME = "test-embedding-model"
fake_embedder.embed_query = lambda question: [0.1, 0.2, 0.3]
fake_embedder.embed_chunks = lambda chunks: chunks
sys.modules["app.services.embedder"] = fake_embedder

from fastapi import FastAPI
from fastapi.testclient import TestClient
from types import SimpleNamespace

from app.core.config import settings
from app.core.dependencies import get_current_user
from app.core.limiter import limiter
from app.models.database import Document, get_db
from app.routers import chat as chat_router
from app.services import llm, pdf_processor, vector_store


class FakeQuery:
    def filter(self, *conditions):
        return self

    def first(self):
        return SimpleNamespace(id=9, user_id=4, filename="report.pdf")


class FakeDB:
    def __init__(self):
        self.added = []

    def query(self, model):
        return FakeQuery()

    def add(self, row):
        self.added.append(row)

    def commit(self):
        pass


def make_client():
    app = FastAPI()
    app.state.limiter = limiter
    app.include_router(chat_router.router)
    app.dependency_overrides[get_db] = lambda: FakeDB()
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        id=4, email="eval@example.test"
    )
    return TestClient(app)


def chunks_with_metadata():
    return [
        {
            "text": "A report states revenue was 42 million.",
            "page_number": 2,
            "filename": "report.pdf",
            "chunk_index": 5,
            "distance": 0.12,
            "chunk_size": 640,
            "chunk_overlap": 80,
            "embedding_model": "stored-embedding-model",
        },
        {
            "text": "A second supporting passage.",
            "page_number": 3,
            "filename": "report.pdf",
            "chunk_index": 6,
            "distance": 0.2,
            "chunk_size": 640,
            "chunk_overlap": 80,
            "embedding_model": "stored-embedding-model",
        },
    ]


def configure_chat(monkeypatch, chunks):
    monkeypatch.setattr(chat_router, "search_chunks", lambda **kwargs: chunks)
    monkeypatch.setattr(chat_router, "get_document_chunks", lambda document_id: chunks)
    monkeypatch.setattr(
        chat_router,
        "generate_answer",
        lambda question, retrieved: _answer_result(),
    )


async def _answer_result():
    return {
        "answer": "Revenue was 42 million.",
        "source_passage": 1,
        "model_used": "primary-model",
        "fallback_used": False,
        "prompt_tokens": 120,
        "completion_tokens": 9,
    }


def test_default_response_omits_debug_and_uses_normal_top_k(monkeypatch):
    settings.EVAL_MODE = False
    chunks = chunks_with_metadata()
    configure_chat(monkeypatch, chunks)
    client = make_client()

    response = client.post(
        "/chat/",
        json={"document_id": 9, "question": "What was revenue?", "force_top_k": True},
    )

    assert response.status_code == 200
    assert "debug" not in response.json()
    assert response.json()["answer"] == "Revenue was 42 million."


def test_debug_response_contains_chunks_usage_timings_and_stored_config(monkeypatch):
    settings.EVAL_MODE = True
    chunks = chunks_with_metadata()
    configure_chat(monkeypatch, chunks)
    client = make_client()

    response = client.post(
        "/chat/?debug=true",
        json={"document_id": 9, "question": "What was revenue?"},
    )

    assert response.status_code == 200
    debug = response.json()["debug"]
    assert debug["retrieval_mode"] == "top_k"
    assert debug["k"] == 2
    assert debug["retrieved_chunks"][0] == {
        "chunk_index": 5,
        "filename": "report.pdf",
        "page_number": 2,
        "text": "A report states revenue was 42 million.",
        "distance": 0.12,
    }
    assert debug["selected_chunk_index"] == 5
    assert debug["model_used"] == "primary-model"
    assert debug["fallback_used"] is False
    assert debug["prompt_tokens"] == 120
    assert debug["completion_tokens"] == 9
    assert debug["retrieval_ms"] >= 0
    assert debug["llm_ms"] >= 0
    assert debug["total_ms"] >= debug["llm_ms"]
    assert debug["config"] == {
        "chunk_size": 640,
        "chunk_overlap": 80,
        "embedding_model": "stored-embedding-model",
        "primary_model": settings.OPENROUTER_MODEL,
        "temperature": settings.LLM_TEMPERATURE,
        "metadata_fallback": False,
    }


def test_force_top_k_skips_document_wide_heuristic_only_in_eval_mode(monkeypatch):
    settings.EVAL_MODE = True
    chunks = chunks_with_metadata()
    calls = {"search": 0, "wide": 0}
    monkeypatch.setattr(chat_router, "search_chunks", lambda **kwargs: (calls.__setitem__("search", calls["search"] + 1) or chunks))
    monkeypatch.setattr(chat_router, "get_document_chunks", lambda document_id: (calls.__setitem__("wide", calls["wide"] + 1) or chunks))
    monkeypatch.setattr(chat_router, "generate_answer", lambda question, retrieved: _answer_result())
    client = make_client()

    response = client.post(
        "/chat/?debug=true",
        json={"document_id": 9, "question": "List all projects", "force_top_k": True},
    )

    assert response.status_code == 200
    assert response.json()["debug"]["retrieval_mode"] == "top_k"
    assert calls == {"search": 1, "wide": 0}


def test_document_wide_mode_and_missing_metadata_fallback(monkeypatch):
    settings.EVAL_MODE = True
    old_chunk = {
        "text": "A legacy stored chunk.",
        "page_number": 1,
        "filename": "legacy.pdf",
        "chunk_index": 0,
        "distance": None,
        "chunk_size": None,
        "chunk_overlap": None,
        "embedding_model": None,
    }
    configure_chat(monkeypatch, [old_chunk])
    client = make_client()

    response = client.post(
        "/chat/?debug=true",
        json={"document_id": 9, "question": "List all projects"},
    )

    assert response.status_code == 200
    debug = response.json()["debug"]
    assert debug["retrieval_mode"] == "document_wide"
    assert debug["retrieved_chunks"][0]["distance"] is None
    assert debug["config"]["metadata_fallback"] is True
    assert debug["config"]["chunk_size"] == settings.CHUNK_SIZE
    assert debug["config"]["chunk_overlap"] == settings.CHUNK_OVERLAP


def test_debug_parameter_is_ignored_when_eval_mode_is_disabled(monkeypatch):
    settings.EVAL_MODE = False
    configure_chat(monkeypatch, chunks_with_metadata())
    client = make_client()

    response = client.post(
        "/chat/?debug=true",
        json={"document_id": 9, "question": "List all projects"},
    )

    assert response.status_code == 200
    assert "debug" not in response.json()


def test_chunking_uses_environment_settings_when_not_overridden(monkeypatch):
    monkeypatch.setattr(settings, "CHUNK_SIZE", 8)
    monkeypatch.setattr(settings, "CHUNK_OVERLAP", 2)

    assert pdf_processor.chunk_text("abcdefghijklmn") == [
        "abcdefgh",
        "ghijklmn",
        "mn",
    ]


def test_upload_metadata_records_chunk_and_embedding_config(monkeypatch):
    class FakeCollection:
        def add(self, **kwargs):
            self.added = kwargs

    collection = FakeCollection()
    monkeypatch.setattr(vector_store, "collection", collection)
    monkeypatch.setattr(settings, "CHUNK_SIZE", 700)
    monkeypatch.setattr(settings, "CHUNK_OVERLAP", 90)
    monkeypatch.setattr(settings, "EMBEDDING_MODEL", "embedding-for-test")

    vector_store.store_chunks(
        [
            {
                "text": "chunk body",
                "page_number": 2,
                "chunk_index": 3,
                "embedding": [0.1, 0.2],
            }
        ],
        document_id=25,
        filename="report.pdf",
    )

    assert collection.added["metadatas"][0] == {
        "document_id": 25,
        "filename": "report.pdf",
        "page_number": 2,
        "chunk_index": 3,
        "chunk_size": 700,
        "chunk_overlap": 90,
        "embedding_model": "embedding-for-test",
    }


def test_llm_returns_usage_model_and_fallback_metadata_and_uses_temperature(monkeypatch):
    calls = []

    class FakeResponse:
        def __init__(self, status_code):
            self.status_code = status_code
            self.text = "simulated primary failure"

        def json(self):
            return {
                "model": "fallback-model",
                "choices": [
                    {
                        "message": {
                            "content": "ANSWER:\nFound it.\n\nSOURCE_PASSAGE:\n1"
                        },
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 31, "completion_tokens": 4},
            }

    class FakeAsyncClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def post(self, url, **kwargs):
            calls.append(kwargs["json"])
            return FakeResponse(502 if len(calls) == 1 else 200)

    monkeypatch.setattr(llm.httpx, "AsyncClient", FakeAsyncClient)
    monkeypatch.setattr(settings, "OPENROUTER_MODEL", "primary-model")
    monkeypatch.setattr(settings, "OPENROUTER_FALLBACK_MODEL", "fallback-model")
    monkeypatch.setattr(settings, "LLM_TEMPERATURE", 0.0)

    import asyncio

    result = asyncio.run(
        llm.generate_answer(
            "What is stated?",
            [{"text": "Found it.", "page_number": 1, "filename": "a.pdf"}],
        )
    )

    assert len(calls) == 2
    assert calls[0]["temperature"] == calls[1]["temperature"] == 0.0
    assert result["model_used"] == "fallback-model"
    assert result["fallback_used"] is True
    assert result["prompt_tokens"] == 31
    assert result["completion_tokens"] == 4
