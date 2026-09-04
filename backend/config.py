import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
VECTOR_DB_DIR = BASE_DIR / "chroma_db"


ALLOWED_EXTENSIONS = {".pdf"}
MAX_FILE_SIZE_MB = 20

EMBEDDING_MODEL = "gemini-embedding-001"


LLM_MODEL = "gemini-2.5-flash"
TEMPERATURE = 0.0

TOP_K_RESULTS = 5

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")