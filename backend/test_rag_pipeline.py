# scripts/test_rag_pipeline.py
import os
import asyncio
import psycopg2
from pathlib import Path
import litellm
from litellm import aembedding, acompletion

# Ensure we can load local modules if run from root
import sys
sys.path.append(str(Path(__file__).resolve().parent.parent / "backend"))
sys.path.append(str(Path(__file__).resolve().parent.parent / "backend" / "src"))

# 1. Colors for beautiful terminal outputs
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
RESET = "\033[0m"

def log_success(msg): print(f"{GREEN}[✓] {msg}{RESET}")
def log_warn(msg): print(f"{YELLOW}[!] {msg}{RESET}")
def log_error(msg): print(f"{RED}[✗] {msg}{RESET}")

async def test_pipeline():
    print("=" * 60)
    print("STARTING RAG PIPELINE INTEGRATION HEALTH CHECK")
    print("=" * 60)

    # ----------------------------------------------------
    # PHASE 1: Env Variable Check
    # ----------------------------------------------------
    print("\n--- PHASE 1: Checking Environment Variables ---")
    db_url = os.getenv("DATABASE_URL")
    api_key = os.getenv("LLM_API_KEY")
    
    # Check our split model variables
    classify_model = os.getenv("LLM_MODEL_NAME", "mistral/mistral-small")
    rag_gen_model = os.getenv("LLM_RAG_GENERATION_MODEL")
    embed_model = os.getenv("LLM_EMBEDDING_MODEL", "mistral/mistral-embed")

    if not db_url:
        log_error("DATABASE_URL is missing!")
    else:
        log_success(f"Database URL detected (pointing to: {db_url.split('@')[-1]})")

    if not api_key:
        log_error("LLM_API_KEY is missing!")
    else:
        log_success("LLM API Key detected.")

    print(f"  - Embedding Model: {embed_model}")
    print(f"  - Classification Model: {classify_model}")
    
    if not rag_gen_model:
        log_warn("LLM_RAG_GENERATION_MODEL not found in .env! It falls back to default settings.")
    else:
        log_success(f"RAG Generation Model mapped explicitly to: {rag_gen_model}")

    # ----------------------------------------------------
    # PHASE 2: Database & Vector Extension Check
    # ----------------------------------------------------
    print("\n--- PHASE 2: Testing Postgres + pgvector Connection ---")
    try:
        conn = psycopg2.connect(db_url)
        with conn.cursor() as cur:
            # Check if pgvector extension exists
            cur.execute("SELECT extname FROM pg_extension WHERE extname = 'vector';")
            ext = cur.fetchone()
            if ext:
                log_success("Postgres connection live & 'pgvector' extension is successfully ENABLED.")
            else:
                log_warn("Postgres connected, but 'vector' extension isn't enabled. Run: CREATE EXTENSION IF NOT EXISTS vector;")
            
            # Check if embeddings table exists
            table_name = os.getenv("PGVECTOR_TABLE", "embeddings")
            cur.execute(f"SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_name = '{table_name}');")
            if cur.fetchone()[0]:
                cur.execute(f"SELECT COUNT(*) FROM {table_name};")
                count = cur.fetchone()[0]
                log_success(f"Target table '{table_name}' found containing {count} indexed document chunks.")
            else:
                log_warn(f"Table '{table_name}' doesn't exist yet. It will be built upon your first PDF upload ingestion.")
        conn.close()
    except Exception as e:
        log_error(f"Database connectivity check failed: {e}")

    # ----------------------------------------------------
    # PHASE 3: LiteLLM API & Model Split Functionality Check
    # ----------------------------------------------------
    print("\n--- PHASE 3: Testing Embedding + Generation Closures ---")
    test_query = "What are the core operational support ticket procedures?"
    
    try:
        print(f"Testing remote embedding generation with: {embed_model}...")
        emb_resp = await aembedding(model=embed_model, input=[test_query], api_key=api_key)
        vector_len = len(emb_resp.data[0]["embedding"])
        log_success(f"Embedding generated successfully. Vector length: {vector_len} dimensions.")
    except Exception as e:
        log_error(f"Embedding generation API failed: {e}")

    try:
        target_model = rag_gen_model if rag_gen_model else classify_model
        print(f"Testing RAG Chat completion context processing with: {target_model}...")
        
        chat_resp = await acompletion(
            model=target_model,
            messages=[
                {"role": "system", "content": "You are a helpful assistant validating an API pipeline."},
                {"role": "user", "content": "Respond with the word 'Success' if you can read this."}
            ],
            api_key=api_key,
            max_tokens=10
        )
        output = chat_resp.choices[0].message.content.strip()
        log_success(f"LLM Chat response verified: '{output}'")
    except Exception as e:
        log_error(f"LLM Chat compilation connection failed: {e}")

    print("\n" + "=" * 60)
    print("HEALTH CHECK COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    # Ensure event loop runs cleanly
    asyncio.run(test_pipeline())