
from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from functools import lru_cache

from backend.timing import timed

load_dotenv()


@lru_cache(maxsize=1)
def get_embeddings():
    with timed("startup", "gemini_embedding_client_init"):
        embeddings = GoogleGenerativeAIEmbeddings(
            model="gemini-embedding-001",
            output_dimensionality=768
        )

    return embeddings
