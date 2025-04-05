# auth-service/app/main.py
from fastapi import FastAPI
from .routes import router

app = FastAPI(title="Auth Service", description="Authentication and Authorization Service")

app.include_router(router, prefix="/api/auth", tags=["auth"])

@app.get("/health")
def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)