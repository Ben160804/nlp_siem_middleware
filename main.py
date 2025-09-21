from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import httpx
import json
import redis
import uuid
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="NLP SIEM Middleware", version="1.0.0")

# Redis connection
redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True)

# Pydantic models for request/response
class WazuhRule(BaseModel):
    id: int
    description: str
    type: str  # authentication, system, security, sca, rootcheck
    level: int  # 0-15 severity level

class SessionInitRequest(BaseModel):
    admin_username: str
    admin_password: str
    rules: List[WazuhRule]
    chat_name: Optional[str] = "New Chat"

class QueryRequest(BaseModel):
    nl_query: str
    chat_id: str  # Required - must be an existing chat session

class SessionInitResponse(BaseModel):
    success: bool
    chat_id: str
    message: str

class QueryResponse(BaseModel):
    success: bool
    chat_id: str
    nl_confidence: Optional[float] = None
    nl_validation: Optional[Dict[str, Any]] = None
    data: Dict[str, Any] = None
    error: str = None

class CreateChatRequest(BaseModel):
    name: Optional[str] = "New Chat"

class CreateChatResponse(BaseModel):
    success: bool
    chat_id: str
    message: str

class ChatHistoryResponse(BaseModel):
    success: bool
    chat_id: str
    chat_name: str
    created_at: str
    queries: List[Dict[str, Any]]
    total_queries: int

class ChatListResponse(BaseModel):
    success: bool
    chats: List[Dict[str, Any]]
    total_chats: int

class NLPModelResponse(BaseModel):
    es_query: Dict[str, Any]

# Configuration
NLP_MODEL_URL = "http://localhost:5000"  # Updated to match your NLP model port

# Chat management functions
def create_chat_session(chat_name: str = "New Chat", admin_username: str = None, admin_password: str = None, rules: List[WazuhRule] = None) -> str:
    """Create a new chat session and return chat_id"""
    chat_id = str(uuid.uuid4())
    chat_data = {
        "chat_id": chat_id,
        "name": chat_name,
        "created_at": datetime.now().isoformat(),
        "queries": [],
        "admin_username": admin_username,
        "admin_password": admin_password,
        "rules": [rule.model_dump() for rule in rules] if rules else []
    }
    
    # Store in Redis with 7 days TTL
    redis_client.hset(f"chat:{chat_id}", mapping={
        "name": chat_name,
        "created_at": chat_data["created_at"],
        "queries": json.dumps([]),
        "admin_username": admin_username or "",
        "admin_password": admin_password or "",
        "rules": json.dumps([rule.model_dump() for rule in rules] if rules else [])
    })
    redis_client.expire(f"chat:{chat_id}", 7 * 24 * 3600)  # 7 days
    
    # Add to chat list
    redis_client.sadd("chat_list", chat_id)
    
    logger.info(f"Created new chat session: {chat_id}")
    return chat_id

def get_chat_session(chat_id: str) -> Optional[Dict[str, Any]]:
    """Get chat session data from Redis"""
    try:
        chat_data = redis_client.hgetall(f"chat:{chat_id}")
        if not chat_data:
            return None
        
        chat_data["queries"] = json.loads(chat_data.get("queries", "[]"))
        chat_data["rules"] = json.loads(chat_data.get("rules", "[]"))
        return chat_data
    except Exception as e:
        logger.error(f"Error getting chat session {chat_id}: {str(e)}")
        return None

def add_query_to_chat(chat_id: str, nl_query: str, es_query: Dict[str, Any], results: Dict[str, Any]):
    """Add a query and its results to chat history"""
    try:
        chat_data = get_chat_session(chat_id)
        if not chat_data:
            raise Exception(f"Chat session {chat_id} not found")
        
        query_entry = {
            "timestamp": datetime.now().isoformat(),
            "nl_query": nl_query,
            "es_query": es_query,
            "results_summary": {
                "total_hits": results.get("total_hits", 0),
                "success": True
            }
        }
        
        chat_data["queries"].append(query_entry)
        
        # Update Redis
        redis_client.hset(f"chat:{chat_id}", "queries", json.dumps(chat_data["queries"]))
        
        logger.info(f"Added query to chat {chat_id}")
    except Exception as e:
        logger.error(f"Error adding query to chat {chat_id}: {str(e)}")

def get_all_chats() -> List[Dict[str, Any]]:
    """Get list of all chat sessions"""
    try:
        chat_ids = redis_client.smembers("chat_list")
        chats = []
        
        for chat_id in chat_ids:
            chat_data = get_chat_session(chat_id)
            if chat_data:
                chats.append({
                    "chat_id": chat_id,
                    "name": chat_data["name"],
                    "created_at": chat_data["created_at"],
                    "total_queries": len(chat_data["queries"])
                })
        
        # Sort by created_at (newest first)
        chats.sort(key=lambda x: x["created_at"], reverse=True)
        return chats
    except Exception as e:
        logger.error(f"Error getting all chats: {str(e)}")
        return []

