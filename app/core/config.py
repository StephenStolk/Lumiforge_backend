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

    # Supabase
    supabase_url: str = ""
    supabase_service_key: str = ""    # service role key (bypasses RLS — backend only)
    supabase_anon_key: str = ""       # anon key (for JWT verification)

    # Solana devnet
    solana_rpc_url: str = "https://api.devnet.solana.com"

    # App
    app_env: str = "development"      # development | production
    cors_origins: str = "*"           # comma-separated in prod e.g. "https://lumiforge.vercel.app"

    class Config:
        env_file = ".env"

settings = Settings()
