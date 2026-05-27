# src/bot/rag_service.py
import os
import chromadb
from litellm import aembedding
from pathlib import Path

class RAGService:
    def __init__(self):
        self.embedding_model = os.getenv("LLM_EMBEDDING_MODEL", "mistral/mistral-embed")
        self.api_key = os.getenv("LLM_API_KEY")
        
        CURRENT_DIR = Path(__file__).parent.resolve() # src/bot/
        BACKEND_DIR = CURRENT_DIR.parent.parent      # backend/
        
        self.chroma_path = str(BACKEND_DIR / "chroma_db_storage")
        self.collection_name = "fleet_sops"
        
        self.chroma_client = chromadb.PersistentClient(path=self.chroma_path)
        self.collection = self.chroma_client.get_collection(name=self.collection_name)

    async def retrieve_context(self, query: str, top_k: int = 2) -> str:
        """Searches ChromaDB for the closest snippets matching the user query."""
        try:
            response = await aembedding(
                model=self.embedding_model,
                input=[query],
                api_key=self.api_key
            )
            query_vector = response.data[0]["embedding"]

            results = self.collection.query(
                query_embeddings=[query_vector],
                n_results=top_k
            )

            documents = results.get("documents", [[]])[0]
            if not documents:
                return "No matching reference manual clauses found in database."

            return "\n\n--- Document Snippet Reference ---\n".join(documents)

        except Exception as e:
            print(f"[RAG Database Error] Retrieval extraction aborted: {e}")
            return "No matching operational context records found inside database."