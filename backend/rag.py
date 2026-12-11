
from backend.hybrid_search import retrieve_documents as hybrid_search
from backend.config import TOP_K_RESULTS, LLM_MODEL, TEMPERATURE
from langchain_google_genai import ChatGoogleGenerativeAI
from langsmith import traceable
from backend.timing import timed, log_summary


# Bounded generation time to avoid excessively long waits.
llm = ChatGoogleGenerativeAI(
    model=LLM_MODEL,
    temperature=TEMPERATURE,
    timeout=25,
    max_retries=2
)


@traceable(name="ask_rag")
def ask_rag(
    question: str,
    top_k: int = TOP_K_RESULTS,
    metadata_filter: dict | None = None
):
    """Retrieve relevant documents and generate an answer using Gemini."""

    question = str(question).strip()

    if not question:
        return {
            "answer": "Please provide a valid question.",
            "sources": []
        }

    if metadata_filter is not None and not isinstance(metadata_filter, dict):
        metadata_filter = None

    timings = {}

    # STEP 1: Retrieve relevant documents
    try:
        documents = hybrid_search(
            query=question,
            top_k=top_k,
            metadata_filter=metadata_filter,
            timings=timings
        )

        for i, document in enumerate(documents, start=1):
            print(f"\n[SOURCE {i}]")
            print("Metadata:", document.get("metadata", {}))

    except Exception as e:
        print(f"RAG SEARCH ERROR: {e}")
        log_summary("query", timings, status="retrieval_failed")

        return {
            "answer": "Document retrieval failed. Please try again.",
            "sources": []
        }

    if not documents:
        log_summary("query", timings, status="no_documents")

        return {
            "answer": "I don't have enough information in the provided notes.",
            "sources": []
        }

    # STEP 2: Prepare context
    context = "\n\n".join(
        document.get("text", "")
        for document in documents
        if document.get("text")
    )[:15000]

    if not context.strip():
        log_summary("query", timings, status="empty_context")

        return {
            "answer": "I don't have enough information in the provided notes.",
            "sources": []
        }

    # STEP 3: Build the academic RAG prompt
    prompt = f"""
You are an academic study assistant. Answer the student's question
using the provided document context.


Instructions:
1. Use ONLY the provided document context to answer.
2. Read all relevant context carefully before answering.
3. Ignore unrelated information.
4. Extract useful facts even if the text contains OCR errors,
   broken formatting, missing symbols, or unusual spacing.
5. Never guess or reconstruct information that is unreadable.
6. Include only facts explicitly supported by the provided context.
7. Do not add examples, specifications, model numbers,
   explanations, or definitions from outside knowledge.
8. If information is partially available, clearly identify
   which details are supported and which are missing.
9. If the context does not contain enough information,
   explicitly say: "I don't have enough information
   in the provided notes."
10. Do not claim that a fact appears in the document
    unless it is supported by the retrieved context.
11. Organize answers clearly using headings or numbered lists
    when appropriate.

Question:
{question}

Document context:
{context}

Answer:
"""

    generation_status = "ok"

    # STEP 4: Generate answer using Gemini
    try:
        with timed("query", "llm_generation", timings) as info:
            info["prompt_chars"] = len(prompt)

            response = llm.invoke(prompt)

        # Normalize Gemini response into a plain string.
        content = response.content

        if isinstance(content, str):
            final_answer = content.strip()

        elif isinstance(content, list):
            text_parts = [
                block.get("text", "")
                for block in content
                if isinstance(block, dict)
                and block.get("type") == "text"
            ]

            final_answer = "\n".join(
                part for part in text_parts if part.strip()
            ).strip()

        else:
            final_answer = ""

        if not final_answer:
            final_answer = (
                "I don't have enough information in the provided notes."
            )

    except Exception as e:
        error_message = f"{type(e).__name__}: {e}".upper()

        print(f"GEMINI ERROR: {e}")

        timings["llm_generation_FAILED"] = timings.pop(
            "llm_generation", 0.0
        )

        if (
            "RESOURCE_EXHAUSTED" in error_message
            or "429" in error_message
            or "QUOTA" in error_message
        ):
            generation_status = "generation_failed:429_RESOURCE_EXHAUSTED"

            final_answer = (
                "The Gemini API daily free-tier quota has been exhausted. "
                "Please try again after the quota resets."
            )

        elif (
            "DEADLINE_EXCEEDED" in error_message
            or "504" in error_message
            or "TIMEOUT" in error_message
        ):
            generation_status = "generation_failed:504_DEADLINE_EXCEEDED"

            final_answer = "The AI service is temporarily unavailable."

        elif "503" in error_message or "UNAVAILABLE" in error_message:
            generation_status = "generation_failed:503_UNAVAILABLE"

            final_answer = "The AI service is temporarily unavailable."

        elif (
            "500" in error_message
            or "INTERNAL SERVER ERROR" in error_message
        ):
            generation_status = "generation_failed:500_INTERNAL_SERVER_ERROR"

            final_answer = "The AI service is temporarily unavailable."

        else:
            generation_status = "generation_failed:OTHER"

            final_answer = "The AI service is temporarily unavailable."

    # STEP 5: Log timings and preserve retrieved sources
    log_summary("query", timings, status=generation_status)

    return {
        "answer": final_answer,
        "sources": [
            {
                "text": document.get("text", "No text found"),
                "score": document.get("score", 0.0),
                "metadata": document.get("metadata", {})
            }
            for document in documents
        ]
    }
