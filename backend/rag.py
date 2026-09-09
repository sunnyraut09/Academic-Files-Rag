from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.embeddings import get_embeddings
from backend.vectorstore import search_chunks


load_dotenv()


# Embedding model used for converting the user's question into a vector
embeddings_model = get_embeddings()


# LLM used to generate the final answer
llm = ChatGoogleGenerativeAI(
    model="gemini-3.6-flash",
)


def ask_rag(question):

    # 1. Convert the user's question into an embedding
    query_embedding = embeddings_model.embed_query(question)

    # 2. Search Pinecone for the most relevant chunks
    results = search_chunks(
        query_embedding,
        top_k=3
    )

    # 3. Extract text from retrieved chunks
    context_parts = []

    for match in results.matches:
        text = match.metadata.get("text", "")

        if text:
            context_parts.append(text)

    context = "\n\n".join(context_parts)

    # 4. Send retrieved context to Gemini
    prompt = f"""
Answer the question using only the provided context.

Context:
{context}

Question:
{question}
"""

    response = llm.invoke(prompt)

    # 5. Convert Gemini's content into a simple string
    answer_text = response.content

    if isinstance(answer_text, list):
        answer_text = "".join(
            item.get("text", "")
            for item in answer_text
            if isinstance(item, dict)
        )

    # 6. Return a clean API response
    return {
        "answer": answer_text,
        "sources": [
            {
                "source": match.metadata.get("source", ""),
                "page": match.metadata.get("page", ""),
                "score": round(match.score, 4)
            }
            for match in results.matches
        ]
    }