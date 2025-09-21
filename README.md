# NLP SIEM Middleware

A FastAPI-based middleware that provides a conversational interface for ELK-based SIEMs (Elastic SIEM/Wazuh). It translates natural language queries into Elasticsearch DSL queries and executes them against Wazuh/Elastic SIEM systems.

## 🚀 Features

- **Session-Based Management**: Store credentials and rules once per session
- **Natural Language Processing**: Convert NL queries to Elasticsearch DSL
- **Multi-Turn Conversations**: Maintain context across follow-up queries
- **Redis Persistence**: Store session data with automatic expiration
- **Comprehensive Logging**: Track all queries and responses
- **Error Handling**: Graceful error handling with detailed messages

## 🏗️ Architecture

```
Frontend → FastAPI Middleware → NLP Model → Wazuh/Elastic SIEM
                ↓
            Redis (Session Storage)
```

## 📋 Prerequisites

- Python 3.8+
- Docker (for Redis)
- NLP Model running on port 5000
- Wazuh/Elastic SIEM running on port 9200

## 🛠️ Installation

### 1. Clone Repository

```bash
git clone <repository-url>
cd nlp_siem_middleware
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Start Redis

```bash
docker run -d -p 6379:6379 --name redis redis:alpine
```

### 4. Start FastAPI Server

```bash
python main.py
```

The server will start on `http://localhost:8000`

## 🚀 Quick Start

### 1. Initialize Session

```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "admin_username": "admin",
    "admin_password": "SecretPassword",
    "chat_name": "Security Investigation",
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

## 📊 Response Format

The middleware returns comprehensive log data including:

### Search Statistics
```json
{
  "search_stats": {
    "took": 9,
    "timed_out": false,
    "total_hits": 150,
    "max_score": 1.5,
    "shards": {
      "total": 6,
      "successful": 6,
      "skipped": 0,
      "failed": 0
    }
  }
}
```

### Actual Log Data
```json
{
  "logs": [
    {
      "timestamp": "2025-09-21T08:45:12Z",
      "rule": {
        "id": "5503",
        "description": "User login failed",
        "level": 5,
        "groups": ["authentication"],
        "category": "authentication_failed"
      },
      "agent": {
        "name": "wazuh-agent-01",
        "ip": "192.168.1.100",
        "id": "001"
      },
      "log": {
        "level": "error",
        "logger": "sshd",
        "message": "Failed password for user admin",
        "full_log": "Sep 21 08:45:12 wazuh-agent-01 sshd[1234]: Failed password for user admin from 192.168.1.50"
      },
      "input": {
        "type": "log"
      },
      "location": {
        "file": "/var/log/auth.log",
        "line": 1234
      },
      "raw_source": {...}
    }
  ],
  "log_count": 1,
  "has_logs": true
}
```

## 📚 API Documentation

- **Interactive Docs**: `http://localhost:8000/docs`
- **Alternative Docs**: `http://localhost:8000/redoc`
- **Complete API Reference**: See [API_DOCUMENTATION.md](API_DOCUMENTATION.md)

## 🔧 Configuration

### Environment Variables

Update the configuration in `main.py`:

```python
# NLP Model URL
NLP_MODEL_URL = "http://localhost:5000"

# Redis Configuration
redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)
```

### Wazuh Rules

The middleware supports Wazuh rule types:

- **authentication**: Login events, password changes
- **system**: System events, service status
- **security**: Security events, privilege escalation
- **sca**: Security Configuration Assessment
- **rootcheck**: Rootkit detection

## 📊 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/sessions` | Initialize session with credentials & rules |
| POST | `/query` | Execute natural language query |
| GET | `/chats` | List all chat sessions |
| GET | `/chats/{chat_id}` | Get chat history |
| GET | `/health` | Health check |

## 🔄 Workflow

1. **Initialize Session**: Call `/sessions` with credentials and rules
2. **Execute Queries**: Call `/query` multiple times with natural language
3. **View History**: Use `/chats/{chat_id}` to see conversation history
4. **Manage Sessions**: Use `/chats` to list all active sessions

## 🗄️ Data Storage

- **Redis**: Stores session data (credentials, rules, query history)
- **TTL**: Sessions expire after 7 days
- **Persistence**: Data survives server restarts

## 🧪 Testing

Run the test client:

```bash
python test_client.py
```

## 🐛 Troubleshooting

### Common Issues

**Redis Connection Error**
```bash
# Check if Redis is running
docker ps | grep redis

# Restart Redis if needed
docker restart redis
```

**NLP Model Unavailable**
```bash
# Check if NLP model is running on port 5000
curl http://localhost:5000/health
```

**Wazuh Authentication Failed**
```bash
# Verify credentials
curl -u admin:SecretPassword http://localhost:9200/_cluster/health
```

## 📝 Logs

The middleware provides comprehensive logging:

- Session creation and management
- NLP model interactions
- Wazuh query execution
- Error handling and debugging

## 🔒 Security

- Credentials stored securely in Redis
- Session-based authentication
- Input validation with Pydantic
- SSL/TLS support for production

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:

1. Check the [API Documentation](API_DOCUMENTATION.md)
2. Review the [Setup Guide](SETUP_GUIDE.md)
3. Check the troubleshooting section above
4. Open an issue on GitHub

## 🔄 Version History

- **v1.0.0**: Initial release with session-based management
- **v1.1.0**: Added comprehensive API documentation
- **v1.2.0**: Fixed Pydantic deprecation warnings

---

**Made with ❤️ for the security community**
