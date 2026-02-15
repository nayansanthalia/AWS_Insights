from langchain_ollama import ChatOllama

def get_llm():
    """
    Returns the configured ChatOllama instance.
    Uses 'llama3:latest' as requested.
    """
    return ChatOllama(model="llama3:latest", temperature=0.1, format="json")
