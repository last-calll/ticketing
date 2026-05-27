# src/bot/ingest_docs.py
import os
import uuid
import time 
from pathlib import Path
from pypdf import PdfReader
from litellm import embedding
import chromadb

CURRENT_DIR = Path(__file__).parent.resolve()  # src/bot/
BACKEND_DIR = CURRENT_DIR.parent.parent       # backend/
TICKETING_DIR = BACKEND_DIR.parent             # ticketing/

PDF_PATH = str(TICKETING_DIR / "SOP-OPS-2026-V1.pdf")
CHROMA_PATH = str(BACKEND_DIR / "chroma_db_storage")
COLLECTION_NAME = "fleet_sops"
CHUNK_SIZE = 600      
CHUNK_OVERLAP = 100   

def extract_chunks_from_pdf(pdf_path: str, chunk_size: int, overlap: int) -> list[str]:
    """Reads a PDF file and breaks the text down into small semantic blocks."""
    print(f"Reading PDF contents from: {pdf_path}")
    reader = PdfReader(pdf_path)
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
        
    print(f"Extracted {len(chunks)} text chunks out of the document.")
    return chunks

def build_vector_database():
    """Generates embeddings for chunks and saves them cleanly into ChromaDB."""
    model = os.getenv("LLM_EMBEDDING_MODEL", "mistral/mistral-embed")
    api_key = os.getenv("LLM_API_KEY")
    
    if not api_key:
        raise ValueError("LLM_API_KEY environment variable is missing!")

    chunks = extract_chunks_from_pdf(PDF_PATH, CHUNK_SIZE, CHUNK_OVERLAP)
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    
    try:
        chroma_client.delete_collection(COLLECTION_NAME)
    except Exception:
        pass
        
    collection = chroma_client.create_collection(name=COLLECTION_NAME)
    print("Generating vector embeddings via LiteLLM...")
    
    # Process chunks in batches of 10 to reduce request frequency
    BATCH_SIZE = 10
    for i in range(0, len(chunks), BATCH_SIZE):
        batch_chunks = chunks[i:i + BATCH_SIZE]
        
        try:
            response = embedding(
                model=model,
                input=batch_chunks,
                api_key=api_key
            )
            
            # Extract and store vectors for every chunk inside the batch
            for j, data_item in enumerate(response.data):
                chunk_index = i + j
                vector = data_item["embedding"]
                
                collection.add(
                    embeddings=[vector],
                    documents=[batch_chunks[j]],
                    ids=[f"doc_chunk_{chunk_index}_{uuid.uuid4().hex[:6]}"]
                )
            
            print(f"Progress: Indexed chunks {i} to {min(i + BATCH_SIZE, len(chunks))} of {len(chunks)}")
            
            # Short sleep cooldown (1.5 seconds) to keep the API gateway happy
            time.sleep(1.5)
            
        except Exception as e:
            # If it still hits a rate limit, sleep longer and retry this batch once
            if "429" in str(e) or "RateLimitError" in type(e).__name__:
                print("⚠️ Hit rate limits. Cooling down for 10 seconds before retrying batch...")
                time.sleep(10)
                # Retry call
                response = embedding(model=model, input=batch_chunks, api_key=api_key)
                for j, data_item in enumerate(response.data):
                    chunk_index = i + j
                    collection.add(
                        embeddings=[data_item["embedding"]],
                        documents=[batch_chunks[j]],
                        ids=[f"doc_chunk_{chunk_index}_{uuid.uuid4().hex[:6]}"]
                    )
            else:
                raise e

    print(f"\n🎉 Success! Database successfully indexed. Data saved to '{CHROMA_PATH}'")

if __name__ == "__main__":
    build_vector_database()