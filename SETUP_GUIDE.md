# NLP SIEM Middleware - Quick Setup Guide

## Prerequisites

- Python 3.8+
- Docker (for Redis)
- NLP Model running on port 5000
- Wazuh/Elastic SIEM running on port 9200

## Installation

### 1. Install Dependencies

```bash
pip install fastapi uvicorn httpx redis requests python-multipart
```

### 2. Start Redis

```bash
docker run -d -p 6379:6379 --name redis redis:alpine
```

### 3. Start FastAPI Middleware

```bash
python main.py
```

The server will start on `http://localhost:8000`

## Quick Test

### 1. Initialize Session

```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "admin_username": "admin",
    "admin_password": "SecretPassword",
    "chat_name": "Test Session",
    "rules": [
      {
        "id": 5503,
        "description": "User login failed",
        "type": "authentication",
        "level": 5
      }
    ]
  }'
```

### 2. Execute Query

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "nl_query": "Show me authentication failures",
    "chat_id": "YOUR_CHAT_ID_FROM_STEP_1"
  }'
```

## API Documentation

- Interactive Docs: `http://localhost:8000/docs`
- Alternative Docs: `http://localhost:8000/redoc`

## Configuration

Update `NLP_MODEL_URL` in `main.py` if your NLP model runs on a different port:

```python
NLP_MODEL_URL = "http://localhost:5000"  # Change as needed
```
