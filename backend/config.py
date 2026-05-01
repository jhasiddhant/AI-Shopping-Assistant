import os
from dotenv import load_dotenv
from supabase import create_client
from qdrant_client import QdrantClient
from sentence_transformers import SentenceTransformer

# Build a reliable path to the .env file in the root directory
dotenv_path = os.path.join(os.path.dirname(__file__), '..', '.env')
load_dotenv(dotenv_path=dotenv_path)

# Required environment variables
_REQUIRED_ENV_VARS = ["SUPABASE_URL", "SUPABASE_KEY", "QDRANT_URL", "QDRANT_KEY", "GROQ_URL", "GROQ_KEY"]
_missing = [v for v in _REQUIRED_ENV_VARS if not os.environ.get(v)]
if _missing:
    raise EnvironmentError(
        f"Missing required environment variables: {', '.join(_missing)}. "
        f"Please create a .env file in the project root. See .env.example for reference."
    )

SUPABASE_URL = os.environ["SUPABASE_URL"]
SUPABASE_KEY = os.environ["SUPABASE_KEY"]
QDRANT_URL = os.environ["QDRANT_URL"]
QDRANT_KEY = os.environ["QDRANT_KEY"]
GROQ_URL = os.environ["GROQ_URL"]
GROQ_KEY = os.environ["GROQ_KEY"]

# Initialize and export clients
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
qdrant = QdrantClient(url=QDRANT_URL, api_key=QDRANT_KEY)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Export constants
QDRANT_COLLECTION_NAME = "products"