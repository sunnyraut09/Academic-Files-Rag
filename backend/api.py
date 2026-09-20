import os
from fastapi import APIRouter, HTTPException, UploadFile, File
from pydantic import BaseModel, Field


from backend.rag import ask_rag
# --- NEW CHANGE: Import the tool that adds documents to your database ---
from backend.ingestion_pipeline import ingest_document
from backend.config import UPLOAD_DIR

router = APIRouter()

class QuestionInput(BaseModel):
    question: str = Field(..., max_length=2000)

@router.get("/")
def home():
    return {"message": "Backend is working!"}

@router.post("/ask")
def ask(request: QuestionInput):
    print("HELLO FROM BACKEND FOLDER!")
    try:
        result = ask_rag(
            request.question
        )
        return result
    except Exception as e:
        print(e)
        raise HTTPException(status_code=500, detail="The server encountered an error.")

# --- NEW CHANGE: Create the /upload route to receive the file from React ---
@router.post("/upload")
def upload_file(file: UploadFile = File(...)):
    try:
        # 1. Create the uploads folder if it does not exist yet
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        
        # 2. Save the uploaded file into that folder
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            buffer.write(file.file.read())
            
        # 3. Send the saved file to your database pipeline
        result = ingest_document(file_path)
        
        return result
        
    except Exception as e:
        print(f"UPLOAD ERROR: {e}")
        raise HTTPException(status_code=500, detail="Failed to process the document.")