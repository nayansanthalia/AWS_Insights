import os
from langchain_community.vectorstores import FAISS
from langchain_ollama import OllamaEmbeddings

VECTOR_DB_PATH = "./backend/data/vectordb_faiss"

# Initialize embeddings once (lazy load if needed, but here is fine)
# Note: Ensure Ollama is running.
def get_embeddings():
    return OllamaEmbeddings(model="llama3:latest")

def add_documents_to_store(chunks):
    """
    Adds document chunks to FAISS index and saves to disk.
    """
    embeddings = get_embeddings()
    
    if os.path.exists(VECTOR_DB_PATH):
        # Load existing
        db = FAISS.load_local(VECTOR_DB_PATH, embeddings, allow_dangerous_deserialization=True)
        db.add_documents(chunks)
    else:
        # Create new
        db = FAISS.from_documents(chunks, embeddings)
    
    # Save
    db.save_local(VECTOR_DB_PATH)

def search_store(query, k=4):
    """
    Searches FAISS index for relevant documents.
    """
    if not os.path.exists(VECTOR_DB_PATH):
        return []
    
    embeddings = get_embeddings()
    try:
        db = FAISS.load_local(VECTOR_DB_PATH, embeddings, allow_dangerous_deserialization=True)
        return db.similarity_search(query, k=k)
    except Exception as e:
        print(f"Vector Store Error: {e}")
        return []
