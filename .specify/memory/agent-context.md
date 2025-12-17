# Physical AI & Humanoid Robotics Development Guidelines

Auto-generated from all feature plans. Last updated: 2025-12-15

## Active Technologies

- Python 3.11
- Cohere API for embeddings
- Qdrant vector database
- Beautiful Soup for HTML parsing
- Requests for HTTP operations
- python-dotenv for environment management
- UV package manager

## Project Structure

```text
backend/
├── main.py              # Main application with all required functions
├── requirements.txt     # Project dependencies
└── .env                 # Environment variables

specs/1-web-content-embedding/
├── plan.md              # Implementation plan
├── research.md          # Research findings
├── data-model.md        # Data model definitions
├── quickstart.md        # Setup instructions
├── contracts/           # API contracts
└── checklists/          # Quality checklists
```

## Commands

- `uv init` - Initialize new Python project with UV
- `uv add [package]` - Add dependencies using UV
- `python main.py` - Run the content extraction and embedding application
- `python -m pytest` - Run tests

## Code Style

- Python code should follow PEP 8 standards
- Use type hints for all function parameters and return values
- Include docstrings for all functions and classes
- Handle errors gracefully with appropriate logging
- Use environment variables for configuration

## Recent Changes

- Web Content Embedding: Added content extraction, embedding generation, and Qdrant storage capabilities
- Vector Database Integration: Implemented RAG system with Cohere embeddings
- Book Content Processing: Created pipeline for crawling and processing book URLs

<!-- MANUAL ADDITIONS START -->
<!-- MANUAL ADDITIONS END -->