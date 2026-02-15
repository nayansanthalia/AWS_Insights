from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routes import analyze, upload, chat

app = FastAPI(
    title="AWS Insight Advisor API",
    description="SaaS-ready backend for AWS architecture recommendations.",
    version="2.0.0"
)

# CORS Configuration
# Allow frontend (localhost:3000, localhost:5173, etc.)
origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8080",
    "*" # For dev convenience
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register Routes
app.include_router(analyze.router, prefix="/api", tags=["Analysis"])
app.include_router(upload.router, prefix="/api", tags=["Knowledge Base"])
app.include_router(chat.router, prefix="/api", tags=["Chat Intake"])

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "aws-insight-advisor-backend",
        "version": "2.0.0"
    }

if __name__ == "__main__":
    import uvicorn
    # Run dev server
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
