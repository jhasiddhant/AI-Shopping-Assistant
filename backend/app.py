from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import backend.services as services 
from backend.models import SearchRequest, ChatRequest, ChatResponse

app = FastAPI(
    title="E-commerce AI Agent API",
    description="APIs for product catalog, search, and a conversational AI agent."
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/products", tags=["Products"])
def get_all_products(limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0)):
    """API 1: Get all products from the catalog."""
    return services.get_all_products_from_db(limit=limit, offset=offset)

@app.post("/search", tags=["Search"])
def search_products(request: SearchRequest):
    """API 2: Search for products using semantic search."""
    return services.search_for_products(request.query)

@app.post("/chat", response_model=ChatResponse)
def chat_with_agent(request: ChatRequest):
    """API 3: Chat with the conversational AI agent."""
    response = services.process_chat_query(request.query)
    print("Chat response:", response)
    return ChatResponse(**response)

@app.get("/", tags=["Health"])
def read_root():
    return {"status": "API is running"}
