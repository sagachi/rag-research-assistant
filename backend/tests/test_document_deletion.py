import os
import tempfile
from types import SimpleNamespace

# Set safe values before importing app modules. Importing the vector store
# initializes Chroma, so point it at a temporary test directory.
_test_chroma_directory = tempfile.mkdtemp(prefix="rag-test-chroma-")

os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SECRET_KEY"] = "test-secret-key-for-document-deletion"
os.environ["CHROMA_PERSIST_DIR"] = _test_chroma_directory
os.environ["AWS_ACCESS_KEY_ID"] = "test-access-key"
os.environ["AWS_SECRET_ACCESS_KEY"] = "test-secret-key"
os.environ["AWS_REGION"] = "us-east-1"
os.environ["AWS_BUCKET_NAME"] = "test-bucket"

import pytest
from fastapi import HTTPException

from app.models.database import ChatMessage, Document
from app.routers import documents


class FakeQuery:
    def __init__(self, db, model):
        self.db = db
        self.model = model

    def filter(self, *conditions):
        return self

    def order_by(self, *conditions):
        return self

    def first(self):
        return self.db.document

    def all(self):
        return []

    def delete(self):
        self.db.chat_delete_attempted = True
        return 1


class FakeDB:
    def __init__(self, document):
        self.document = document
        self.deleted_document = None
        self.chat_delete_attempted = False
        self.commit_count = 0
        self.rollback_count = 0
        self.fail_commit = False

    def query(self, model):
        return FakeQuery(self, model)

    def delete(self, document):
        self.deleted_document = document

    def commit(self):
        self.commit_count += 1
        if self.fail_commit:
            raise RuntimeError("simulated database commit failure")

    def rollback(self):
        self.rollback_count += 1
        self.deleted_document = None
        self.chat_delete_attempted = False


def make_document():
    return SimpleNamespace(
        id=42,
        user_id=7,
        file_path="pdfs/evaluation-document.pdf",
    )


def make_user():
    return SimpleNamespace(id=7)


def test_delete_document_removes_storage_and_database_rows(monkeypatch):
    document = make_document()
    db = FakeDB(document)
    calls = []

    def delete_chunks(document_id):
        calls.append(("chroma", document_id))
        return True

    def delete_pdf(file_path):
        calls.append(("s3", file_path))
        return True

    monkeypatch.setattr(documents, "delete_document_chunks", delete_chunks)
    monkeypatch.setattr(documents, "delete_pdf_from_s3", delete_pdf)

    result = documents.delete_document(
        document_id=document.id,
        db=db,
        current_user=make_user(),
    )

    assert calls == [
        ("chroma", document.id),
        ("s3", document.file_path),
    ]
    assert db.chat_delete_attempted is True
    assert db.deleted_document is document
    assert db.commit_count == 1
    assert db.rollback_count == 0
    assert result == {"message": "Document 42 deleted successfully"}


def test_delete_document_keeps_database_rows_if_chroma_cleanup_fails(monkeypatch):
    document = make_document()
    db = FakeDB(document)
    calls = []

    def delete_chunks(document_id):
        calls.append(("chroma", document_id))
        raise RuntimeError("simulated Chroma failure")

    def delete_pdf(file_path):
        calls.append(("s3", file_path))
        return True

    monkeypatch.setattr(documents, "delete_document_chunks", delete_chunks)
    monkeypatch.setattr(documents, "delete_pdf_from_s3", delete_pdf)

    with pytest.raises(HTTPException) as exc_info:
        documents.delete_document(
            document_id=document.id,
            db=db,
            current_user=make_user(),
        )

    assert exc_info.value.status_code == 503
    assert calls == [
        ("chroma", document.id),
        ("s3", document.file_path),
    ]
    assert db.chat_delete_attempted is False
    assert db.deleted_document is None
    assert db.commit_count == 0


def test_delete_document_keeps_database_rows_if_s3_cleanup_fails(monkeypatch):
    document = make_document()
    db = FakeDB(document)
    calls = []

    def delete_chunks(document_id):
        calls.append(("chroma", document_id))
        return True

    def delete_pdf(file_path):
        calls.append(("s3", file_path))
        raise RuntimeError("simulated S3 failure")

    monkeypatch.setattr(documents, "delete_document_chunks", delete_chunks)
    monkeypatch.setattr(documents, "delete_pdf_from_s3", delete_pdf)

    with pytest.raises(HTTPException) as exc_info:
        documents.delete_document(
            document_id=document.id,
            db=db,
            current_user=make_user(),
        )

    assert exc_info.value.status_code == 503
    assert calls == [
        ("chroma", document.id),
        ("s3", document.file_path),
    ]
    assert db.chat_delete_attempted is False
    assert db.deleted_document is None
    assert db.commit_count == 0


def test_delete_document_rolls_back_if_database_commit_fails(monkeypatch):
    document = make_document()
    db = FakeDB(document)
    db.fail_commit = True

    monkeypatch.setattr(
        documents,
        "delete_document_chunks",
        lambda document_id: True,
    )
    monkeypatch.setattr(
        documents,
        "delete_pdf_from_s3",
        lambda file_path: True,
    )

    with pytest.raises(HTTPException) as exc_info:
        documents.delete_document(
            document_id=document.id,
            db=db,
            current_user=make_user(),
        )

    assert exc_info.value.status_code == 500
    assert db.chat_delete_attempted is False
    assert db.deleted_document is None
    assert db.commit_count == 1
    assert db.rollback_count == 1


def test_delete_document_returns_404_when_user_does_not_own_document(monkeypatch):
    db = FakeDB(document=None)

    def unexpected_cleanup(*args):
        raise AssertionError("storage cleanup should not run for a missing document")

    monkeypatch.setattr(documents, "delete_document_chunks", unexpected_cleanup)
    monkeypatch.setattr(documents, "delete_pdf_from_s3", unexpected_cleanup)

    with pytest.raises(HTTPException) as exc_info:
        documents.delete_document(
            document_id=42,
            db=db,
            current_user=make_user(),
        )

    assert exc_info.value.status_code == 404
    assert db.commit_count == 0