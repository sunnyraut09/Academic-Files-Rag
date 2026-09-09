from backend.vectorstore import get_pinecone_index


index = get_pinecone_index()

print("Successfully connected to Pinecone index!")

print("\nIndex stats:")
print(index.describe_index_stats())