# API Endpoints
@app.post("/sessions", response_model=SessionInitResponse)
async def initialize_session(request: SessionInitRequest):
    """Initialize a new chat session with admin credentials and rules"""
    try:
        chat_id = create_chat_session(
            chat_name=request.chat_name,
            admin_username=request.admin_username,
            admin_password=request.admin_password,
            rules=request.rules
        )
        return SessionInitResponse(
            success=True,
            chat_id=chat_id,
            message=f"Session '{request.chat_name}' initialized with {len(request.rules)} rules"
        )
    except Exception as e:
        logger.error(f"Error initializing session: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/chats", response_model=CreateChatResponse)
async def create_chat(request: CreateChatRequest):
    """Create a new chat session (legacy endpoint)"""
    try:
        chat_id = create_chat_session(request.name)
        return CreateChatResponse(
            success=True,
            chat_id=chat_id,
            message=f"Chat '{request.name}' created successfully"
        )
    except Exception as e:
        logger.error(f"Error creating chat: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/chats", response_model=ChatListResponse)
async def list_chats():
    """Get list of all chat sessions"""
    try:
        chats = get_all_chats()
        return ChatListResponse(
            success=True,
            chats=chats,
            total_chats=len(chats)
        )
    except Exception as e:
        logger.error(f"Error listing chats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/chats/{chat_id}", response_model=ChatHistoryResponse)
