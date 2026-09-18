from backend.embeddings import get_embeddings


embeddings = get_embeddings()

text = "ARM Cortex-M3 is a 32-bit RISC processor."

vector = embeddings.embed_query(text)

print("Text:")
print(text)

print("\nEmbedding vector length:")
print(len(vector))

print("\nFirst 10 values:")
print(vector[:10])