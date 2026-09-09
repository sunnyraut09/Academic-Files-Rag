from backend.ingestion_pipeline import ingest_document


result = ingest_document("data/notes.pdf")

print(result)