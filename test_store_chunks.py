from backend.pdf_ingestion import load_pdf
from backend.document_metadata import add_metadata
from backend.chunking import split_documents
from backend.embeddings import get_embeddings
from backend.vectorstore import store_chunks


# 1. Load PDF
documents = load_pdf("data/notes.pdf")


# 2. Add metadata
documents = add_metadata(documents)


# 3. Split documents into chunks
chunks = split_documents(documents)


# 4. Create embeddings
embeddings_model = get_embeddings()

embeddings = embeddings_model.embed_documents(
    [chunk.page_content for chunk in chunks]
)


# 5. Store chunks in Pinecone
store_chunks(chunks, embeddings)