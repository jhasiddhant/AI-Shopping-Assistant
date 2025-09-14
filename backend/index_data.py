import os
from dotenv import load_dotenv
from supabase import create_client
from qdrant_client import QdrantClient, models
from sentence_transformers import SentenceTransformer

load_dotenv(dotenv_path='../.env')

# 1. Initialize Clients
supabase = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"])
qdrant = QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.environ["QDRANT_KEY"])
embedding_model = SentenceTransformer('all-MiniLM-L6-v2') # A powerful and efficient model

QDRANT_COLLECTION_NAME = "products"

def run_indexing():
    """Fetches products from Supabase, creates embeddings, and upserts them into Qdrant."""
    print("Starting data indexing process...")
    
    # 2. Fetch all products from Supabase
    response = supabase.table('products').select("*").execute()
    products = response.data
    
    if not products:
        print("No products found in Supabase.")
        return

    # 3. Ensure the Qdrant collection exists
    # The vector size for 'all-MiniLM-L6-v2' is 384
    try:
        qdrant.recreate_collection(
            collection_name=QDRANT_COLLECTION_NAME,
            vectors_config=models.VectorParams(size=384, distance=models.Distance.COSINE),
        )
        print(f"Qdrant collection '{QDRANT_COLLECTION_NAME}' created.")
    except Exception:
        print(f"Qdrant collection '{QDRANT_COLLECTION_NAME}' already exists or failed to create.")

    # 4. Create a descriptive text document for each product
    documents = []
    payloads = []
    ids = []
    
    for product in products:
        # Combine key fields into a single string for better semantic meaning
        description = (
            f"Name: {product.get('name', '')}. "
            f"Category: {product.get('main_category', '')}, {product.get('sub_category', '')}. "
            f"Price: {product.get('discount_price', product.get('actual_price', ''))}."
        )
        documents.append(description)
        
        # Keep the original product data as the payload
        payloads.append(product)
        ids.append(product['id']) # Assuming your products table has a unique 'id' column

    # 5. Generate embeddings
    print(f"Generating embeddings for {len(documents)} products...")
    embeddings = embedding_model.encode(documents, show_progress_bar=True)

    # 6. Upsert data into Qdrant in batches
    print("Upserting data into Qdrant...")
    qdrant.upsert(
        collection_name=QDRANT_COLLECTION_NAME,
        points=models.Batch(
            ids=ids,
            vectors=embeddings.tolist(),
            payloads=payloads
        ),
        wait=True
    )
    print("Data indexing completed successfully!")

if __name__ == "__main__":
    # Before running, ensure your Supabase 'products' table has RLS policies
    # that allow read access for the 'anon' key.
    run_indexing()