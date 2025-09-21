# NLP SIEM Middleware API Documentation

## Overview

The NLP SIEM Middleware provides a conversational interface for ELK-based SIEMs (Elastic SIEM/Wazuh). It translates natural language queries into Elasticsearch DSL queries and executes them against Wazuh/Elastic SIEM systems.

## Architecture

```
Frontend → FastAPI Middleware → NLP Model → Wazuh/Elastic SIEM
                ↓
            Redis (Session Storage)
```

## Base URL

```
http://localhost:8000
```

## Authentication

No authentication required for the middleware APIs. Credentials are stored per session in Redis.

---

## API Endpoints

### 1. Initialize Session

**Endpoint:** `POST /sessions`

**Description:** Initialize a new chat session with admin credentials and Wazuh rules. This must be called once per session before making queries.

**Request Body:**
```json
{
  "admin_username": "admin",
  "admin_password": "SecretPassword",
  "chat_name": "Security Investigation Session",
  "rules": [
    {
      "id": 5503,
      "description": "User login failed",
      "type": "authentication",
      "level": 5
    },
    {
      "id": 40101,
      "description": "Multiple authentication failures detected",
      "type": "authentication",
      "level": 10
    }
  ]
}
```

**Response:**
```json
{
  "success": true,
  "chat_id": "d5dd8d80-8498-4bf7-ae82-dc3a7057fd25",
  "message": "Session 'Security Investigation Session' initialized with 2 rules"
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "admin_username": "admin",
    "admin_password": "SecretPassword",
    "chat_name": "My Investigation",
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

---

### 2. Execute Query

**Endpoint:** `POST /query`

**Description:** Execute a natural language query using stored session credentials and rules. This endpoint can be called multiple times per session.

**Request Body:**
```json
{
  "nl_query": "Show me authentication failures in the last hour",
  "chat_id": "d5dd8d80-8498-4bf7-ae82-dc3a7057fd25"
}
```

**Response:**
```json
{
  "success": true,
  "chat_id": "d5dd8d80-8498-4bf7-ae82-dc3a7057fd25",
  "nl_confidence": 0.89,
  "nl_validation": {
    "is_valid": true,
    "issues": [],
    "summary": {
      "total_issues": 0,
      "errors": 0,
      "warnings": 0
    }
  },
  "data": {
    "original_query": "Show me authentication failures in the last hour",
    "elasticsearch_query": {
      "query": {
        "bool": {
          "filter": [
            {
              "term": {
                "rule.groups": "authentication"
              }
            },
            {
              "range": {
                "@timestamp": {
                  "gte": "now-1h"
                }
              }
            }
          ],
          "must": []
        }
      },
      "size": 50,
      "sort": [
        {
          "@timestamp": {
            "order": "desc"
          }
        }
      ]
    },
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
    },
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
    "has_logs": true,
    "raw_wazuh_response": {...},
    "nlp_response": {...}
  }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "nl_query": "Show me authentication failures",
    "chat_id": "d5dd8d80-8498-4bf7-ae82-dc3a7057fd25"
  }'
