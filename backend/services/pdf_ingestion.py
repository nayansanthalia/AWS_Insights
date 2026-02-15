import os
import shutil
from fastapi import UploadFile
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.services.vector_store import add_documents_to_store

TEMP_DIR = "./backend/data/temp"

async def ingest_pdf(file: UploadFile):
    """
    Saves uploaded PDF, extracts text, chunks it, and stores embeddings in FAISS.
    """
    os.makedirs(TEMP_DIR, exist_ok=True)
    file_path = os.path.join(TEMP_DIR, file.filename)
    
    # Save file locally
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    try:
        # Load and Split
        loader = PyPDFLoader(file_path)
        pages = loader.load()
        
        if not pages:
            return {"status": "error", "detail": "Empty PDF"}

        # Splitter
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
        )
        
        chunks = text_splitter.split_documents(pages)
        
        # Add to FAISS
        add_documents_to_store(chunks)
        
        return {
            "filename": file.filename,
            "chunks_added": len(chunks),
            "status": "success"
        }
        
    finally:
        # Clean up
        if os.path.exists(file_path):
            os.remove(file_path)
