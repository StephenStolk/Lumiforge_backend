from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    # OpenRouter
    openrouter_api_key: str
    openai_base_url: str = "https://openrouter.ai/api/v1"
    llm_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    llm_fallback_models: List[str] = [
        "openai/gpt-oss-120b:free",
        "google/gemma-3-27b-it:free",
        "nvidia/nemotron-3-nano-30b-a3b:free",
        "openrouter/free",
    ]
    embedding_model: str = "mistralai/mistral-embed-2312"

    # Pinecone
    pinecone_api_key: str
    pinecone_index_name: str = "compliance-copilot"

    # Supabase — supabase_service_key is what supabase.py reads
    supabase_url: str = ""
    supabase_service_key: str = ""   # was "supabase_key" — fixed to match supabase.py
    supabase_anon_key: str = "" 

    # Solana
    solana_rpc_url: str = "https://api.devnet.solana.com"

    # App
    app_env: str = "development"
    cors_origins: str = "*"

    class Config:
        env_file = ".env"

settings = Settings()
