from pinecone import Pinecone
from backend.app.core.config import settings

pc = Pinecone(api_key=settings.pinecone_api_key)
index = pc.Index(settings.pinecone_index_name)

def upsert_chunk(doc_id: str, chunks: list[str], embeddings: list[list[float]]):
    vectors = []
    for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
        vectors.append({
            "id": f"{doc_id}#{i}",
            "values": embedding,
             "metadata": {"doc_id": doc_id, "chunk_index": i, "text": chunk}
        })
    index.upsert(vectors=vectors)
    

def retrieve_chunks(query_embedding: list[float], doc_id: str, top_k: int = 5) -> list[str]:
    results = index.query(
        vector=query_embedding,
        top_k=top_k,
        filter={"doc_id": {"$eq": doc_id}},
        include_metadata=True
    )
    
    return [match.metadata["text"] for match in results.matches]
    