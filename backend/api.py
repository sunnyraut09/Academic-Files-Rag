from fastapi import APIRouter, HTTPException
# --- NEW CHANGE: Import BaseModel to create strict rules for data ---
from pydantic import BaseModel, Field

from rag import ask_rag

router = APIRouter()

# --- NEW CHANGE: Define exactly what the incoming data should look like ---
class QuestionInput(BaseModel):
    # It must be a text string, and we limit it to 2000 characters to prevent massive file uploads
    question: str = Field(..., max_length=2000)

@router.get("/")
def home():
    return {"message": "Backend is working!"}

# --- NEW CHANGE: Use our strict QuestionInput instead of a generic dict ---
@router.post("/ask")
def ask(request: QuestionInput):
    # --- NEW CHANGE: Wrap everything in a try block for top-level crash protection ---
    try:
        # --- NEW CHANGE: Access the question safely using request.question ---
        result = ask_rag(
            request.question
        )
        return result
    except Exception as e:
        # If the server completely breaks, return a safe error message instead of crashing
        raise HTTPException(status_code=500, detail="The server encountered an error processing your request.")