async def get_chat_history(chat_id: str):
    """Get chat history for a specific chat"""
    try:
        chat_data = get_chat_session(chat_id)
        if not chat_data:
            raise HTTPException(status_code=404, detail="Chat not found")
        
        return ChatHistoryResponse(
            success=True,
            chat_id=chat_id,
            chat_name=chat_data["name"],
            created_at=chat_data["created_at"],
            queries=chat_data["queries"],
            total_queries=len(chat_data["queries"])
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting chat history: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Main endpoint that orchestrates the flow:
    1. Get stored credentials and rules from chat session
    2. Send NL query and rules to NLP model
    3. Extract elasticsearch_query from NLP response
    4. Execute ES query against Wazuh using stored credentials
    5. Store query in chat history
    6. Return formatted results with NLP metadata
    """
    try:
        # Get chat session data (including stored credentials and rules)
        chat_data = get_chat_session(request.chat_id)
        if not chat_data:
            raise Exception(f"Chat session {request.chat_id} not found")
        
        # Check if session has credentials and rules
        if not chat_data.get("admin_username") or not chat_data.get("admin_password"):
            raise Exception("Session not initialized with credentials. Use /sessions endpoint first.")
        
        if not chat_data.get("rules"):
            raise Exception("Session not initialized with rules. Use /sessions endpoint first.")
        
        logger.info(f"Processing query in chat {request.chat_id}: {request.nl_query}")
        logger.info(f"Using stored credentials for user: {chat_data['admin_username']}")
        logger.info(f"Using {len(chat_data['rules'])} stored rules")
        
        # Convert stored rules back to WazuhRule objects
        stored_rules = [WazuhRule(**rule) for rule in chat_data["rules"]]
        
        # Step 1: Get NLP response (simplified structure)
        nlp_response = await get_nlp_translation(request.nl_query, stored_rules)
        logger.info(f"NLP confidence: {nlp_response.get('confidence', 'N/A')}")
        logger.info(f"Full NLP response: {json.dumps(nlp_response, indent=2)}")
        
        # Step 2: Extract elasticsearch_query from NLP response
        es_query = nlp_response.get("elasticsearch_query", {})
        if not es_query:
            raise Exception("NLP model did not return elasticsearch_query")
        
        logger.info(f"Extracted ES query: {json.dumps(es_query, indent=2)}")
        
        # Step 3: Execute query against Wazuh using stored credentials
        wazuh_results = await execute_wazuh_query(
            chat_data["admin_username"], 
            chat_data["admin_password"], 
            es_query
        )
        logger.info(f"Wazuh returned {len(wazuh_results.get('hits', {}).get('hits', []))} results")
        
        # Step 4: Format results for frontend
        formatted_results = format_results(wazuh_results)
        
        # Step 5: Store query in chat history
        results_data = {
            "total_hits": formatted_results.get("search_stats", {}).get("total_hits", 0),
            "log_count": formatted_results.get("log_count", 0),
            "has_logs": formatted_results.get("has_logs", False),
            "nlp_confidence": nlp_response.get('confidence'),
            "nlp_validation": nlp_response.get('validation')
        }
        add_query_to_chat(request.chat_id, request.nl_query, es_query, results_data)
        
        return QueryResponse(
            success=True,
            chat_id=request.chat_id,
            nl_confidence=nlp_response.get('confidence'),
            nl_validation=nlp_response.get('validation'),
            data={
                "original_query": request.nl_query,
                "elasticsearch_query": es_query,
                "search_stats": formatted_results.get("search_stats", {}),
                "logs": formatted_results.get("logs", []),
                "log_count": formatted_results.get("log_count", 0),
                "has_logs": formatted_results.get("has_logs", False),
                "raw_wazuh_response": wazuh_results,
                "nlp_response": nlp_response  # Include full NLP response for debugging
            }
        )
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        return QueryResponse(
            success=False,
            chat_id=request.chat_id,
            error=str(e)
        )

async def get_nlp_translation(nl_query: str, rules: List[WazuhRule]) -> Dict[str, Any]:
    """
    Internal POST request to NLP model to translate natural language to ES DSL
    Sends NL query and Wazuh rules array to NLP model
    Returns simplified NLP response: {status, elasticsearch_query, confidence, validation}
    """
    try:
        # Convert Pydantic models to dict for JSON serialization
        rules_data = [rule.model_dump() for rule in rules]
        
        async with httpx.AsyncClient() as client:
            # Send POST request with NL query and rules
            response = await client.post(
                f"{NLP_MODEL_URL}/translate",  # Adjust endpoint as needed
                json={
                    "query": nl_query,
                    "rules": rules_data
                },
                timeout=30.0
            )
            response.raise_for_status()
            
            result = response.json()
            
            # Validate response structure
            if result.get("status") != "success":
                raise Exception(f"NLP model returned error status: {result.get('status')}")
            
            if "elasticsearch_query" not in result:
                raise Exception("NLP model response missing elasticsearch_query")
            
            return result
            
    except httpx.RequestError as e:
        raise Exception(f"Failed to connect to NLP model: {str(e)}")
    except httpx.HTTPStatusError as e:
        raise Exception(f"NLP model returned error: {e.response.status_code}")
    except Exception as e:
        raise Exception(f"Error getting NLP translation: {str(e)}")

async def execute_wazuh_query(username: str, password: str, es_query: Dict[str, Any]) -> Dict[str, Any]:
    """
    Internal POST request to Wazuh Elasticsearch to execute the ES query
    Uses credentials in URL format: https://username:password@host:port/path
    """
    try:
        # Construct Wazuh URL with credentials embedded
        wazuh_url = f"https://{username}:{password}@localhost:9200/wazuh-alerts-*/_search"
        
        # Prepare headers
        headers = {
            "Content-Type": "application/json"
        }
        
        logger.info(f"Executing query against: https://{username}:***@localhost:9200/wazuh-alerts-*/_search")
        logger.info(f"Query being sent to Wazuh: {json.dumps(es_query, indent=2)}")
        
        async with httpx.AsyncClient(verify=False) as client:  # verify=False for self-signed certs
            response = await client.post(
                wazuh_url,
                json=es_query,
                headers=headers,
                timeout=60.0
            )
            response.raise_for_status()
            
            return response.json()
            
    except httpx.RequestError as e:
        raise Exception(f"Failed to connect to Wazuh: {str(e)}")
    except httpx.HTTPStatusError as e:
        raise Exception(f"Wazuh returned error: {e.response.status_code} - {e.response.text}")
    except Exception as e:
        raise Exception(f"Error executing Wazuh query: {str(e)}")

def format_results(wazuh_results: Dict[str, Any]) -> Dict[str, Any]:
    """
    Format raw Wazuh results into comprehensive structure with actual log data
    """
    try:
        hits = wazuh_results.get('hits', {}).get('hits', [])
        total_hits = wazuh_results.get('hits', {}).get('total', {}).get('value', 0)
        
        # Format individual log entries
        formatted_logs = []
        for hit in hits:
            source = hit.get('_source', {})
            
            # Extract comprehensive log data
            log_entry = {
                "timestamp": source.get('@timestamp', ''),
                "rule": {
                    "id": source.get('rule', {}).get('id', ''),
                    "description": source.get('rule', {}).get('description', ''),
                    "level": source.get('rule', {}).get('level', ''),
                    "groups": source.get('rule', {}).get('groups', []),
                    "category": source.get('rule', {}).get('category', '')
                },
                "agent": {
                    "name": source.get('agent', {}).get('name', ''),
                    "ip": source.get('agent', {}).get('ip', ''),
                    "id": source.get('agent', {}).get('id', '')
                },
                "log": {
                    "level": source.get('log', {}).get('level', ''),
                    "logger": source.get('log', {}).get('logger', ''),
                    "message": source.get('message', ''),
                    "full_log": source.get('full_log', '')
                },
                "input": {
                    "type": source.get('input', {}).get('type', '')
                },
                "location": {
                    "file": source.get('location', {}).get('file', ''),
                    "line": source.get('location', {}).get('line', '')
                },
                "raw_source": source  # Complete raw data
            }
            
            formatted_logs.append(log_entry)
        
        # Return comprehensive results structure
        return {
            "search_stats": {
                "took": wazuh_results.get('took', 0),
                "timed_out": wazuh_results.get('timed_out', False),
                "total_hits": total_hits,
                "max_score": wazuh_results.get('hits', {}).get('max_score'),
                "shards": wazuh_results.get('_shards', {})
            },
            "logs": formatted_logs,
            "log_count": len(formatted_logs),
            "has_logs": len(formatted_logs) > 0
        }
        
    except Exception as e:
        logger.error(f"Error formatting results: {str(e)}")
        return {
            "search_stats": {},
            "logs": [],
            "log_count": 0,
            "has_logs": False,
            "error": str(e)
        }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "NLP SIEM Middleware"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
