from fastapi import APIRouter, UploadFile, File, HTTPException
from backend.services.pdf_ingestion import ingest_pdf

router = APIRouter()

@router.post("/upload-pdf")
async def upload_pdf_endpoint(file: UploadFile = File(...)):
    """
    Uploads a PDF to the RAG Knowledge Base.
    Extracts text, chunks it, and stores embeddings in ChromaDB.
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
        
    try:
        result = await ingest_pdf(file)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
