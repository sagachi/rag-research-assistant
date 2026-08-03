from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.models.database import init_db
from app.routers import upload, chat, documents, auth


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="A RAG-powered PDF research assistant with source transparency",
    version="1.0.0"
)

# CORS middleware (allows the Next.js frontend to talk to this backend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)   
app.include_router(upload.router)
app.include_router(chat.router)
app.include_router(documents.router)

# Create database tables on startup
@app.on_event("startup")
def on_startup():
    init_db()

# Health check endpoint — confirms the server is running
@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "app": settings.APP_NAME
    }

# Root endpoint
@app.get("/")
def root():
    return {"message": "Welcome to the RAG Research Assistant API"}