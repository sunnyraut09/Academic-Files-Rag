from dotenv import load_dotenv
from langchain_google_genai import (
    GoogleGenerativeAIEmbeddings,
    ChatGoogleGenerativeAI
)
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

# Our tiny knowledge base
knowledge = """
RAG stands for Retrieval-Augmented Generation.
RAG retrieves relevant information from a knowledge base
and gives that information to an LLM as context.
Embeddings convert text into vectors.
Chroma is a vector database used to store and search embeddings.
"""

# 1. Convert text into Documents
documents = [
    Document(page_content=knowledge)
]

# 2. Split into chunks
splitter = RecursiveCharacterTextSplitter(
    chunk_size=200,
    chunk_overlap=30
)

chunks = splitter.split_documents(documents)

# 3. Create embeddings
embeddings = GoogleGenerativeAIEmbeddings(
    model="gemini-embedding-001"
)

# 4. Store chunks in Chroma
vectorstore = Chroma.from_documents(
    chunks,
    embedding=embeddings
)

# 5. Retriever
retriever = vectorstore.as_retriever(
    search_kwargs={"k": 3}
)

# 6. Gemini
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash",
    temperature=0
)


def ask_rag(question):

    # Retrieve relevant chunks
    docs = retriever.invoke(question)

    context = "\n\n".join(
        doc.page_content for doc in docs
    )

    # Give retrieved context to Gemini
    prompt = f"""
    Answer the question using only the context.

    Context:
    {context}

    Question:
    {question}
    """

    response = llm.invoke(prompt)

    return {
        "answer": response.content,
        "sources": [doc.page_content for doc in docs]
    }