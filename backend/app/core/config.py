from pydantic_settings import BaseSettings
from pydantic import field_validator

class Settings(BaseSettings):
    # App
    APP_NAME: str = "RAG Research Assistant"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"
    
    # Database
    DATABASE_URL: str = ""
    
    # AWS
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_BUCKET_NAME: str = ""
    AWS_REGION: str = "us-east-1"
    
    # OpenRouter
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = ""
    OPENROUTER_FALLBACK_MODEL: str = ""
    LLM_TEMPERATURE: float = 0.1
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"

    # Retrieval and ingestion
    CHUNK_SIZE: int = 512
    CHUNK_OVERLAP: int = 50
    TOP_K: int = 3
    EVAL_MODE: bool = False

    # Rate limits (SlowAPI values, read when each route module is imported)
    AUTH_REGISTER_RATE_LIMIT: str = "5/minute"
    AUTH_LOGIN_RATE_LIMIT: str = "5/minute"
    UPLOAD_RATE_LIMIT: str = "10/minute"
    CHAT_RATE_LIMIT: str = "20/minute"
        
    # Chroma
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_PERSIST_DIR: str = "./chroma/data"  


    # Auth / JWT
    SECRET_KEY: str = ""                  
    ALGORITHM: str = "HS256"                
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60   # how long a login session lasts

    ALLOWED_ORIGINS: str = "http://localhost:3000"

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_must_be_set(cls, value: str) -> str:
        if not value or len(value) < 16:
            raise ValueError(
                "SECRET_KEY must be set in .env and at least 16 characters long. "
                "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        return value

    class Config:
        env_file = ".env"

# Single instance used across the app
settings = Settings()
