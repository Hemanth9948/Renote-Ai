# ReNote RAG API

A backend service that allows users to upload documents (PDF/TXT) and chat with them using a RAG (Retrieval-Augmented Generation) pipeline.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up environment variables
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# 3. Install PostgreSQL Database in the system

# 4 . Set the password and edit in DataBase Url in the .env file.
 
# 5. Run the server
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Interactive docs at `http://127.0.0.1:8000/docs`.

## API Endpoints

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| GET | `/` | Health check | No |
| POST | `/api/auth/register` | Register a new user | No |
| POST | `/api/auth/login` | Login and get JWT token | No |
| GET | `/api/auth/me` | Get current user profile | Yes |
| POST | `/api/documents/upload` | Upload a PDF or TXT file | Yes |
| GET | `/api/documents/` | List user's documents | Yes |
| GET | `/api/documents/{id}` | Get document details | Yes |
| DELETE | `/api/documents/{id}` | Delete a document | Yes |
| POST | `/api/chat/` | Ask a question against documents | Yes |
| GET | `/api/chat/history` | Get chat history | Yes |

## Testing

Import `postman_collection.json` into Postman. The collection includes auto-extraction of the JWT token on login.

**Workflow:**
1. Register → Login (token auto-saved)
2. Upload a document (PDF or TXT)
3. Ask questions via the chat endpoint

## Design Decisions

**FastAPI** — Async-ready, automatic OpenAPI docs, Pydantic validation, and excellent performance.

**SQLite + SQLAlchemy** — Zero-config database suitable for local development. SQLAlchemy ORM keeps the code clean and makes it easy to swap to PostgreSQL later.

**ChromaDB (embedded)** — Lightweight vector database that runs in-process with no external dependencies. Persists to disk, supports metadata filtering for per-document queries.

**sentence-transformers (all-MiniLM-L6-v2)** — Free, fast, local embedding model (~80MB). Produces 384-dim vectors with good semantic quality. No API costs, low latency (~10ms per embedding).

**Claude Haiku (claude-haiku-4-5-20251001)** — Cheapest and fastest Claude model for answer generation. Keeps per-query cost under $0.001 while maintaining high quality.

**JWT (Bearer tokens)** — Stateless authentication using python-jose. Simple, standard, and works well for API-first backends.

**Per-user vector collections** — Each user gets their own ChromaDB collection, enforcing data isolation at the storage level rather than just at the query level.

## Project Structure

```
├── main.py                  # FastAPI app entrypoint
├── app/
│   ├── config.py            # Settings via pydantic-settings
│   ├── database.py          # SQLAlchemy engine & session
│   ├── models.py            # DB models (User, Document, ChatHistory)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── auth.py              # Password hashing & JWT utilities
│   ├── dependencies.py      # FastAPI dependencies (auth guard)
│   ├── routers/
│   │   ├── auth.py          # /api/auth/* endpoints
│   │   ├── documents.py     # /api/documents/* endpoints
│   │   └── chat.py          # /api/chat/* endpoints
│   └── services/
│       ├── document_processor.py  # Text extraction & chunking
│       ├── vector_store.py        # ChromaDB operations
│       └── rag.py                 # LLM answer generation
├── requirements.txt
├── .env.example
└── postman_collection.json
```
