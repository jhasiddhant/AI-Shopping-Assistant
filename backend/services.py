import requests
import re
import random
import time
import unicodedata
import nltk
import os

_nltk_data_dir = os.path.join(os.path.dirname(__file__), '..', 'nltk_data')
nltk.data.path.insert(0, _nltk_data_dir)

for resource in ['tokenizers/punkt', 'corpora/wordnet']:
    try:
        nltk.data.find(resource)
    except LookupError:
        nltk.download(resource.split('/')[-1], download_dir=_nltk_data_dir, quiet=True)

from nltk.stem import WordNetLemmatizer
from nltk.corpus import wordnet

from .config import (
    supabase, qdrant, embedding_model, QDRANT_COLLECTION_NAME,
    GROQ_KEY, GROQ_URL
)

lemmatizer = WordNetLemmatizer()

CATEGORY_MAPPING = [
    ("accessories", "Bags & Luggage"), ("accessories", "Fashion & Silver Jewellery"),
    ("accessories", "Gold & Diamond Jewellery"), ("accessories", "Handbags & Clutches"),
    ("accessories", "Jewellery"), ("accessories", "Sunglasses"), ("accessories", "Watches"),
    ("appliances", "Air Conditioners"), ("appliances", "All Appliances"),
    ("appliances", "Heating & Cooling Appliances"), ("appliances", "Kitchen & Home Appliances"),
    ("appliances", "Refrigerators"), ("appliances", "Washing Machines"),
    ("bags & luggage", "Backpacks"), ("bags & luggage", "Rucksacks"),
    ("bags & luggage", "Suitcases & Trolley Bags"), ("bags & luggage", "Travel Accessories"),
    ("bags & luggage", "Travel Duffles"), ("bags & luggage", "Wallets"),
    ("beauty & health", "Beauty & Grooming"), ("beauty & health", "Diet & Nutrition"),
    ("beauty & health", "Health & Personal Care"), ("beauty & health", "Household Supplies"),
    ("beauty & health", "Luxury Beauty"), ("beauty & health", "Make-up"),
    ("beauty & health", "Personal Care Appliances"), ("beauty & health", "Value Bazaar"),
    ("car & motorbike", "All Car & Motorbike Products"), ("car & motorbike", "Car & Bike Care"),
    ("car & motorbike", "Car Accessories"), ("car & motorbike", "Car Electronics"),
    ("car & motorbike", "Car Parts"), ("car & motorbike", "Motorbike Accessories & Parts"),
    ("grocery & gourmet foods", "All Grocery & Gourmet Foods"),
    ("grocery & gourmet foods", "Coffee, Tea & Beverages"), ("grocery & gourmet foods", "Snack Foods"),
    ("home & kitchen", "All Home & Kitchen"), ("home & kitchen", "Bedroom Linen"),
    ("home & kitchen", "Furniture"), ("home & kitchen", "Garden & Outdoors"),
    ("home & kitchen", "Home Décor"), ("home & kitchen", "Home Furnishing"),
    ("home & kitchen", "Home Improvement"), ("home & kitchen", "Home Storage"),
    ("home & kitchen", "Indoor Lighting"), ("home & kitchen", "Kitchen & Dining"),
    ("home & kitchen", "Kitchen Storage & Containers"), ("home & kitchen", "Sewing & Craft Supplies"),
    ("industrial supplies", "Industrial & Scientific Supplies"),
    ("industrial supplies", "Janitorial & Sanitation Supplies"), ("industrial supplies", "Lab & Scientific"),
    ("industrial supplies", "Test, Measure & Inspect"),
    ("kids' fashion", "Baby Fashion"), ("kids' fashion", "Kids' Clothing"),
    ("kids' fashion", "Kids' Fashion"), ("kids' fashion", "Kids' Shoes"),
    ("kids' fashion", "Kids' Watches"), ("kids' fashion", "School Bags"),
    ("men's clothing", "Innerwear"), ("men's clothing", "Jeans"),
    ("men's clothing", "Shirts"), ("men's clothing", "T-shirts & Polos"),
    ("men's shoes", "Casual Shoes"), ("men's shoes", "Formal Shoes"), ("men's shoes", "Sports Shoes"),
    ("music", "Musical Instruments & Professional Audio"),
    ("pet supplies", "All Pet Supplies"), ("pet supplies", "Dog supplies"),
    ("sports & fitness", "All Exercise & Fitness"), ("sports & fitness", "All Sports, Fitness & Outdoors"),
    ("sports & fitness", "Badminton"), ("sports & fitness", "Camping & Hiking"),
    ("sports & fitness", "Cardio Equipment"), ("sports & fitness", "Cricket"),
    ("sports & fitness", "Cycling"), ("sports & fitness", "Fitness Accessories"),
    ("sports & fitness", "Football"), ("sports & fitness", "Running"),
    ("sports & fitness", "Strength Training"), ("sports & fitness", "Yoga"),
    ("stores", "Amazon Fashion"), ("stores", "Men's Fashion"), ("stores", "Sportswear"),
    ("stores", "The Designer Boutique"), ("stores", "Women's Fashion"),
    ("toys & baby products", "Baby Bath, Skin & Grooming"),
    ("toys & baby products", "Baby Products"), ("toys & baby products", "Diapers"),
    ("toys & baby products", "Nursing & Feeding"), ("toys & baby products", "STEM Toys Store"),
    ("toys & baby products", "Strollers & Prams"), ("toys & baby products", "Toys & Games"),
    ("tv, audio & cameras", "All Electronics"), ("tv, audio & cameras", "Camera Accessories"),
    ("tv, audio & cameras", "Cameras"), ("tv, audio & cameras", "Headphones"),
    ("tv, audio & cameras", "Home Audio & Theater"), ("tv, audio & cameras", "Home Entertainment Systems"),
    ("tv, audio & cameras", "Security Cameras"), ("tv, audio & cameras", "Speakers")
]

