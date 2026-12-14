# RAG Research Assistant

RAG Research Assistant is a web application for asking questions about PDF documents. It extracts text from uploaded PDFs, retrieves relevant passages for each question, and uses those passages to generate answers with page-level source references.

## What it does

- Lets users create an account, sign in, and manage their documents.
- Accepts PDF uploads up to 10 MB.
- Extracts text page by page and splits it into overlapping chunks.
- Generates embeddings for document chunks and stores them for semantic search.
- Answers questions using relevant passages from the selected document.
- Shows the source passages, document name, and page number alongside answers.
- Saves chat history for each document.
- Lets users delete documents and their associated chat and search data.

The application is designed to answer from the uploaded document context. When the retrieved content does not contain an answer, it returns a fallback instead of intentionally filling in missing information.

## Architecture

The application has a Next.js frontend and a FastAPI backend.

    Browser
      |
      v
    Next.js frontend
      |
      v
    FastAPI API
      |-- PostgreSQL: users, document records, chat history
      |-- Amazon S3: uploaded PDF files
      |-- PyMuPDF: page-level text extraction
      |-- Sentence Transformers: text embeddings
      |-- ChromaDB: vector storage and similarity search
      |-- LLM provider: answer generation from retrieved passages

### Document ingestion

When a user uploads a PDF, the backend validates the file, stores it in S3, extracts text with PyMuPDF, and splits the text into overlapping chunks while retaining page numbers. The chunks are embedded with `sentence-transformers/all-MiniLM-L6-v2` and stored in ChromaDB with document metadata. PostgreSQL stores the document record and its relationship to the user.

### Question answering

For each question, the backend verifies that the selected document belongs to the signed-in user. It embeds the question, searches ChromaDB for the three most relevant chunks from that document, and passes those passages to the configured language model. The response includes the answer and source passages with page references. Questions and answers are saved as chat history in PostgreSQL.

### Data storage

- **PostgreSQL** stores user accounts, document metadata, and chat messages.
- **Amazon S3** stores the original uploaded PDFs.
- **ChromaDB** stores chunk text, embeddings, and metadata used for retrieval.

Deleting a document also attempts to remove its PDF from S3, its chunks from ChromaDB, and its associated chat messages.

## Technology

| Layer | Technologies |
| --- | --- |
| Frontend | Next.js, React, TypeScript |
| API | FastAPI, Python |
| Relational data | PostgreSQL, SQLAlchemy, Alembic |
| File storage | Amazon S3 |
| PDF processing | PyMuPDF |
| Embeddings | Sentence Transformers, `all-MiniLM-L6-v2` |
| Vector search | ChromaDB |
| Answer generation | Configured LLM API |

## Design principles

- **Document-grounded responses:** Answers are generated from passages retrieved from the selected PDF.
- **Source transparency:** Responses include the passages and page numbers used to produce them.
- **User-scoped documents:** API operations check document ownership against the authenticated user.
- **Persistent conversations:** Chat history is stored per document so users can return to prior questions.
- **Clear separation of responsibilities:** The frontend handles the user experience, while the API coordinates authentication, document processing, retrieval, persistence, and answer generation.

## Project structure

    backend/
      app/
        core/       # Configuration, authentication, and shared dependencies
        models/     # Database models and API schemas
        routers/    # Authentication, upload, chat, and document endpoints
        services/   # PDF processing, embeddings, vector search, storage, and LLM calls
      alembic/      # Database migrations

    frontend/
      src/
        app/        # Application pages
        components/ # Reusable interface components
        lib/        # API client, authentication context, and types
