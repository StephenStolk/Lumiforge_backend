# Lumiforge — AI Compliance Copilot

> **FastAPI + RAG + Solana blockchain verification for policy compliance analysis**  
> Built with LangChain, Pinecone, OpenRouter (free LLMs), and Solana devnet.

---

## Architecture

```
Frontend (Vercel)  →  Backend API (Railway / Render)
                              ↓
                    OpenRouter (free LLMs via OpenAI-compatible API)
                    Pinecone   (vector store for RAG)
                    Solana     (devnet — blockchain audit trail)
```

---

## Quick Start (local)

```bash
cp .env.example .env
# Fill in OPENROUTER_API_KEY and PINECONE_API_KEY

pip install -r requirements.txt
uvicorn main:app --reload
```

Visit `http://localhost:8000/docs` for the auto-generated Swagger UI.

---

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `OPENROUTER_API_KEY` | ✅ | Get free at [openrouter.ai](https://openrouter.ai) |
| `PINECONE_API_KEY` | ✅ | Get free at [pinecone.io](https://pinecone.io) |
| `PINECONE_INDEX_NAME` | ✅ | Default: `compliance-copilot` |
| `SOLANA_PRIVATE_KEY` | ❌ | JSON byte array. Omit for ephemeral demo key |
| `LLM_MODEL` | ❌ | Default: `meta-llama/llama-3.3-70b-instruct:free` |
| `EMBEDDING_MODEL` | ❌ | Default: `mistralai/mistral-embed` |

---

## Free Models (OpenRouter)

These work with a free OpenRouter account (no credits needed):

| Model | Use |
|-------|-----|
| `meta-llama/llama-3.3-70b-instruct:free` | LLM (default) |
| `google/gemma-3-27b-it:free` | Alternative LLM |
| `mistralai/mistral-embed` | Embeddings (paid, ~$0.001/1k tokens) |

> For a fully-free setup, self-host embeddings with `sentence-transformers` — see the note in `app/rag/embeddings.py`.

---

## Deployment

### Option A — Railway (Recommended, free tier)

1. Push your code to a GitHub repo
2. Go to [railway.app](https://railway.app) → New Project → Deploy from GitHub
3. Select your repo — Railway auto-detects the `Dockerfile`
4. Add environment variables in the Railway dashboard (Variables tab)
5. Your backend gets a public URL like `https://lumiforge-backend.up.railway.app`

**Update your frontend** to point to this URL.

### Option B — Render (free tier, sleeps after 15 min inactivity)

1. Push to GitHub
2. Go to [render.com](https://render.com) → New → Web Service
3. Connect your repo — Render uses the `render.yaml` automatically
4. Add env vars in the Render dashboard
5. Deploy

### Option C — Fly.io (generous free tier, doesn't sleep)

```bash
# Install flyctl: https://fly.io/docs/hands-on/install-flyctl/
flyctl auth login
flyctl launch          # auto-detects Dockerfile
flyctl secrets set OPENROUTER_API_KEY=sk-or-v1-...
flyctl secrets set PINECONE_API_KEY=pcsk_...
flyctl secrets set PINECONE_INDEX_NAME=compliance-copilot
flyctl deploy
```

### Option D — Docker (any VPS / local)

```bash
docker build -t lumiforge-backend .
docker run -p 8000:8000 \
  -e OPENROUTER_API_KEY=... \
  -e PINECONE_API_KEY=... \
  -e PINECONE_INDEX_NAME=compliance-copilot \
  lumiforge-backend
```

---

## Pinecone Setup

1. Sign up at [pinecone.io](https://pinecone.io) (free tier)
2. Create an index:
   - **Name**: `compliance-copilot`
   - **Dimension**: `1024` (for `mistralai/mistral-embed`)
   - **Metric**: `cosine`
   - **Cloud**: AWS, region `us-east-1` (free tier)

---

## Solana Devnet Setup (optional but looks great on a demo)

```bash
# Install Solana CLI
sh -c "$(curl -sSfL https://release.anza.xyz/stable/install)"

# Generate a keypair
solana-keygen new --outfile ~/.config/solana/id.json

# Get the public key
solana address

# Airdrop free devnet SOL (run 2-3 times for enough balance)
solana airdrop 2 <YOUR_PUBKEY> --url devnet

# Export the keypair as a JSON array for the env var
cat ~/.config/solana/id.json
# Paste this output as SOLANA_PRIVATE_KEY in your deployment env vars
```

Without a funded key, the backend returns a `simulated:<hash>` proof string — still useful for demos.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | Health check |
| `POST` | `/api/upload` | Upload a PDF policy document |
| `POST` | `/api/analyze` | Run compliance analysis (RAG + AI) |
| `GET` | `/api/verify/{doc_id}` | Verify document on Solana |
| `GET` | `/api/documents` | List uploaded documents |
| `POST` | `/api/mcp/suggest-controls` | AI control recommendations |
| `POST` | `/api/mcp/ai-auditor` | Simulate a compliance audit |
| `POST` | `/api/mcp/query` | Natural language compliance Q&A |
| `POST` | `/api/mcp/gap-detection` | Find missing controls |
| `GET` | `/api/mcp/agents` | List available AI agents |
| `GET` | `/docs` | Swagger UI |

---

## Resume Description

> **Lumiforge — AI Compliance Copilot** | FastAPI · LangChain · Pinecone · Solana  
> Built a RAG-powered compliance analysis platform where users upload policy documents and receive structured compliance reports mapped to SOC2, GDPR, ISO 27001, HIPAA, and PCI-DSS controls. Backend integrates vector similarity search (Pinecone) with LLM agents (OpenRouter) for gap detection, AI-simulated audits, and natural-language policy Q&A. Every analysis is cryptographically anchored to the Solana blockchain via the Memo Program, providing tamper-proof audit trails. Deployed on Railway (backend) and Vercel (frontend).