# -----------------------------
# Helpers
# -----------------------------
def _normalize_txt(s: str) -> str:
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s)
    s = s.encode("ascii", "ignore").decode("ascii")
    return s.lower().replace("'", "").strip()

def preprocess_db_products(products: list) -> list:
    cleaned_products = []
    for p in products:
        p['main_category'] = _normalize_txt(p.get('main_category', ''))
        p['sub_category']  = _normalize_txt(p.get('sub_category', ''))
        cleaned_products.append(p)
    return cleaned_products

def get_lemmatized_keywords(text: str):
    text = text.lower().replace("'", "")
    tokens = nltk.word_tokenize(text)
    stop_words = {
        'a', 'an', 'the', 'in', 'on', 'for', 'with', 'under', 'below',
        'over', 'above', 'and', 'or', 'rs', 'of', 's'
    }
    keywords = [token for token in tokens if token.isalpha() and token not in stop_words]
    lemmas = {lemmatizer.lemmatize(token, pos=wordnet.NOUN) for token in keywords}
    return lemmas

def clean_price(price):
    if price is None: return 0
    if isinstance(price, (int, float)): return int(float(price))
    try:
        cleaned = str(price).replace("₹", "").replace(",", "").strip()
        return int(float(cleaned)) if cleaned else 0
    except (ValueError, TypeError):
        return 0

def extract_price_filters(query: str):
    query = query.lower()
    min_price, max_price = None, None
    between_match = re.search(r"between (\d+) and (\d+)", query)
    if between_match:
        return int(between_match.group(1)), int(between_match.group(2))
    under_match = re.search(r"(under|below|rs) (\d+)", query)
    if under_match:
        return None, int(under_match.group(2))
    above_match = re.search(r"(above|over) (\d+)", query)
    if above_match:
        return int(above_match.group(2)), None
    return min_price, max_price

def filter_by_category(products: list, query: str):
    query_lemmas = get_lemmatized_keywords(query)
    if not query_lemmas:
        return products

    valid_categories = set()
    for main_cat, sub_cat in CATEGORY_MAPPING:
        norm_main = _normalize_txt(main_cat)
        norm_sub  = _normalize_txt(sub_cat)
        category_text = f"{norm_main} {norm_sub}"
        category_lemmas = get_lemmatized_keywords(category_text)
        if not query_lemmas.isdisjoint(category_lemmas):
            valid_categories.add((norm_main, norm_sub))

    if not valid_categories:
        return []

    matched = []
    for p in products:
        product_cat_tuple = (_normalize_txt(p.get("main_category", "")),
                             _normalize_txt(p.get("sub_category", "")))
        if product_cat_tuple in valid_categories:
            matched.append(p)
    return matched

# -----------------------------
# Database and Search Functions
# -----------------------------
_PRODUCT_ID_CACHE = []
_PRODUCT_ID_CACHE_LAST_LOAD = 0
_PRODUCT_ID_CACHE_TTL = 300  # seconds

