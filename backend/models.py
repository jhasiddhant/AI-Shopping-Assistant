from pydantic import BaseModel
from typing import List, Optional

class SearchRequest(BaseModel):
    query: str

class ChatRequest(BaseModel):
    query: str

class Product(BaseModel):
    id: Optional[int] = None
    name: Optional[str] = None
    price: Optional[int] = None
    ratings: Optional[float] = None
    no_of_ratings: Optional[str] = None
    link: Optional[str] = None
    main_category: Optional[str] = None
    sub_category: Optional[str] = None

class ChatResponse(BaseModel):
    message: str
    products: List[Product] = []