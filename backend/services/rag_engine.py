import json
import re
import requests
from backend.services.vector_store import search_store
from backend.models.request_model import AnalyzeRequest
from backend.utils.prompt_templates import RAG_SYSTEM_PROMPT

OLLAMA_URL = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3"

def analyze_with_rag(request: AnalyzeRequest) -> dict:
    """
    Performs RAG-based analysis using FAISS + direct Ollama API call.
    """
    print(f"DEBUG [RAG]: Starting analysis for: {request.projectIdea[:80]}...")
    
    # 1) Formulate Search Query
    query = f"AWS architecture for {request.projectType} {request.projectIdea} with {request.budgetLevel} budget {request.scale} scale"
    
    # 2) Retrieve from FAISS
    try:
        docs = search_store(query, k=4)
        print(f"DEBUG [RAG]: Found {len(docs)} docs from vector store")
    except Exception as e:
        print(f"DEBUG [RAG]: Vector store search failed: {e}")
        docs = []
    
    if not docs:
        context = "No specific internal documents found. Use general AWS knowledge."
    else:
        context = "\n\n".join([f"[Source: {d.metadata.get('source', 'Unknown')}]\n{d.page_content}" for d in docs])
        
    # 3) Build prompt
    final_prompt = RAG_SYSTEM_PROMPT.format(
        context=context,
        question=f"Project: {request.projectIdea}\nType: {request.projectType}\nBudget: {request.budgetLevel}\nScale: {request.scale}"
    )
    
    # 4) Call Ollama directly (not LangChain)
    messages = [
        {"role": "system", "content": final_prompt},
        {"role": "user", "content": "Generate the AWS architecture recommendation as JSON."}
    ]
    
    try:
        print(f"DEBUG [RAG]: Calling Ollama for analysis...")
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "messages": messages,
                "stream": False,
                "format": "json",
                "options": {"temperature": 0.1}
            },
            timeout=120
        )
        print(f"DEBUG [RAG]: Ollama status: {response.status_code}")
        
        raw_response = response.json()["message"]["content"]
        print(f"DEBUG [RAG]: Raw response: {raw_response[:300]}...")
        
        # Parse JSON
        try:
            data = json.loads(raw_response)
        except json.JSONDecodeError:
            # Try to extract JSON from mixed text
            json_match = re.search(r'\{.*\}', raw_response, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group(0))
            else:
                raise ValueError("No JSON found in Ollama response")
        
        data["analysisMode"] = "RAG (Ollama + FAISS)"
        return data
        
    except Exception as e:
        print(f"DEBUG [RAG]: Error: {e}")
        # Return a valid fallback so the frontend never crashes
        return {
            "recommended_services": [
                {
                    "service": "Amazon EC2",
                    "reason": "General-purpose compute for your application.",
                    "alternatives": ["AWS Lambda", "AWS Fargate"],
                    "cost_implication": "Medium"
                },
                {
                    "service": "Amazon RDS",
                    "reason": "Managed relational database for your data.",
                    "alternatives": ["Amazon DynamoDB", "Amazon Aurora"],
                    "cost_implication": "Medium"
                },
                {
                    "service": "Amazon S3",
                    "reason": "Object storage for files and backups.",
                    "alternatives": ["Amazon EFS"],
                    "cost_implication": "Low"
                }
            ],
            "architecture_notes": f"Fallback architecture generated. Error during RAG analysis: {str(e)}",
            "scalability": "Auto Scaling Groups + Load Balancer recommended.",
            "security_considerations": "Use IAM roles, VPC, and Security Groups.",
            "confidence": "Low",
            "sources": [],
            "analysisMode": "RAG (Fallback)"
        }
