import os
import chromadb # Use the main module to access PersistentClient

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def get_chroma_client(persist_path="rag_db"):
    if not os.path.isabs(persist_path):
        abs_path = os.path.join(BASE_DIR, persist_path)
        if os.path.exists(abs_path):
            persist_path = abs_path
    # Modern ChromaDB persistence
    return chromadb.PersistentClient(path=persist_path)

def get_collection(client, name="admission"):
    return client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"}
    )