def _refresh_product_id_cache(force: bool = False):
    global _PRODUCT_ID_CACHE, _PRODUCT_ID_CACHE_LAST_LOAD
    now = time.time()
    if not force and (now - _PRODUCT_ID_CACHE_LAST_LOAD) < _PRODUCT_ID_CACHE_TTL and _PRODUCT_ID_CACHE:
        return
    try:
        resp = supabase.table("products").select("id").limit(100000).execute()
        _PRODUCT_ID_CACHE = [r["id"] for r in (resp.data or []) if "id" in r]
        _PRODUCT_ID_CACHE_LAST_LOAD = now
        print(f"[RANDOM] Loaded {len(_PRODUCT_ID_CACHE)} product IDs into cache")
    except Exception as e:
        print(f"[RANDOM] Failed loading product IDs: {e}")
        _PRODUCT_ID_CACHE = []

def get_all_products_from_db(limit: int = 10, offset: int = 0, randomize: bool = False):
    if not randomize:
        try:
            resp = supabase.table("products").select("*").limit(limit).offset(offset).execute()
            return resp.data or []
        except Exception as e:
            print(f"Error fetching all products: {e}")
            return []
    _refresh_product_id_cache()
    if not _PRODUCT_ID_CACHE:
        return []
    sample_ids = random.sample(_PRODUCT_ID_CACHE, min(limit, len(_PRODUCT_ID_CACHE)))
    try:
        resp = supabase.table("products").select("*").in_("id", sample_ids).execute()
        data = resp.data or []
        random.shuffle(data)
        return data[:limit]
    except Exception as e:
        print(f"Error fetching random products: {e}")
        return []

def search_for_products(query: str, limit: int = 5):
    min_price, max_price = extract_price_filters(query)

    # First try: Semantic search with vector embeddings
    query_embedding = embedding_model.encode(query).tolist()
    search_results = qdrant.search(
        collection_name=QDRANT_COLLECTION_NAME,
        query_vector=query_embedding,
        limit=limit * 10,  # Increased search results for better filtering
        with_payload=True
    )

    product_ids = [res.payload.get("id") for res in search_results if res.payload.get("id")]
    products = []
    
    if product_ids:
        response = supabase.table("products").select("*").in_("id", product_ids).execute()
        products = preprocess_db_products(response.data or [])

    # Second try: If no results or very few, try category-based search
    if len(products) < limit:
        category_products = search_by_category_keywords(query, limit * 3)
        products.extend(category_products)
    
    # Third try: If still no results, try keyword search in product names
    if len(products) < limit:
        keyword_products = search_by_keywords(query, limit * 3)
        products.extend(keyword_products)

    # Remove duplicates while preserving order
    seen_ids = set()
    unique_products = []
    for p in products:
        if p.get('id') not in seen_ids:
            seen_ids.add(p.get('id'))
            unique_products.append(p)
    
    products = unique_products

    # Apply category filtering
    filtered = filter_by_category(products, query)
    if not filtered:
        filtered = products

    # Apply price filtering
    if min_price is not None:
        filtered = [p for p in filtered if clean_price(p.get("discount_price") or p.get("actual_price")) >= min_price]
    if max_price is not None:
        filtered = [p for p in filtered if clean_price(p.get("discount_price") or p.get("actual_price")) <= max_price]

    # Final fallback: if still no results, get random products from relevant categories
    if not filtered:
        fallback = get_all_products_from_db(limit=limit * 5, randomize=True)
        filtered = preprocess_db_products(fallback)

    return filtered[:limit]

def search_by_category_keywords(query: str, limit: int = 15):
    """Search products by matching category keywords in the query."""
    query_lower = query.lower()
    category_matches = []
    
    # Check category mapping for matches
    for category_key, category_value in CATEGORY_MAPPING:
        if category_key in query_lower or category_value.lower() in query_lower:
            try:
                resp = supabase.table("products").select("*").ilike("main_category", f"%{category_key}%").limit(limit).execute()
                if resp.data:
                    category_matches.extend(resp.data)
                
                resp = supabase.table("products").select("*").ilike("sub_category", f"%{category_value}%").limit(limit).execute()
                if resp.data:
                    category_matches.extend(resp.data)
            except Exception as e:
                print(f"Error in category search: {e}")
                continue
    
    return preprocess_db_products(category_matches)

def search_by_keywords(query: str, limit: int = 15):
    """Search products by keywords in product names."""
    query_words = query.lower().split()
    keyword_matches = []
    
    for word in query_words:
        if len(word) > 2:  # Skip very short words
            try:
                resp = supabase.table("products").select("*").ilike("name", f"%{word}%").limit(limit).execute()
                if resp.data:
                    keyword_matches.extend(resp.data)
            except Exception as e:
                print(f"Error in keyword search: {e}")
                continue
    
    return preprocess_db_products(keyword_matches)

