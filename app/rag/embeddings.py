from openai import OpenAI
from backend.app.core.config import settings

# OpenRouter supports embeddings via the same OpenAI-compatible endpoint
embedding_client = OpenAI(
    api_key=settings.openrouter_api_key,
    base_url=settings.openai_base_url,
)

def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """
    Generate embeddings using mistralai/mistral-embed-2312 via OpenRouter.
    Output dimension: 1024 — set your Pinecone index to dimension=1024.
    Cost: ~$0.10 per 1M tokens (very cheap for resume/demo usage).
    """
    response = embedding_client.embeddings.create(
        model=settings.embedding_model,
        input=texts,
        encoding_format="float",
    )
    return [item.embedding for item in response.data]
