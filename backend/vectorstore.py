
import os

from dotenv import load_dotenv
from pinecone import Pinecone
from functools import lru_cache

from backend.timing import timed

load_dotenv()


@lru_cache(maxsize=1)
def get_pinecone_index():

    api_key = os.getenv("PINECONE_API_KEY")
    index_name = os.getenv("PINECONE_INDEX_NAME")

    if not api_key:
        raise ValueError("PINECONE_API_KEY not found in environment variables")

    if not index_name:
        raise ValueError("PINECONE_INDEX_NAME not found in environment variables")

    with timed("startup", "pinecone_client_init"):
        pc = Pinecone(api_key=api_key)
        index = pc.Index(index_name)

    return index


def delete_document_vectors(document_id):
    """
    Delete only vectors belonging to the specified document.
    Other documents remain untouched.
    """

    if not isinstance(document_id, str) or not document_id.strip():
        raise ValueError("A non-empty document_id is required to delete vectors.")

    document_id = document_id.strip()
    index = get_pinecone_index()

    index.delete(
        filter={
            "document_id": {"$eq": document_id}
        }
    )

    print(f"[PINECONE] Deleted existing vectors for document: {document_id}")


def store_chunks(chunks, embeddings, batch_size=50):

    index = get_pinecone_index()

    vectors = []

    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):

        vector_id = f"{chunk.metadata['document_id']}-chunk-{i}"

        metadata = {
            "text": chunk.page_content,
            "document_id": chunk.metadata.get("document_id", ""),
            "source": chunk.metadata.get("source", ""),
            "page": str(chunk.metadata.get("page", "")),
        }

        vectors.append({
            "id": vector_id,
            "values": embedding,
            "metadata": metadata
        })

    for start in range(0, len(vectors), batch_size):

        batch = vectors[start:start + batch_size]
        index.upsert(vectors=batch)

    print(f"{len(vectors)} chunks stored successfully in Pinecone!")


def search_chunks(query_embedding, top_k=3):

    index = get_pinecone_index()

    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        include_metadata=True
    )

    return results
