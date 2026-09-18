from backend.document_loader import load_document


documents = load_document("data/notes.pdf")

print("Number of documents:")
print(len(documents))

print("\nFirst document:")
print(documents[0].page_content[:500])