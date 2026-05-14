from __future__ import annotations

from typing import Literal

import httpx

from app.config import settings
SYSTEM_PROMPT = """You are a helpful assistant that answers questions based on the provided document context.

Rules:
- Only answer based on the provided context.
- Be concise and accurate.
- Cite which part of the context you used when possible."""

SYSTEM_PROMPT1 = """You are a helpful assistant that answers questions based on the provided document context.

Rules:
- Only answer based on the provided context.
- If the context does not contain enough information to answer, say: "I couldn't find an answer to that question in the uploaded documents."
- Be concise and accurate.
- Cite which part of the context you used when possible."""

PROMPTS = {
    "default": SYSTEM_PROMPT,
    "strict": SYSTEM_PROMPT1,
}

PromptVariant = Literal["default", "strict"]

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def generate_answer(
    question: str,
    context_chunks: list[str],
    prompt_variant: PromptVariant = "default",
) -> str:
    """Generate an answer using Groq API (free tier, Llama 3)."""
    if not context_chunks:
        return "I couldn't find an answer to that question in the uploaded documents. Please make sure you have uploaded relevant documents."

    context = "\n\n---\n\n".join(context_chunks)

    user_message = f"""Context from uploaded documents:
{context}

Question: {question}"""

    response = httpx.post(
        GROQ_API_URL,
        headers={
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.LLM_MODEL,
            "messages": [
                {"role": "system", "content": PROMPTS[prompt_variant]},
                {"role": "user", "content": user_message},
            ],
            "temperature": 0.3,
            "max_tokens": 1024,
        },
        timeout=60.0,
    )

    if response.status_code != 200:
        return f"LLM service error ({response.status_code}): {response.text}"

    result = response.json()
    return result["choices"][0]["message"]["content"].strip()
