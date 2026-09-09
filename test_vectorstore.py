from backend.pdf_ingestion import load_pdf
from backend.document_metadata import add_metadata
from backend.chunking import split_documents
from backend.embeddings import get_embeddings
from backend.vectorstore import create_vectorstore


# Step 1: Load PDF
documents = load_pdf("data/notes.pdf")

# Step 2: Clean metadata
documents = add_metadata(documents)

# Step 3: Split into chunks
chunks = split_documents(documents)

# Step 4: Get embedding model
embeddings = get_embeddings()

# Step 5: Create Chroma vector store
vectorstore = create_vectorstore(chunks, embeddings)


# Step 6: Test similarity search
query = "What is ARM Cortex-M3?"

results = vectorstore.similarity_search(
    query,
    k=2
)


print("Query:")
print(query)

print("\nNumber of chunks found:")
print(len(results))

print("\n--- Most Relevant Result ---\n")
print(results[0].page_content)

print("\nMetadata:")
print(results[0].metadata)