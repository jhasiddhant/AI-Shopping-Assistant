import os
from dotenv import load_dotenv
from supabase import create_client
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

# Build a reliable path to the .env file in the root directory
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=dotenv_path)

# Safely get environment variables using .get()
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")
QDRANT_URL = os.environ.get("QDRANT_URL")
QDRANT_KEY = os.environ.get("QDRANT_KEY")
GROQ_URL = os.environ.get("GROQ_URL")
GROQ_KEY = os.environ.get("GROQ_KEY")

# Initialize and export clients
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_KEY)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Export constants
QDRANT_COLLECTION_NAME = "products"