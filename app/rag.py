"""
RAG Pipeline — document ingestion and question answering.

Flow:
  Ingest: PDF bytes → text → chunks → Gemini embeddings → ChromaDB (per-user collection)
  Query:  question → embed → ChromaDB search → top-k chunks → Gemini 1.5 Flash → answer
"""

import os
import logging
import hashlib
from typing import Optional

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Lazy singletons — initialized on first use ────────────────────────────────
_chroma_client = None
_llm = None
_genai = None


def _get_genai():
    """Lazily configure and return the google.generativeai module."""
    global _genai
    if _genai is None:
        import google.generativeai as genai
        genai.configure(api_key=settings.gemini_api_key)
        _genai = genai
    return _genai


def _get_llm():
    """Lazily initialize Gemini 1.5 Flash model."""
    global _llm
    if _llm is None:
        from google.generativeai import GenerativeModel
        _get_genai()  # ensure configured
        _llm = GenerativeModel("gemini-1.5-flash")
    return _llm


def _get_chroma():
    """Lazily initialize ChromaDB persistent client."""
    global _chroma_client
    if _chroma_client is None:
        import chromadb
        from chromadb.config import Settings as ChromaSettings
        _chroma_client = chromadb.PersistentClient(
            path=settings.chroma_db_path,
            settings=ChromaSettings(anonymized_telemetry=False),
        )
    return _chroma_client


# ── Constants ─────────────────────────────────────────────────────────────────
CHUNK_SIZE = 500      # characters per chunk
CHUNK_OVERLAP = 60    # characters overlap between chunks
TOP_K = 5             # number of chunks to retrieve for context


# ── Helpers ───────────────────────────────────────────────────────────────────

def _collection_name(phone: str) -> str:
    """Each user gets their own ChromaDB collection."""
    # Sanitise phone number to a valid collection name
    return f"user_{phone.replace('+', '').replace('-', '')}"


def _chunk_text(text: str) -> list[str]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunks.append(text[start:end].strip())
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return [c for c in chunks if len(c) > 20]  # drop tiny trailing chunks


def _embed(texts: list[str]) -> list[list[float]]:
    """Generate embeddings using Gemini text-embedding-004."""
    genai = _get_genai()
    result = genai.embed_content(
        model="models/text-embedding-004",
        content=texts,
        task_type="retrieval_document",
    )
    return result["embedding"]


def _embed_query(text: str) -> list[float]:
    genai = _get_genai()
    result = genai.embed_content(
        model="models/text-embedding-004",
        content=text,
        task_type="retrieval_query",
    )
    return result["embedding"]


def _extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extract plain text from PDF bytes using PyMuPDF."""
    import fitz  # lazy import — PyMuPDF
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = [page.get_text() for page in doc]
    doc.close()
    return "\n".join(pages)


# ── Public API ────────────────────────────────────────────────────────────────

def ingest_document(phone: str, file_bytes: bytes, filename: str) -> int:
    """
    Chunk, embed, and store a document for a user.
    Returns the number of chunks stored.
    """
    # Extract text based on file type
    ext = os.path.splitext(filename)[-1].lower()
    if ext == ".pdf":
        text = _extract_text_from_pdf(file_bytes)
    else:
        # Treat as plain text (txt, md, etc.)
        text = file_bytes.decode("utf-8", errors="ignore")

    if not text.strip():
        raise ValueError("Could not extract any text from the document.")

    chunks = _chunk_text(text)
    logger.info(f"[RAG] {phone} | {filename} → {len(chunks)} chunks")

    # Get or create user's ChromaDB collection
    collection = _get_chroma().get_or_create_collection(
        name=_collection_name(phone),
        metadata={"hnsw:space": "cosine"},
    )

    # Build chunk IDs (hash of content for deduplication)
    ids = [hashlib.md5(chunk.encode()).hexdigest() for chunk in chunks]
    metadatas = [{"filename": filename, "chunk_index": i} for i, _ in enumerate(chunks)]

    # Embed in batches of 100 (Gemini API limit)
    all_embeddings = []
    batch_size = 100
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        all_embeddings.extend(_embed(batch))

    # Upsert into ChromaDB (idempotent)
    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=all_embeddings,
        metadatas=metadatas,
    )
    return len(chunks)


def answer_question(phone: str, question: str) -> str:
    """
    Retrieve relevant chunks for a user and generate an answer via Gemini.
    Returns the answer string, or a fallback message if no notes are uploaded.
    """
    collection_name = _collection_name(phone)

    # Check if user has any notes
    try:
        collection = _get_chroma().get_collection(name=collection_name)
    except Exception:
        return (
            "📚 You haven't uploaded any notes yet!\n\n"
            "Send me a *PDF* or *text file* of your notes/syllabus and I'll "
            "answer questions from it. 😊"
        )

    if collection.count() == 0:
        return (
            "📚 Your notes collection is empty! "
            "Send me a PDF to get started."
        )

    # Embed the query and search
    query_embedding = _embed_query(question)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(TOP_K, collection.count()),
        include=["documents", "metadatas"],
    )

    context_chunks = results["documents"][0]
    sources = list({m["filename"] for m in results["metadatas"][0]})
    context = "\n\n---\n\n".join(context_chunks)

    # Build prompt
    prompt = f"""You are a smart, friendly study assistant helping a college student.
Answer the question below using ONLY the provided notes as context.
If the answer is not found in the notes, say so honestly.
Keep answers concise, clear, and use bullet points or numbered lists where helpful.

=== NOTES ===
{context}

=== QUESTION ===
{question}

=== ANSWER ==="""

    response = _get_llm().generate_content(prompt)
    answer = response.text.strip()

    # Append source info
    source_line = f"\n\n📖 _Source: {', '.join(sources)}_"
    return answer + source_line


def delete_user_notes(phone: str) -> bool:
    """Delete all notes for a user (e.g., fresh start)."""
    try:
        _get_chroma().delete_collection(_collection_name(phone))
        return True
    except Exception:
        return False


def get_user_note_count(phone: str) -> int:
    """Returns the number of chunks stored for a user."""
    try:
        collection = _get_chroma().get_collection(_collection_name(phone))
        return collection.count()
    except Exception:
        return 0
