from backend.embeddings import get_embeddings
from backend.vectorstore import search_chunks


# Create embedding model
embeddings_model = get_embeddings()


# User query
query = "What is ARM Cortex-M3?"


# Convert query into an embedding vector
query_embedding = embeddings_model.embed_query(query)


# Search Pinecone
results = search_chunks(
    query_embedding,
    top_k=3
)


print("Query:")
print(query)


print("\nNumber of matches:")
print(len(results.matches))


# Display retrieved results
for i, match in enumerate(results.matches, start=1):

    print(f"\n--- Result {i} ---")

    print("\nScore:")
    print(match.score)

    print("\nText:")
    print(match.metadata["text"])

    print("\nSource:")
    print(match.metadata["source"])

    print("\nPage:")
    print(match.metadata["page"])