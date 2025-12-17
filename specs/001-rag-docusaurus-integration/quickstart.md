# Quickstart: RAG Docusaurus Integration

## Prerequisites
- Node.js 18+ for Docusaurus
- Python 3.11+ for backend
- Docusaurus project set up
- Backend RAG API running

## Setup Instructions

### 1. Clone the repository
```bash
git clone <repository-url>
cd <repository-name>
```

### 2. Install frontend dependencies
```bash
cd physical_robotics_Book
npm install
```

### 3. Install backend dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 4. Start the backend server
```bash
cd backend
python -m src.main  # or however the backend is started
```

### 5. Start the Docusaurus documentation site
```bash
cd physical_robotics_Book
npm start
```

## Configuration

### Environment Variables
Create a `.env` file in the root of the Docusaurus project:
```env
RAG_API_URL=http://localhost:8000/api/rag
```

## Usage

1. Navigate to the Docusaurus site (usually http://localhost:3000)
2. Find the integrated chatbot component
3. Enter your query about robotics content
4. Receive AI-generated response based on the documentation

## Testing the Integration

1. Verify the chatbot UI renders properly in the Docusaurus book
2. Submit a test query
3. Confirm the backend receives the request
4. Verify the response displays correctly in the UI
5. Check that error handling works appropriately