# Quickstart: Web Content Embedding System

## Prerequisites
- Python 3.11 or higher
- UV package manager
- Cohere API key
- Qdrant database instance (local or cloud)

## Setup

### 1. Clone and Navigate to Project
```bash
# Navigate to your project root
cd your-project-root
```

### 2. Create Backend Directory
```bash
mkdir backend
cd backend
```

### 3. Initialize Project with UV
```bash
# Create pyproject.toml
uv init

# Add required dependencies
uv add cohere qdrant-client requests beautifulsoup4 python-dotenv
```

### 4. Set Up Environment Variables
Create a `.env` file in the backend directory:
```env
COHERE_API_KEY=your_cohere_api_key_here
QDRANT_URL=your_qdrant_url_here
QDRANT_API_KEY=your_qdrant_api_key_here  # if using cloud
```

### 5. Create the Main Application
Create `main.py` with the following structure:
```python
import os
import requests
from bs4 import BeautifulSoup
import cohere
from qdrant_client import QdrantClient
from qdrant_client.http import models
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize clients
co = cohere.Client(os.getenv("COHERE_API_KEY"))

def get_all_urls(base_url):
    """Extract all URLs from the provided base URL"""
    pass

def extract_text_from_url(url):
    """Extract text content from a given URL"""
    pass

def chunk_text(text, max_tokens=5000):
    """Chunk text into smaller pieces respecting token limits"""
    pass

def embed(texts):
    """Generate embeddings for a list of text chunks"""
    pass

def create_collection():
    """Create the rag_embedding collection in Qdrant"""
    pass

def store_chunk_to_qdrant(chunk, embedding, url):
    """Store a text chunk with its embedding to Qdrant"""
    pass

def main():
    """Main execution function"""
    pass

if __name__ == "__main__":
    main()
```

## Running the Application
```bash
cd backend
python main.py
```

## Configuration
- Set your Cohere API key in the .env file
- Configure Qdrant connection (URL and API key if using cloud)
- Adjust chunking parameters if needed (default 5000 tokens)