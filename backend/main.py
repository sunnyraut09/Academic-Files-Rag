from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.rag import ask_rag

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Backend is working!"}


@app.post("/ask")
def ask(question: dict):

    result = ask_rag(
        question["question"]
    )

    return result