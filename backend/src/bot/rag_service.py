# src/bot/rag_service.py
import os
import psycopg2
from pgvector.psycopg2 import register_vector
from pgvector import Vector
from litellm import aembedding

class RAGService:
    def __init__(self):
        # Use explicit RAG-specific model if provided
        self.embedding_model = os.getenv(
            "LLM_RAG_EMBEDDING_MODEL",
            os.getenv("LLM_EMBEDDING_MODEL", "mistral/mistral-embed"),
        )
        self.api_key = os.getenv("LLM_API_KEY")
        self.database_url = os.getenv("DATABASE_URL")
        self.table_name = os.getenv("PGVECTOR_TABLE", "embeddings")

        if not self.database_url:
            raise ValueError("DATABASE_URL environment variable is required for pgvector storage.")

    async def retrieve_context(self, query: str, top_k: int = 2) -> str:
        """Query Postgres+pgvector for nearest document chunks and return concatenated snippets."""
        try:
            print(f"[RAG] Generating query embedding for: {query[:80]!r}")
            response = await aembedding(model=self.embedding_model, input=[query], api_key=self.api_key)
            query_vector = response.data[0]["embedding"]
            print(f"[RAG] Query embedding length: {len(query_vector)}")

            with psycopg2.connect(self.database_url) as conn:
                register_vector(conn)
                with conn.cursor() as cur:
                    cur.execute(
                        f"SELECT document FROM {self.table_name} ORDER BY embedding <-> %s LIMIT %s;",
                        (Vector(query_vector), top_k),
                    )
                    rows = cur.fetchall()
            documents = [r[0] for r in rows] if rows else []

            if not documents:
                print("[RAG] No documents found for query.")
                return "No matching reference manual clauses found in database."

            print(f"[RAG] Retrieved {len(documents)} documents.")
            return "\n\n--- Document Snippet Reference ---\n".join(documents)

        except Exception as e:
            print(f"[RAG Database Error] Retrieval aborted: {e}")
            return "No matching operational context records found inside database."