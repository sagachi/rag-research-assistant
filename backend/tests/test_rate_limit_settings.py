import json
import os
import subprocess
import sys

from app.core.config import Settings


def test_new_instrumentation_setting_defaults():
    config = Settings(_env_file=None, SECRET_KEY="settings-test-secret-key")

    assert config.EVAL_MODE is False
    assert config.CHUNK_SIZE == 512
    assert config.CHUNK_OVERLAP == 50
    assert config.TOP_K == 3
    assert config.LLM_TEMPERATURE == 0.1
    assert config.EMBEDDING_MODEL == "sentence-transformers/all-MiniLM-L6-v2"
    assert config.AUTH_REGISTER_RATE_LIMIT == "5/minute"
    assert config.AUTH_LOGIN_RATE_LIMIT == "5/minute"
    assert config.UPLOAD_RATE_LIMIT == "10/minute"
    assert config.CHAT_RATE_LIMIT == "20/minute"


def test_route_rate_limits_are_read_from_environment_at_import_time():
    child_env = os.environ.copy()
    child_env.update(
        {
            "DATABASE_URL": "sqlite://",
            "SECRET_KEY": "rate-limit-tests-secret-key",
            "AWS_ACCESS_KEY_ID": "test-access-key",
            "AWS_SECRET_ACCESS_KEY": "test-secret-key",
            "AWS_REGION": "us-east-1",
            "AWS_BUCKET_NAME": "test-bucket",
            "AUTH_REGISTER_RATE_LIMIT": "7/minute",
            "AUTH_LOGIN_RATE_LIMIT": "8/minute",
            "UPLOAD_RATE_LIMIT": "9/minute",
            "CHAT_RATE_LIMIT": "11/minute",
        }
    )
    script = r'''
import json, sys, types, tempfile, os
os.environ["CHROMA_PERSIST_DIR"] = tempfile.mkdtemp(prefix="rag-rate-limit-test-")
fake = types.ModuleType("app.services.embedder")
fake.EMBEDDING_MODEL_NAME = "test-embedding"
fake.embed_query = lambda question: [0.0]
fake.embed_chunks = lambda chunks: chunks
sys.modules["app.services.embedder"] = fake
from app.core.limiter import limiter
from app.main import app
expected = ("register", "login", "upload_pdf", "chat")
result = {}
for key, limits in limiter._route_limits.items():
    for name in expected:
        if key.endswith("." + name):
            result[name] = limits[0].limit.amount
print(json.dumps(result))
'''
    completed = subprocess.run(
        [sys.executable, "-c", script],
        env=child_env,
        capture_output=True,
        text=True,
        check=True,
    )

    result = json.loads(completed.stdout.strip().splitlines()[-1])
    assert result == {"register": 7, "login": 8, "upload_pdf": 9, "chat": 11}
