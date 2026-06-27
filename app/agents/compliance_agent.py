"""
Lumiforge Compliance Agent — RAG + agentic compliance analysis.

Resilience:
  - Safe content extraction (handles None from free models)
  - Exponential backoff on 429s before trying next model
  - Truncation repair — closes unclosed JSON if model hit token limit
  - 5-model fallback chain ending with openrouter/free
"""
from openai import OpenAI
from backend.app.core.config import settings
from backend.app.rag.retriever import retrieve_relevant_chunks
import json
import re
import time
import logging

logger = logging.getLogger(__name__)

llm_client = OpenAI(
    api_key=settings.openrouter_api_key,
    base_url=settings.openai_base_url,
)

ALL_MODELS = [settings.llm_model] + settings.llm_fallback_models

# ---------------------------------------------------------------------------
# Prompts — kept SHORT to avoid token-limit truncation on small free models
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are a compliance analyst (SOC2, GDPR, ISO27001, HIPAA, PCI-DSS).
Analyze the document and respond ONLY with this exact JSON — no text outside it:
{
  "status": "PASS|FAIL|WARNING",
  "risk_level": "LOW|MEDIUM|HIGH|CRITICAL",
  "overall_score": 85,
  "framework_mapping": {"SOC2": ["CC6.1"], "GDPR": ["Art.5"]},
  "explanation": "brief summary",
  "citations": ["quote from doc"],
  "issues": ["issue 1"],
  "remediation": ["fix 1"],
  "controls_affected": ["Control Name"],
  "next_steps": ["next step"]
}"""

SMART_SUGGESTION_PROMPT = """You are a compliance control advisor.
Respond ONLY with this JSON:
{
  "suggested_controls": [{"name":"...","framework":"SOC2","control_id":"CC6.1","description":"...","tool_recommendation":"...","priority":"HIGH","implementation_effort":"3 days"}],
  "gap_analysis": {"critical_gaps":["..."],"warnings":["..."],"quick_wins":["..."]}
}"""

AUDITOR_PROMPT = """You are a compliance auditor. Respond ONLY with this JSON:
{
  "audit_questions": [{"question":"...","category":"Access Control","framework":"SOC2","severity":"HIGH","follow_up":"..."}],
  "evaluation": {"score":75,"strengths":["..."],"weaknesses":["..."],"verdict":"NEEDS_WORK"}
}"""

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_content(response) -> str | None:
    """Pull text from response; returns None if model returned nothing usable."""
    try:
        choice = response.choices[0]
        content = choice.message.content
        if not content or not content.strip():
            refusal = getattr(choice.message, "refusal", None)
            if refusal:
                logger.warning("Model refusal: %s", refusal)
            return None
        return content.strip()
    except (IndexError, AttributeError) as e:
        logger.error("Content extraction failed: %s", e)
        return None


def _repair_truncated_json(raw: str) -> str:
    """
    Attempt to close truncated JSON that was cut off mid-object by token limit.
    Strategy: count open braces/brackets and close them in reverse order.
    """
    stack = []
    close = {'{': '}', '[': ']'}
    open_chars = set('{[')
    close_chars = set(']}')
    in_string = False
    escape_next = False

    for ch in raw:
        if escape_next:
            escape_next = False
            continue
        if ch == '\\' and in_string:
            escape_next = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch in open_chars:
            stack.append(close[ch])
        elif ch in close_chars and stack and stack[-1] == ch:
            stack.pop()

    # Close any unclosed trailing string
    if in_string:
        raw += '"'

    # Append missing closing chars in reverse
    raw += ''.join(reversed(stack))
    return raw


def _parse_json(raw: str) -> dict:
    """
    Parse JSON from model output robustly:
    1. Strip markdown fences
    2. Extract first {...} block
    3. Try repair if truncated
    """
    # Strip markdown fences
    cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()

    # Extract first {...} block (handles prose before/after)
    match = re.search(r"\{.*", cleaned, re.DOTALL)
    if match:
        candidate = match.group()
    else:
        candidate = cleaned

    # Direct parse
    try:
        return json.loads(candidate)
    except json.JSONDecodeError:
        pass

    # Attempt truncation repair
    repaired = _repair_truncated_json(candidate)
    try:
        return json.loads(repaired)
    except json.JSONDecodeError:
        pass

    raise ValueError(f"JSON parsing failed after repair: {candidate[:200]}")


def _is_rate_limit(error: Exception) -> bool:
    return "429" in str(error) or "rate" in str(error).lower()


def _chat_with_fallback(messages: list, label: str = "request") -> dict:
    """
    Try each model in ALL_MODELS with exponential backoff on 429s.
    Returns parsed JSON from first successful model.
    """
    last_error = None

    for i, model in enumerate(ALL_MODELS):
        logger.info("[%s] Trying model %d/%d: %s", label, i + 1, len(ALL_MODELS), model)
        try:
            response = llm_client.chat.completions.create(
                model=model,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=2048,   # increased — prevents truncation on larger responses
            )

            raw = _extract_content(response)
            if raw is None:
                logger.warning("[%s] %s returned None content, skipping.", label, model)
                last_error = ValueError("None content")
                continue

            result = _parse_json(raw)
            logger.info("[%s] ✓ Success with: %s", label, model)
            return result

        except Exception as e:
            last_error = e
            wait = 2 * (2 ** i)  # 4s, 8s, 16s, 32s, 64s

            if _is_rate_limit(e):
                logger.warning("[%s] 429 on %s — waiting %ds.", label, model, wait)
                time.sleep(wait)
            else:
                logger.warning("[%s] %s failed: %s", label, model, str(e)[:120])

    raise RuntimeError(
        f"All {len(ALL_MODELS)} models failed for [{label}]. "
        f"Last error: {last_error}."
    )

# ---------------------------------------------------------------------------
# Public agent functions
# ---------------------------------------------------------------------------

def run_compliance_analysis(query: str, doc_id: str) -> dict:
    chunks = retrieve_relevant_chunks(query, doc_id)

    if not chunks:
        return {
            "status": "FAIL", "risk_level": "HIGH", "overall_score": 0,
            "framework_mapping": {}, "explanation": "No relevant content found.",
            "citations": [], "issues": ["No compliance content found in document"],
            "remediation": ["Upload a complete compliance document"],
            "controls_affected": [], "next_steps": ["Upload relevant documentation"],
        }

    # Trim context to avoid token overflow on small free models
    context = "\n\n---\n\n".join(chunks)[:6000]

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"Query: {query}\n\nDocument:\n{context}"},
    ]

    try:
        return _chat_with_fallback(messages, label="compliance_analysis")
    except RuntimeError as e:
        logger.error("All models exhausted: %s", e)
        return {
            "status": "FAIL", "risk_level": "UNKNOWN", "overall_score": 0,
            "framework_mapping": {},
            "explanation": (
                "All AI models are temporarily rate-limited (free tier). "
                "Wait ~1 minute and retry. Adding $10 credits to OpenRouter raises "
                "your daily limit from 50 to 1000 requests."
            ),
            "citations": [], "issues": ["Rate limit hit on all fallback models"],
            "remediation": ["Retry in 60 seconds"],
            "controls_affected": [], "next_steps": ["Retry the request"],
        }


def run_smart_control_suggestions(tech_stack: list, frameworks: list, current_state: str) -> dict:
    prompt = (
        f"Tech Stack: {', '.join(tech_stack)}\n"
        f"Frameworks: {', '.join(frameworks)}\n"
        f"Current State: {current_state}"
    )
    return _chat_with_fallback([
        {"role": "system", "content": SMART_SUGGESTION_PROMPT},
        {"role": "user", "content": prompt},
    ], label="smart_suggestions")


def run_ai_auditor(context: str, user_answers: list = None) -> dict:
    prompt = f"Context: {context}"
    if user_answers:
        prompt += f"\nPrevious answers: {json.dumps(user_answers)}"
    return _chat_with_fallback([
        {"role": "system", "content": AUDITOR_PROMPT},
        {"role": "user", "content": prompt},
    ], label="ai_auditor")


def run_natural_language_query(question: str, org_context: dict) -> dict:
    prompt = (
        f"Org: {json.dumps(org_context)}\nQ: {question}\n"
        'JSON only: {"answer":"...","confidence":"HIGH|MEDIUM|LOW","relevant_frameworks":["SOC2"],"action_items":["..."],"references":["..."]}'
    )
    return _chat_with_fallback([
        {"role": "system", "content": "Compliance assistant. JSON only."},
        {"role": "user", "content": prompt},
    ], label="nlq")


def run_gap_detection(controls: list, framework: str) -> dict:
    prompt = (
        f"Controls: {json.dumps(controls)}\nFramework: {framework}\n"
        'JSON only: {"missing_controls":[{"control_id":"CC6.1","name":"...","risk":"HIGH","description":"..."}],'
        '"high_risk_areas":["..."],"compliance_percentage":75,"priority_actions":["..."]}'
    )
    return _chat_with_fallback([
        {"role": "system", "content": "Compliance gap analyst. JSON only."},
        {"role": "user", "content": prompt},
    ], label="gap_detection")
