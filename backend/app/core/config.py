from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # App
    APP_NAME: str = "RAG Research Assistant"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = ""
    
    # AWS
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_BUCKET_NAME: str = ""
    AWS_REGION: str = "us-east-1"
    
    # OpenRouter
    OPENROUTER_API_KEY: str = ""
    OPENROUTER_MODEL: str = "poolside/laguna-xs-2.1:free"
        
    # Chroma
    CHROMA_HOST: str = "localhost"
    CHROMA_PORT: int = 8001
    CHROMA_PERSIST_DIR: str = "./chroma/data"  


    # Auth / JWT
    SECRET_KEY: str = ""                  
    ALGORITHM: str = "HS256"                
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60   # how long a login session lasts

    class Config:
        env_file = ".env"

# Single instance used across the app
settings = Settings()