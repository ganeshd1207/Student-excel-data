from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine
from dotenv import load_dotenv
import database_model
import upload_excel

# Load environment variables from .env file
load_dotenv()

# Create database tables
database_model.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Student Excel Data Handler", version="1.0.0")

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(
    upload_excel.router,
    prefix="/api",
    tags=["Student Data"]
)

@app.get("/")
def read_root():
    """Health check endpoint"""
    return {
        "message": "Student Excel Data Handler API is running",
        "version": "1.0.0",
        "status": "running"
    }
