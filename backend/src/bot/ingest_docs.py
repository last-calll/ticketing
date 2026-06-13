# src/bot/ingest_docs.py
import os
import uuid
import time
from pathlib import Path
from pypdf import PdfReader
from litellm import embedding
import psycopg2
from pgvector.psycopg2 import register_vector
from pgvector import Vector
from io import BytesIO
import asyncio
from src.s3_utils import get_s3_client, AWS_S3_BUCKET

CURRENT_DIR = Path(__file__).parent.resolve()  # src/bot/
BACKEND_DIR = CURRENT_DIR.parent.parent  # backend/
TICKETING_DIR = BACKEND_DIR.parent  # ticketing/

DEFAULT_PDF = str(TICKETING_DIR / "SOP-OPS-2026-V2.pdf")
CHUNK_SIZE = 600
CHUNK_OVERLAP = 100

async def _download_pdf_bytes_from_s3(s3_key: str) -> bytes:
    async with get_s3_client() as client:
        response = await client.get_object(Bucket=AWS_S3_BUCKET, Key=s3_key)
        body = response["Body"]
        return await body.read()


def extract_chunks_from_pdf(pdf_path: str | None, pdf_bytes: bytes | None, chunk_size: int, overlap: int) -> list[str]:
    if pdf_bytes is not None:
        print("[Ingest] Reading PDF from bytes stream")
        reader = PdfReader(BytesIO(pdf_bytes))
    elif pdf_path is not None:
        print(f"[Ingest] Reading PDF contents from: {pdf_path}")
        reader = PdfReader(pdf_path)
    else:
        raise ValueError("No PDF source provided for ingestion.")
    full_text = ""
    for page in reader.pages:
        text = page.extract_text()
        if text:
            full_text += text + "\n"

    chunks = []
    start = 0
    while start < len(full_text):
        end = start + chunk_size
        chunks.append(full_text[start:end])
        start += (chunk_size - overlap)

    print(f"[Ingest] Extracted {len(chunks)} text chunks.")
    return chunks

async def build_vector_database(pdf_path: str | None = None, pdf_bytes: bytes | None = None, s3_key: str | None = None):
    """Generate embeddings for chunks and persist them into Postgres+pgvector."""
    model = os.getenv("LLM_RAG_EMBEDDING_MODEL", os.getenv("LLM_EMBEDDING_MODEL", "mistral/mistral-embed"))
    api_key = os.getenv("LLM_API_KEY")
    database_url = os.getenv("DATABASE_URL")
    table_name = os.getenv("PGVECTOR_TABLE", "embeddings")

    if not api_key:
        raise ValueError("LLM_API_KEY environment variable is missing!")
    if not database_url:
        raise ValueError("DATABASE_URL environment variable is missing!")

    if s3_key is not None:
        pdf_bytes = await _download_pdf_bytes_from_s3(s3_key)
        pdf_path = None
    elif pdf_bytes is not None:
        pdf_path = None
    elif pdf_path is None:
        pdf_path = DEFAULT_PDF

    chunks = extract_chunks_from_pdf(pdf_path, pdf_bytes, CHUNK_SIZE, CHUNK_OVERLAP)

    conn = psycopg2.connect(database_url)
    register_vector(conn)
    cur = conn.cursor()

    BATCH_SIZE = 10
    created_table = False

    for i in range(0, len(chunks), BATCH_SIZE):
        batch_chunks = chunks[i:i + BATCH_SIZE]
        try:
            print(f"[Ingest] Requesting embeddings for chunks {i}..{i+len(batch_chunks)-1}")
            response = embedding(model=model, input=batch_chunks, api_key=api_key)

            # On first batch, create extension/table with the correct dimension
            if not created_table and response.data:
                dim = len(response.data[0]["embedding"])
                print(f"[Ingest] Creating table with vector dimension {dim}")
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                cur.execute(
                    f"""
                    CREATE TABLE IF NOT EXISTS {table_name} (
                        id TEXT PRIMARY KEY,
                        document TEXT,
                        embedding VECTOR({dim})
                    );
                    """
                )
                conn.commit()
                created_table = True

            # Insert vectors
            for j, data_item in enumerate(response.data):
                chunk_index = i + j
                vector = data_item["embedding"]
                if s3_key:
                    doc_id = f"{s3_key}#chunk_{chunk_index}"
                else:
                    doc_id = f"doc_chunk_{chunk_index}_{uuid.uuid4().hex[:6]}"
                doc_text = batch_chunks[j]
                cur.execute(
                    f"INSERT INTO {table_name} (id, document, embedding) VALUES (%s, %s, %s) ON CONFLICT (id) DO UPDATE SET document=EXCLUDED.document, embedding=EXCLUDED.embedding;",
                    (doc_id, doc_text, Vector(vector)),
                )

            conn.commit()
            print(f"[Ingest] Indexed chunks {i} to {min(i + BATCH_SIZE, len(chunks))} of {len(chunks)}")
            time.sleep(1.5)

        except Exception as e:
            # Simple retry logic for rate-limits
            if "429" in str(e) or "RateLimitError" in type(e).__name__:
                print("[Ingest] Rate limited; sleeping 10s then retrying batch.")
                time.sleep(10)
                response = embedding(model=model, input=batch_chunks, api_key=api_key)
                for j, data_item in enumerate(response.data):
                    chunk_index = i + j
                    if s3_key:
                        doc_id = f"{s3_key}#chunk_{chunk_index}"
                    else:
                        doc_id = f"doc_chunk_{chunk_index}_{uuid.uuid4().hex[:6]}"
                    cur.execute(
                        f"INSERT INTO {table_name} (id, document, embedding) VALUES (%s, %s, %s) ON CONFLICT (id) DO UPDATE SET document=EXCLUDED.document, embedding=EXCLUDED.embedding;",
                        (doc_id, batch_chunks[j], Vector(data_item["embedding"])),
                    )
                conn.commit()
            else:
                conn.rollback()
                raise e

    cur.close()
    conn.close()
    print(f"[Ingest] Success — indexed {len(chunks)} chunks into table '{table_name}'")

if __name__ == "__main__":
    build_vector_database()