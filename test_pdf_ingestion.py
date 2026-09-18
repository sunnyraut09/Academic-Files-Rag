from backend.pdf_ingestion import load_pdf
from backend.document_metadata import add_metadata
from backend.chunking import split_documents


# Step 1: Load the PDF
documents = load_pdf("data/notes.pdf")

# Step 2: Add clean metadata
documents = add_metadata(documents)

# Step 3: Split documents into chunks
chunks = split_documents(documents)


print("Number of original documents/pages:", len(documents))
print("Number of chunks:", len(chunks))

print("\nFirst chunk content:\n")
print(chunks[0].page_content)

print("\nFirst chunk metadata:\n")
print(chunks[0].metadata)