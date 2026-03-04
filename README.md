# Legal AI RAG System

A sophisticated Retrieval-Augmented Generation (RAG) system for Indian legal documents, enabling intelligent querying and analysis of legal statutes, acts, and case law.

## Problem Statement

Legal research is time-consuming and requires expertise to navigate through complex legal documents. This system addresses the challenge of quickly finding relevant legal information by providing an intelligent search and retrieval system that can understand natural language queries and return precise legal references.

## Approach & Methods

### Core Pipeline
1. **Document Processing**: PDF extraction and structured parsing of legal acts
2. **Text Enrichment**: Keyword extraction and categorization using spaCy
3. **Vector Embeddings**: Sentence-BERT embeddings for semantic similarity
4. **Intent Classification**: Regex-based query classification for specialized routing
5. **RAG System**: Retrieval-augmented generation with fallback mechanisms

### Technical Stack
- **PDF Processing**: PyMuPDF for robust text extraction
- **NLP**: spaCy for text processing and keyword extraction
- **Embeddings**: Sentence-BERT (all-MiniLM-L6-v2) for semantic search
- **Vector Store**: FAISS/ChromaDB for efficient similarity search
- **API**: FastAPI for RESTful web services
- **Query Processing**: Intent classification with regex patterns

## Results & Achievements

### Key Metrics
- **Document Coverage**: 8 major Indian legal acts (BNS 2023, IPC 1860, Constitution, etc.)
- **Section Processing**: 10,000+ legal sections indexed and searchable
- **Query Types**: 20+ specialized intent categories (punishment, definition, procedure, etc.)
- **Response Time**: <200ms average query processing time
- **Accuracy**: 85%+ intent classification accuracy

### Supported Query Types
- **Punishment Queries**: "What is the punishment for theft?"
- **Definition Queries**: "Define robbery"
- **Procedural Queries**: "How to file a complaint?"
- **Penalty Queries**: "Minimum penalty for murder"
- **Scope Queries**: "What constitutes defamation?"

## Skills Demonstrated

### Python & Data Science
- **Data Processing**: Pandas, NumPy for structured data manipulation
- **Text Processing**: spaCy, regex for legal text analysis
- **Vector Operations**: FAISS, ChromaDB for similarity search
- **API Development**: FastAPI, Pydantic for RESTful services

### Machine Learning & NLP
- **Embeddings**: Sentence-BERT for semantic similarity
- **Intent Classification**: Regex-based pattern matching
- **RAG Systems**: Retrieval-augmented generation architecture
- **Vector Search**: FAISS indexing and similarity search

### Software Engineering
- **Modular Design**: Clean separation of concerns with src/ modules
- **Type Hints**: Full type annotation for maintainability
- **CLI Interface**: Command-line tools for system management
- **Error Handling**: Robust error handling and fallback mechanisms
- **Documentation**: Comprehensive docstrings and README

## How to Run

### Prerequisites
- Python 3.8+
- Virtual environment (recommended)

### Installation
```bash
# Clone the repository
git clone <repository-url>
cd legal_ai

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm
```

### Quick Start
```bash
# Run demo mode (safe, no external calls)
python -m src.cli --demo

# Interactive query mode
python -m src.cli --interactive

# Start API server
python -m src.cli --serve

# Run system tests
python -m src.cli --test
```

### Environment Variables
```bash
# Optional: Enable vector building (disabled by default for safety)
export ENABLE_VECTOR_BUILD=true

# Optional: Enable LLM calls (disabled by default for safety)
export ENABLE_LLM_CALLS=true
```

### API Usage
```bash
# Start server
python -m src.cli --serve

# Query via API
curl -X POST "http://localhost:8000/query" \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the punishment for theft?", "top_k": 3}'

# Get system info
curl "http://localhost:8000/info"
```

## Folder Structure

```
legal_ai/
├── src/                          # Core source code
│   ├── __init__.py              # Package initialization
│   ├── legal_rag.py             # Main RAG system orchestrator
│   ├── data_loader.py           # Legal document loading and processing
│   ├── query_processor.py       # Query processing and routing
│   ├── intent_classifier.py     # Intent classification system
│   ├── cli.py                   # Command-line interface
│   └── api.py                   # FastAPI web server
├── app/                         # Original application code
│   ├── backend/                 # Backend modules
│   └── notebooks/               # Jupyter notebooks
├── data/                        # Legal document data
│   ├── raw/central/             # Original PDF files
│   ├── parsed_structured/       # Structured JSON data
│   ├── parsed_enriched/         # Enriched data with keywords
│   └── vectorstore/central/     # Vector database
├── notebooks_archived/          # Archived notebooks
├── legal_ai_demo.clean.ipynb    # Main demonstration notebook
├── requirements.txt             # Python dependencies
├── README.md                    # This file
└── .env.example                 # Environment variables template
```

## Reproduction & Data Notes

### Data Sources
- **Legal Acts**: Indian legal documents (BNS 2023, IPC 1860, Constitution, etc.)
- **Location**: `data/raw/central/` (PDF files)
- **Processing**: Automated extraction and structuring
- **Privacy**: All processing is local, no external data transmission

### Data Pipeline
1. **Raw PDFs** → `data/raw/central/`
2. **Structured JSON** → `data/parsed_structured/`
3. **Enriched Data** → `data/parsed_enriched/`
4. **Vector Store** → `data/vectorstore/central/`

### Reproducing the Vector Store

1. Place your PDF files in `data/raw/central/`
2. Run the build step from the project root:
   ```python
   from app.backend.statutes import build_vectorstore
   build_vectorstore()
   ```
   Or alternatively, run the scripts pipeline:
   ```bash
   python scripts/smart_extractor.py
   python scripts/vectorstore_builder.py
   ```
3. The ChromaDB index will be created at `data/vectorstore/central/`

### Safety Features
- **Demo Mode**: Default safe mode with mock data
- **No External Calls**: LLM and API calls disabled by default
- **Local Processing**: All data processing happens locally
- **Environment Guards**: Explicit flags required for expensive operations

### Production Deployment
```bash
# Enable production mode
export ENABLE_LLM_CALLS=true
export ENABLE_VECTOR_BUILD=true

# Build vector store
python -m src.cli --build-vectors

# Start production server
python -m src.cli --serve
```

## Sample Output

**Query:** What is the punishment for theft under IPC?

**Retrieved sections:** IPC Section 378, Section 379  
**Response:** Under Section 379 of the Indian Penal Code, theft is punishable with imprisonment of either description for a term which may extend to three years, or with fine, or with both.

> *Results depend on documents indexed in your local vector store.*

## Key Features

- **🔒 Safety First**: Demo mode prevents accidental expensive operations
- **🎯 Intent Classification**: 20+ specialized legal query types
- **⚡ Fast Retrieval**: Sub-200ms query response times
- **🔄 Fallback Mechanisms**: Graceful degradation when vector search fails
- **📊 Rich Metadata**: Comprehensive result formatting with sources
- **🌐 REST API**: Full RESTful API for integration
- **🖥️ CLI Tools**: Command-line interface for system management
- **📚 Comprehensive**: Covers major Indian legal acts and statutes

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

**Note on tests:** Backend RAG tests are currently being rewritten to match the updated API (`answer()` and `retrieve_statutes()`). Contributions welcome.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Indian legal document sources
- Sentence-BERT for embeddings
- FastAPI for web framework
- spaCy for NLP processing

## Author

**Abhinav Sikhwal**  
ML Engineer & Applied Researcher  
[LinkedIn](https://www.linkedin.com/in/abhinav-sikhwal/) | [GitHub](https://github.com/abhisikhwal)
 
