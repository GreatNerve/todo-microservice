from fastapi import FastAPI, Request, HTTPException
import httpx
from starlette.responses import JSONResponse

app = FastAPI()

# Define the service URLs (assuming they are hosted locally for now)
AUTH_SERVICE_URL = "http://auth-service:8001"
TASK_SERVICE_URL = "http://task-service:8002"
DOCUMENT_SERVICE_URL = "http://document-service:8003"

# HTTPX client to make requests to other services
client = None

# Initialize the httpx client when the application starts
@app.on_event("startup")
async def startup():
    global client
    client = httpx.AsyncClient(timeout=10)  # Setting timeout of 10 seconds

@app.on_event("shutdown")
async def shutdown():
    await client.aclose()  # Properly close the client when the app shuts down

@app.middleware("http")
async def proxy_request(request: Request, call_next):
    """
    Proxy the incoming requests to the respective services
    """
    path = request.url.path
    target_url = None
    
    # Auth service routes
    if path.startswith("/auth/"):
        target_url = f"{AUTH_SERVICE_URL}{path[5:]}"
    
    # Task service routes
    elif path.startswith("/task/"):
        target_url = f"{TASK_SERVICE_URL}{path[6:]}"
    
    # Document service routes
    elif path.startswith("/document/"):
        target_url = f"{DOCUMENT_SERVICE_URL}{path[9:]}"
    
    # If no matching service, return error
    if target_url is None:
        return JSONResponse(content={"message": "Not found"}, status_code=404)
    
    try:
        # Forward the request to the target service
        response = await client.request(
            method=request.method,
            url=target_url,
            headers=request.headers.raw,
            data=await request.body(),
        )
        
        # Check if the response is JSON
        if response.headers.get("content-type", "").startswith("application/json"):
            return JSONResponse(content=response.json(), status_code=response.status_code)
        
        # Otherwise, return the raw response text (for non-JSON responses)
        return JSONResponse(content=response.text, status_code=response.status_code)
    
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"Error forwarding the request: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
