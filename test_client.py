import requests
import json

# Test the updated FastAPI middleware with session-based flow
def test_initialize_session():
    """Test initializing a new session with credentials and rules"""
    url = "http://localhost:8000/sessions"
    
    data = {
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
            },
            {
                "id": 1001,
                "description": "System boot completed",
                "type": "system",
                "level": 2
            },
            {
                "id": 5501,
                "description": "Malware detected",
                "type": "security",
                "level": 12
            }
        ]
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Initialize Session - Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.json().get("chat_id")
    except Exception as e:
        print(f"Error initializing session: {e}")
        return None

def test_query_with_session(chat_id):
    """Test query using existing session (no credentials/rules needed)"""
    url = "http://localhost:8000/query"
    
    data = {
        "nl_query": "Show me authentication failures in the last hour",
        "chat_id": chat_id
    }
    
    try:
        response = requests.post(url, json=data)
        print(f"Query with Session - Status Code: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    except Exception as e:
        print(f"Error executing query: {e}")

def test_multiple_queries_same_session(chat_id):
    """Test multiple queries in the same session"""
    url = "http://localhost:8000/query"
    
    queries = [
        "Show me malware detections from yesterday",
        "Filter only high severity events",
        "Show me system boot events"
    ]
    
    for i, query in enumerate(queries, 1):
        data = {
            "nl_query": query,
            "chat_id": chat_id
        }
        
        try:
            response = requests.post(url, json=data)
            print(f"Query {i} - Status Code: {response.status_code}")
            print(f"Query: {query}")
            print(f"Success: {response.json().get('success')}")
            print(f"Confidence: {response.json().get('nl_confidence')}")
            print("---")
        except Exception as e:
            print(f"Error executing query {i}: {e}")

def test_chat_history(chat_id):
    """Test getting chat history"""
    url = f"http://localhost:8000/chats/{chat_id}"
    
    try:
        response = requests.get(url)
        print(f"Chat History - Status Code: {response.status_code}")
        print(f"Total Queries: {response.json().get('total_queries')}")
        print(f"Chat Name: {response.json().get('chat_name')}")
    except Exception as e:
        print(f"Error getting chat history: {e}")

if __name__ == "__main__":
    print("=== Testing Session-Based Flow ===")
    
    # Test 1: Initialize session with credentials and rules
    print("\n1. Initializing session with credentials and rules...")
    chat_id = test_initialize_session()
    
    if chat_id:
        # Test 2: Single query using session
        print(f"\n2. Executing query using session {chat_id}...")
        test_query_with_session(chat_id)
        
        # Test 3: Multiple queries in same session
        print(f"\n3. Executing multiple queries in same session...")
        test_multiple_queries_same_session(chat_id)
        
        # Test 4: Get chat history
        print(f"\n4. Getting chat history...")
        test_chat_history(chat_id)
    
    print("\n=== Test Complete ===")