```

---

### 3. List All Sessions

**Endpoint:** `GET /chats`

**Description:** Get a list of all active chat sessions.

**Response:**
```json
{
  "success": true,
  "chats": [
    {
      "chat_id": "d5dd8d80-8498-4bf7-ae82-dc3a7057fd25",
      "name": "Security Investigation Session",
      "created_at": "2025-09-21T08:47:31.294791",
      "total_queries": 5
    }
  ],
  "total_chats": 1
}
```

**Example:**
```bash
curl http://localhost:8000/chats
```

---

### 4. Get Session History

**Endpoint:** `GET /chats/{chat_id}`

**Description:** Get the complete history of a specific chat session.

**Path Parameters:**
- `chat_id` (string): The unique identifier of the chat session

**Response:**
```json
{
  "success": true,
  "chat_id": "d5dd8d80-8498-4bf7-ae82-dc3a7057fd25",
  "chat_name": "Security Investigation Session",
  "created_at": "2025-09-21T08:47:31.294791",
  "queries": [
    {
      "timestamp": "2025-09-21T08:48:00Z",
      "nl_query": "Show me authentication failures",
      "es_query": {...},
      "results_summary": {
        "total_hits": 150,
        "success": true
      }
    }
  ],
  "total_queries": 1
}
```

**Example:**
```bash
curl http://localhost:8000/chats/d5dd8d80-8498-4bf7-ae82-dc3a7057fd25
```

---

### 5. Create Empty Chat (Legacy)

**Endpoint:** `POST /chats`

**Description:** Create a new empty chat session (legacy endpoint). Use `/sessions` for new implementations.

**Request Body:**
```json
{
  "name": "New Chat"
}
```

**Response:**
```json
{
  "success": true,
  "chat_id": "fcfb9ae8-77ec-4d21-bd71-18bb5312f09e",
  "message": "Chat 'New Chat' created successfully"
}
```

---

### 6. Health Check

**Endpoint:** `GET /health`

**Description:** Check if the middleware service is running.

**Response:**
```json
{
  "status": "healthy",
  "service": "NLP SIEM Middleware"
}
```

---

## Data Models

### WazuhRule

```json
{
  "id": 5503,
  "description": "User login failed",
  "type": "authentication",
  "level": 5
}
```

**Field Descriptions:**
- `id` (integer): Unique rule identifier
- `description` (string): Human-readable rule description
- `type` (string): Rule category (authentication, system, security, sca, rootcheck)
- `level` (integer): Severity level (0-15)

### Rule Types

- **authentication**: Login events, password changes, user authentication
- **system**: System events, service status, hardware issues
- **security**: Security events, privilege escalation, suspicious activity
- **sca**: Security Configuration Assessment, policy compliance
- **rootcheck**: Rootkit detection, system integrity checks

### Severity Levels

- **0-3**: Informational/Low priority
- **4-6**: Medium priority, warnings
- **7-10**: High priority, significant events
- **11-15**: Critical priority, immediate attention required

---

## Error Handling

### Common Error Responses

**Session Not Found:**
```json
{
  "success": false,
  "chat_id": "invalid-uuid",
  "error": "Chat session invalid-uuid not found"
}
```

**Session Not Initialized:**
```json
{
  "success": false,
  "chat_id": "uuid-here",
  "error": "Session not initialized with credentials. Use /sessions endpoint first."
}
```

**NLP Model Error:**
```json
{
  "success": false,
  "chat_id": "uuid-here",
  "error": "Failed to connect to NLP model: Connection refused"
}
```

**Wazuh Connection Error:**
```json
{
  "success": false,
  "chat_id": "uuid-here",
  "error": "Wazuh returned error: 401 - Unauthorized"
}
```

---

## Workflow Examples

### Complete Investigation Workflow

**Step 1: Initialize Session**
```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "admin_username": "admin",
    "admin_password": "SecretPassword",
    "chat_name": "Malware Investigation",
    "rules": [
      {
        "id": 5501,
        "description": "Malware detected",
        "type": "security",
        "level": 12
      },
      {
        "id": 1001,
        "description": "System boot completed",
        "type": "system",
        "level": 2
      }
    ]
  }'
```

**Step 2: Initial Query**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "nl_query": "Show me malware detections from yesterday",
    "chat_id": "session-uuid-from-step1"
  }'
```

**Step 3: Follow-up Query**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{
    "nl_query": "Filter only high severity events",
    "chat_id": "session-uuid-from-step1"
  }'
```

**Step 4: Get Investigation History**
```bash
curl http://localhost:8000/chats/session-uuid-from-step1
```

---

## Configuration

### Environment Variables

- `NLP_MODEL_URL`: URL of the NLP model service (default: `http://localhost:5000`)
- `REDIS_HOST`: Redis server host (default: `localhost`)
- `REDIS_PORT`: Redis server port (default: `6379`)

### Dependencies

- FastAPI
- Redis
- httpx
- uvicorn

---

## Rate Limits

No rate limits are currently implemented. Consider implementing rate limiting for production use.

---

## Security Considerations

1. **Credentials Storage**: Admin credentials are stored in Redis with 7-day TTL
2. **SSL/TLS**: Use HTTPS in production environments
3. **Network Security**: Ensure proper firewall rules for Redis and API access
4. **Input Validation**: All inputs are validated using Pydantic models

---

## Troubleshooting

### Common Issues

**1. Redis Connection Error**
```
Error: Failed to connect to Redis
Solution: Ensure Redis is running on localhost:6379
```

**2. NLP Model Unavailable**
```
Error: Failed to connect to NLP model
Solution: Check if NLP model is running on localhost:5000
```

**3. Wazuh Authentication Failed**
```
Error: Wazuh returned error: 401 - Unauthorized
Solution: Verify admin credentials are correct
```

**4. Session Expired**
```
Error: Chat session not found
Solution: Sessions expire after 7 days. Create a new session.
```

---

## Interactive API Documentation

Visit `http://localhost:8000/docs` for interactive Swagger UI documentation.

Visit `http://localhost:8000/redoc` for alternative ReDoc documentation.
