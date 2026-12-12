from backend.vectorstore import get_pinecone_index
from backend.embeddings import get_embeddings
from backend.config import TOP_K_RESULTS
from backend.timing import timed

def retrieve_documents(
    query: str,
    top_k: int = TOP_K_RESULTS,
    metadata_filter: dict | None = None,
    timings: dict | None = None
):
    """
    Retrieve the most relevant document chunks from Pinecone.

    `timings` is optional: if a dict is passed, the query_embedding and
    pinecone_retrieval durations (seconds) are stored in it so the caller
    can print one summary line. Results are returned exactly as before.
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
        index = get_pinecone_index()
        embedding_model = get_embeddings()
        # 1. Convert user's question into an embedding

        # --- NEW CHANGE: Print the exact question being searched ---
        print(f"STEP 1: Converting question to numbers: {query}")
        with timed("query", "query_embedding", timings):
            query_vector = embedding_model.embed_query(query)


# --- NEW CHANGE: Print right before asking Pinecone ---
        print("STEP 2: Searching Pinecone database...")
        # 2. Search Pinecone
        with timed("query", "pinecone_retrieval", timings) as info:
            results = index.query(
                vector=query_vector,
                top_k=top_k,
                include_metadata=True,
                filter=metadata_filter
            )
            info["top_k"] = top_k

        # --- NEW CHANGE: Print how many results Pinecone actually found ---
        match_count = len(results.get("matches", []))
        print(f"STEP 3: Pinecone found {match_count} matches.")

        
    # --- NEW CHANGE: Catch the error and return an empty list so the app does not crash ---
    except Exception as error:
        print(f"RETRIEVAL ERROR: {error}")
        raise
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

    # Log the real similarity scores (rank order) so retrieval quality can be
    # studied from the backend logs. Text is not logged, only source/page/score.
    score_log = " | ".join(
        f"#{rank} score={document['score']:.4f} "
        f"{document['metadata'].get('source', '?')} p.{document['metadata'].get('page', '?')}"
        for rank, document in enumerate(documents, start=1)
        if document["score"] is not None
    )
    print(f"[RETRIEVAL] returned={len(documents)} :: {score_log}")

    return documents