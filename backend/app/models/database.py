from sqlalchemy import create_engine, Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
from app.core.config import settings

# Create the database engine using the URL from .env
engine = create_engine(settings.DATABASE_URL)

# Each model class will inherit from this Base
Base = declarative_base()

# Session factory (create database sessions in endpoints)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ----------------------------
# Table 1: Documents
# Stores info about each uploaded PDF
# ----------------------------
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)        # Original PDF filename
    file_path = Column(String, nullable=False)       # S3 path where PDF is stored
    chunk_count = Column(Integer, default=0)         # How many chunks it was split into
    upload_date = Column(DateTime, default=datetime.utcnow)

    # One document can have many chat messages
    messages = relationship("ChatMessage", back_populates="document")


# ----------------------------
# Table 2: Chat Messages
# Stores the conversation history per document
# ----------------------------
class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    role = Column(String, nullable=False)            # "user" or "assistant"
    content = Column(String, nullable=False)         # The message text
    created_at = Column(DateTime, default=datetime.utcnow)

    # Link back to the parent document
    document = relationship("Document", back_populates="messages")


# ----------------------------
# Dependency (used in FastAPI endpoints)
# Opens a DB session, yields it, then closes it
# ----------------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------
# Creates all tables in the database
# Run this once to initialize the schema
# ----------------------------
def init_db():
    Base.metadata.create_all(bind=engine)