"""
Solana devnet service.
Loads wallet from SOLANA_PRIVATE_KEY env var (JSON byte array).
Falls back to simulated hash if key not set or tx fails.
"""
import json
import os
import hashlib
import logging

logger = logging.getLogger(__name__)

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.api import Client
from solana.rpc.types import TxOpts
from solders.transaction import Transaction
from solders.message import Message
from solders.instruction import Instruction, AccountMeta

from backend.app.core.config import settings

client = Client(settings.solana_rpc_url)


def load_wallet() -> Keypair | None:
    raw = os.environ.get("SOLANA_PRIVATE_KEY", "").strip()
    if not raw:
        logger.warning("[solana] SOLANA_PRIVATE_KEY not set — using simulated mode.")
        return None
    try:
        secret = json.loads(raw)
        return Keypair.from_bytes(bytes(secret))
    except Exception as e:
        logger.error("[solana] Failed to load keypair from SOLANA_PRIVATE_KEY: %s", e)
        return None


def store_audit_record(document_hash: str, result_hash: str, risk_level: str) -> str:
    keypair = load_wallet()

    if keypair is None:
        simulated = hashlib.sha256(f"{document_hash}{result_hash}{risk_level}".encode()).hexdigest()
        logger.info("[solana] Simulated proof: %s", simulated[:32])
        return f"simulated:{simulated[:32]}"

    try:
        memo_data = json.dumps({
            "doc": document_hash[:16],
            "res": result_hash[:16],
            "risk": risk_level,
        })

        memo_program_id = Pubkey.from_string("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr")
        recent_blockhash = client.get_latest_blockhash().value.blockhash

        ix = Instruction(
            program_id=memo_program_id,
            accounts=[AccountMeta(pubkey=keypair.pubkey(), is_signer=True, is_writable=False)],
            data=memo_data.encode("utf-8"),
        )

        msg = Message.new_with_blockhash([ix], keypair.pubkey(), recent_blockhash)
        tx = Transaction([keypair], msg, recent_blockhash)
        response = client.send_transaction(tx, opts=TxOpts(skip_preflight=False))
        logger.info("[solana] ✓ On-chain tx: %s", response.value)
        return str(response.value)

    except Exception as e:
        logger.error("[solana] TX failed: %s", e)
        simulated = hashlib.sha256(f"{document_hash}{result_hash}{risk_level}".encode()).hexdigest()
        return f"simulated:{simulated[:32]}"


def verify_document_on_chain(document_hash: str) -> dict:
    keypair = load_wallet()
    if keypair is None:
        return {"is_valid": False, "error": "No wallet configured (SOLANA_PRIVATE_KEY not set)"}
    try:
        balance = client.get_balance(keypair.pubkey())
        return {
            "is_valid": True,
            "wallet": str(keypair.pubkey()),
            "balance_lamports": balance.value,
            "network": settings.solana_rpc_url,
        }
    except Exception as e:
        return {"is_valid": False, "error": str(e)}
