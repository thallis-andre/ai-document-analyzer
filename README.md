# AI Document Analyzer

🚀 **Intelligent Document Analysis System** powered by OCR, Machine Learning, and Semantic Search

## Overview

AI Document Analyzer is a comprehensive solution for extracting, analyzing, and matching documents using advanced AI techniques. The system combines OCR technology with semantic analysis to provide intelligent document processing and candidate matching capabilities.

## Features

### 🔍 **Advanced OCR Processing**
- **Multi-format Support**: PDF, images (PNG, JPG, JPEG)
- **Dual OCR Engine**: Tesseract + EasyOCR for maximum accuracy
- **Language Support**: Portuguese and English
- **Smart Text Preprocessing**: Automatic noise reduction and enhancement

### 🧠 **Intelligent Analysis**
- **Semantic Search**: Using transformer models for contextual understanding
- **Skill Extraction**: Comprehensive technical and soft skill detection
- **Experience Analysis**: Automatic experience duration calculation
- **Smart Summarization**: AI-powered document summaries

### 🎯 **Advanced Matching System**
- **Multi-criteria Scoring**: Combines semantic, keyword, and skill matching
- **Experience Validation**: Automatic verification of experience requirements
- **Transparent Scoring**: Detailed explanation of match reasons
- **Configurable Weights**: Customizable scoring parameters

### 🚀 **Production Ready**
- **Docker Containerization**: Easy deployment with Docker Compose
- **RESTful API**: FastAPI with automatic documentation
- **MongoDB Integration**: Scalable document storage
- **Health Monitoring**: Built-in health checks and logging

## Quick Start

### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+
- 4GB+ RAM (for AI models)

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/ai-document-analyzer.git
   cd ai-document-analyzer
   ```

2. **Start the application**
   ```bash
   chmod +x start.sh
   ./start.sh
   ```

3. **Access the services**
   - **API**: http://localhost:8000
   - **Documentation**: http://localhost:8000/docs
   - **MongoDB Admin**: http://localhost:8081

## API Usage

### Document Analysis (Summary Only)
```bash
curl -X POST "http://localhost:8000/api/v1/analyze-curricula" \
  -F "user_id=your_user_id" \
  -F "files=@document1.pdf" \
  -F "files=@document2.pdf"
```

### Smart Document Matching
```bash
curl -X POST "http://localhost:8000/api/v1/analyze-curricula" \
  -F "user_id=your_user_id" \
  -F "query=Software developer with 5+ years JavaScript experience" \
  -F "files=@resume1.pdf" \
  -F "files=@resume2.pdf"
```

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   FastAPI       │    │   AI Engine     │    │   MongoDB       │
│   (REST API)    │◄──►│   - OCR         │◄──►│   (Storage)     │
│                 │    │   - NLP         │    │                 │
└─────────────────┘    │   - Matching    │    └─────────────────┘
                       └─────────────────┘
```

### Core Components

- **FastAPI Application**: High-performance async API framework
- **OCR Service**: Tesseract + EasyOCR integration
- **LLM Service**: Transformer-based semantic analysis
- **MongoDB**: Document and log storage
- **Docker Infrastructure**: Containerized deployment

## Configuration

### Environment Variables

Create a `.env` file or modify the existing one:

```env
# Database
MONGODB_URL=mongodb://admin:password@mongodb:27017/document_analyzer?authSource=admin
DATABASE_NAME=document_analyzer

# Application
HOST=0.0.0.0
PORT=8000
ENVIRONMENT=production

# Security
SECRET_KEY=your-super-secret-key-change-this-in-production

# AI Models
HF_HOME=/app/.cache/huggingface
TRANSFORMERS_CACHE=/app/.cache/transformers

# Performance
MAX_FILE_SIZE=52428800  # 50MB
MAX_FILES_PER_REQUEST=10
```

## Scoring Algorithm

The system uses a sophisticated multi-criteria scoring approach:

```python
final_score = (
    semantic_similarity * 0.3 +     # Contextual understanding
    keyword_match * 0.5 +           # Explicit requirements
    skill_match * 0.2               # Technical capabilities
) * experience_penalty              # Experience validation
```

### Scoring Components

1. **Semantic Similarity**: Transformer-based contextual matching
2. **Keyword Match**: Weighted matching of important terms
3. **Skill Match**: Technical skill validation
4. **Experience Penalty**: Automatic experience requirement validation

## API Endpoints

### `POST /api/v1/analyze-curricula`
Main endpoint for document analysis and matching.

**Parameters:**
- `files`: List of files (PDF, JPG, PNG) - **required**
- `user_id`: User identifier - **required** 
- `query`: Search criteria - *optional*
- `request_id`: Request identifier - *optional*

**Response Examples:**

**Summary Only** (no query):
```json
{
  "request_id": "uuid",
  "user_id": "user123",
  "summaries": [
    {
      "file_name": "resume.pdf",
      "summary": "Senior Software Engineer with 8 years JavaScript experience...",
      "extracted_text": "Full document text..."
    }
  ],
  "timestamp": "2024-01-01T12:00:00Z"
}
```

**Smart Matching** (with query):
```json
{
  "request_id": "uuid",
  "user_id": "user123",
  "query": "JavaScript developer with 5+ years experience",
  "best_matches": [
    {
      "file_name": "candidate1.pdf",
      "summary": "Senior JavaScript Developer...",
      "score": 0.87,
      "relevance": "Skills found: JavaScript; Keywords: developer, experience, years"
    }
  ],
  "justification": "Best match: candidate1.pdf with score 0.87...",
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### `GET /api/v1/health`
Health check endpoint.

```json
{
  "status": "healthy",
  "timestamp": "2024-01-01T12:00:00Z",
  "version": "1.0.0"
}
```

## Development

### Local Development Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Start services**
   ```bash
   docker compose up mongodb mongo-express -d
   ```

3. **Run the application**
   ```bash
   uvicorn app.main:app --reload
   ```

### Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/ -v
```

## Performance

### Benchmarks
- **OCR Processing**: ~2-5 seconds per page
- **Document Analysis**: ~1-3 seconds per document
- **Semantic Matching**: ~0.5-1 seconds per comparison
- **Concurrent Requests**: Supports 10+ simultaneous analyses

### Optimization Tips
- Use SSD storage for Docker volumes
- Allocate sufficient RAM for AI models (4GB+)
- Consider GPU acceleration for large-scale deployments

## Docker Commands

### Basic Operations
```bash
# Start all services
docker compose up -d

# Stop all services
docker compose down

# View logs
docker compose logs -f

# Rebuild containers
docker compose build --no-cache

# Check service status
docker compose ps
```

### Troubleshooting
```bash
# Check container logs
docker compose logs document-analyzer

# Access container shell
docker compose exec document-analyzer bash

# Test MongoDB connection
docker compose exec mongodb mongosh --eval "db.runCommand('ping')"
```

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Guidelines
- Follow PEP 8 style guidelines
- Add type hints for all functions
- Write comprehensive tests
- Update documentation for new features

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

- 📚 **Documentation**: [API Docs](http://localhost:8000/docs)
- 🐛 **Issues**: [GitHub Issues](https://github.com/your-username/ai-document-analyzer/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/your-username/ai-document-analyzer/discussions)

## Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) for the excellent web framework
- [Tesseract](https://github.com/tesseract-ocr/tesseract) for OCR capabilities
- [EasyOCR](https://github.com/JaidedAI/EasyOCR) for additional OCR support
- [Transformers](https://huggingface.co/transformers/) for NLP models
- [MongoDB](https://www.mongodb.com/) for document storage

---

**Made with ❤️ for intelligent document processing**