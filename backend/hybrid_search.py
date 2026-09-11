from vectorstore import index
from embeddings import embedding_model
from config import TOP_K_RESULTS

def retrieve_documents(
    query: str,
    top_k: int = TOP_K_RESULTS,
    metadata_filter: dict | None = None
):
    """
    Retrieve the most relevant document chunks from Pinecone.
    """

    # --- NEW CHANGE: Stop the process if the user typed nothing ---
    if not query or not query.strip():
        return []

    # --- NEW CHANGE: Cut the text down if the user pastes too much text ---
    if len(query) > 2000:
        query = query[:2000]

    # --- NEW CHANGE: Reset to default if the frontend sends a negative number ---
    if top_k <= 0:
        top_k = TOP_K_RESULTS

    # --- NEW CHANGE: Start try block to safely handle internet/database going offline ---
    try:
        # 1. Convert user's question into an embedding
        query_vector = embedding_model.embed_query(query)

        # 2. Search Pinecone
        results = index.query(
            vector=query_vector,
            top_k=top_k,
            include_metadata=True,
            filter=metadata_filter
        )
    # --- NEW CHANGE: Catch the error and return an empty list so the app does not crash ---
    except Exception as error:
        print(f"Network error: {error}")
        return []

    # 3. Convert Pinecone results into a clean structure
    documents = []

    for match in results["matches"]:
        metadata = match.get("metadata", {})

        documents.append({
            # --- NEW CHANGE: Add 'or "No text found"' so it never returns None ---
            "text": metadata.get("text") or "No text found",
            "score": match.get("score"),
            "metadata": metadata
        })

    return documents