# -----------------------------
# Chat Query Processor
# -----------------------------
def is_product_query(query: str) -> bool:
    """Determine if the user query is asking for products or just general conversation."""
    query_lower = query.lower()
    
    # Greetings and conversational phrases
    greetings = ['hello', 'hi', 'hey', 'good morning', 'good afternoon', 'good evening', 'how are you', 'what\'s up', 'thanks', 'thank you', 'bye', 'goodbye']
    
    # Product-related keywords
    product_keywords = [
        'find', 'search', 'show', 'recommend', 'suggest', 'buy', 'purchase', 'looking for', 'need', 'want',
        'shoes', 'shirt', 'dress', 'phone', 'laptop', 'headphones', 'watch', 'bag', 'camera', 'book',
        'electronics', 'clothing', 'fashion', 'beauty', 'home', 'kitchen', 'sports', 'fitness',
        'under', 'budget', 'price', 'cheap', 'expensive', 'best', 'top', 'product'
    ]
    
    # Check if it's just a greeting
    if any(greeting in query_lower for greeting in greetings) and len(query.split()) <= 3:
        return False
    
    # Check if it contains product-related keywords
    if any(keyword in query_lower for keyword in product_keywords):
        return True
    
    # If it's a short, simple message without product keywords, treat as conversation
    if len(query.split()) <= 2 and not any(keyword in query_lower for keyword in product_keywords):
        return False
        
    return True  # Default to product search for longer, unclear queries

def process_chat_query(query: str):
    # Check if this is actually a product query
    if not is_product_query(query):
        # Handle general conversation without products
        system_prompt = (
            "You are Shoppy, a cheerful, knowledgeable, and helpful e-commerce assistant. "
            "Your tone should be friendly, professional, and concise. "
            "The user is just greeting you or having general conversation, not asking for products. "
            "Respond naturally and encourage them to ask about products when they're ready to shop."
        )
        
        headers = {"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}
        payload = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query},
            ]
        }
        
        try:
            response = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()
            ai_response = result["choices"][0]["message"]["content"]
        except (requests.RequestException, KeyError, IndexError) as e:
            print(f"Groq API error: {e}")
            ai_response = "Hey there! I'm Shoppy, your shopping assistant. How can I help you find products today?"
        
        return {
            "message": ai_response,
            "products": []  # No products for general conversation
        }
    
    # If it is a product query, proceed with the existing logic
    relevant_products = search_for_products(query, limit=5)

    if not relevant_products:
        fallback = get_all_products_from_db(limit=20, randomize=True)
        fallback = preprocess_db_products(fallback)
        min_price, max_price = extract_price_filters(query)
        if min_price is not None:
            fallback = [p for p in fallback if clean_price(p.get("discount_price") or p.get("actual_price")) >= min_price]
        if max_price is not None:
            fallback = [p for p in fallback if clean_price(p.get("discount_price") or p.get("actual_price")) <= max_price]
        relevant_products = fallback[:5]

    # Prepare structured product data
    structured_products = []
    for product in relevant_products:
        price = clean_price(product.get('discount_price') or product.get('actual_price'))
        structured_products.append({
            "id": product.get('id'),
            "name": product.get('name'),
            "price": price,
            "ratings": product.get('ratings'),
            "no_of_ratings": product.get('no_of_ratings'),
            "link": product.get('link'),
            "main_category": product.get('main_category'),
            "sub_category": product.get('sub_category')
        })

    # Create context for AI (without detailed product info since we'll return products separately)
    context = f"Found {len(relevant_products)} products matching the user's query for '{query}'."

    system_prompt = (
        "You are Shoppy, a cheerful, knowledgeable, and helpful e-commerce assistant. "
        "Your tone should be friendly, professional, and concise. Your primary goal is to help users find products. "
    )

    full_prompt = (
        f"**Context:** {context}\n\n"
        f"**User's question:** {query}\n\n"
        f"Provide a helpful response about the user's shopping query. "
        f"Focus on guidance and advice rather than listing specific products."
    )

    headers = {"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}
    payload = {
        "model": "llama-3.3-70b-versatile",
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": full_prompt},
        ]
    }

    try:
        response = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        result = response.json()
        ai_response = result["choices"][0]["message"]["content"]
    except (requests.RequestException, KeyError, IndexError) as e:
        print(f"Groq API error: {e}")
        ai_response = "Here are some products I found for you!"

    return {
        "message": ai_response,
        "products": structured_products
    }
