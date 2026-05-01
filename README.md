# 🛍️ Shoppy — AI Shopping Assistant

An AI-powered e-commerce shopping assistant that lets users search for products and get personalised recommendations through a conversational chat interface. The app uses semantic (vector) search for product discovery and a large language model for natural-language responses.

## Features

- **Conversational AI Chat** — Ask Shoppy to find products in plain English (e.g. "Find me running shoes under ₹2000").
- **Semantic Product Search** — Powered by Qdrant vector database and Sentence Transformers for meaning-based search, not just keyword matching.
- **Multi-strategy Search** — Falls back through vector search → category matching → keyword search to always return relevant results.
- **Price Filtering** — Understands price constraints like "under 500", "between 1000 and 3000", "above 5000".
- **Category Mapping** — Maps user intent to 90+ product sub-categories automatically.
- **Product Catalog API** — RESTful endpoints for browsing, searching, and chatting.
- **Responsive Chat UI** — Clean, dark-themed chat interface inspired by modern AI assistants.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | HTML, CSS, Vanilla JavaScript |
| **Backend** | Python, FastAPI, Uvicorn |
| **Database** | Supabase (PostgreSQL) |
| **Vector Search** | Qdrant Cloud, Sentence Transformers (`all-MiniLM-L6-v2`) |
| **LLM** | Groq API (Llama 3.3 70B) |
| **NLP** | NLTK (tokenisation, lemmatisation) |
| **Data** | Pandas (CSV ingestion) |

## Project Structure

```
AI-Shopping-Assistant/
├── backend/
│   ├── app.py            # FastAPI application & route definitions
│   ├── config.py         # Environment variables & client initialisation
│   ├── index_data.py     # Script to embed products and index into Qdrant
│   ├── models.py         # Pydantic request/response models
│   └── services.py       # Core business logic (search, chat, filtering)
├── database/
│   ├── data.py           # Script to load CSV datasets into Supabase
│   └── datasets/         # Product CSV files (90+ categories)
├── frontend/
│   ├── index.html        # Chat UI
│   └── static/
│       ├── script.js     # Frontend logic
│       └── style.css     # Styles
├── .env                  # Environment variables
├── requirements.txt      # Python dependencies (pinned)
└── README.md
```

## Prerequisites

- Python 3.10+
- A [Supabase](https://supabase.com) project with a `products` table
- A [Qdrant Cloud](https://qdrant.tech) cluster (or local instance)
- A [Groq](https://console.groq.com) API key

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-username/AI-Shopping-Assistant.git
cd AI-Shopping-Assistant
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate   # macOS / Linux
# venv\Scripts\activate    # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your credentials:

| Variable | Description |
|----------|-------------|
| `SUPABASE_URL` | Your Supabase project URL (e.g. `https://abc.supabase.co`) |
| `SUPABASE_KEY` | Supabase anon/public API key |
| `QDRANT_URL` | Qdrant cluster URL (e.g. `https://xyz.qdrant.io`) |
| `QDRANT_KEY` | Qdrant API key |
| `GROQ_URL` | Groq chat completions endpoint (`https://api.groq.com/openai/v1/chat/completions`) |
| `GROQ_KEY` | Your Groq API key |

### 5. Load product data into Supabase

Make sure your Supabase project has a `products` table with columns matching the CSV headers. Then run:

```bash
python -m database.data
```

This reads all CSV files from `database/datasets/` and bulk-inserts them into Supabase.

### 6. Index products into Qdrant

```bash
python -m backend.index_data
```

This generates vector embeddings for every product and upserts them into a Qdrant collection.

### 7. Start the API server

```bash
uvicorn backend.app:app --reload
```

The API will be available at `http://127.0.0.1:8000`. Interactive docs at `http://127.0.0.1:8000/docs`.

### 8. Open the frontend

Open `frontend/index.html` in your browser, or serve it with any static file server:

```bash
python -m http.server 3000 --directory frontend
```

Then visit `http://localhost:3000`.

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Health check |
| `GET` | `/products?limit=10&offset=0` | Paginated product listing |
| `POST` | `/search` | Semantic product search (`{ "query": "..." }`) |
| `POST` | `/chat` | Chat with the AI assistant (`{ "query": "..." }`) |
