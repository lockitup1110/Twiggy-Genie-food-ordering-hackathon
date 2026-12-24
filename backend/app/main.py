from fastapi import FastAPI

# Initialize the FastAPI application
app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform over MCP",
    version="1.0.0"
)


# Root endpoint
@app.get("/")
def root():
    return {
        "message": "Welcome to Twiggy Genie",
        "version": "1.0.0"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "twiggy-genie-backend"
    }
