from backend.app.rag.embeddings import generate_embeddings
from backend.app.rag.vector_store import retrieve_chunks

def retrieve_relevant_chunks(query: str, doc_id: str) -> list[str]:
    query_embedding = generate_embeddings([query])[0]
    chunks = retrieve_chunks(query_embedding, doc_id)
    return chunks
