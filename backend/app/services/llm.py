import re
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import settings


def build_prompt(question: str, chunks: List[Dict[str, Any]]) -> str:
    """Build a prompt that asks the model to identify its supporting passage."""
    context_parts = []

    for i, chunk in enumerate(chunks, start=1):
        context_parts.append(
            f"[Passage {i} — Page {chunk['page_number']} of {chunk['filename']}]\n"
            f"{chunk['text']}"
        )

    context = "\n\n".join(context_parts)

    return f"""You are a helpful research assistant. Answer the question using only the document passages below.

Rules:
- Use only information stated in the passages.
- Do not make up or infer facts that the passages do not support.
- Choose the single passage that most directly supports your answer.
- If the passages do not contain the answer, write NO_INFO_FOUND as the answer and NONE as the source passage.
- Return your response in exactly this format:

ANSWER:
Your concise answer here

SOURCE_PASSAGE:
The 1-based passage number

For an answer not found in the passages, use:

ANSWER:
NO_INFO_FOUND

SOURCE_PASSAGE:
NONE

---DOCUMENT PASSAGES---
{context}
---END DOCUMENT PASSAGES---

Question: {question}
"""


def _extract_text(content: Any) -> str:
    """Extract text from common OpenRouter chat message content formats."""
    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):
        text_parts = [
            part["text"]
            for part in content
            if isinstance(part, dict) and isinstance(part.get("text"), str)
        ]
        return "\n".join(text_parts).strip()

    return ""


def _parse_model_result(
    content: str,
    chunk_count: int,
) -> Dict[str, Optional[Any]]:
    """Parse and validate the answer and selected passage number."""
    match = re.search(
        r"(?:^|\n)SOURCE_PASSAGE:\s*(NONE|\d+)\s*$",
        content.strip(),
        flags=re.IGNORECASE,
    )

    if not match:
        raise ValueError("The response did not include a valid SOURCE_PASSAGE.")

    answer = content[:match.start()].strip()
    answer = re.sub(r"^ANSWER:\s*", "", answer, count=1, flags=re.IGNORECASE)
    source_text = match.group(1).upper()

    if not answer:
        raise ValueError("The response did not include an answer.")

    if answer.strip().upper() == "NO_INFO_FOUND":
        return {
            "answer": "NO_INFO_FOUND",
            "source_passage": None,
        }

    if source_text == "NONE":
        raise ValueError("The response gave an answer without a source passage.")

    source_passage = int(source_text)

    if source_passage < 1 or source_passage > chunk_count:
        raise ValueError("The selected source passage does not exist.")

    return {
        "answer": answer.strip(),
        "source_passage": source_passage,
    }


async def generate_answer(
    question: str,
    chunks: List[Dict[str, Any]],
) -> Dict[str, Optional[Any]]:
    """
    Send the question and retrieved passages to OpenRouter.

    Tries the primary model first, then the configured fallback model if the
    primary request fails or returns an empty or invalid response.
    """
    prompt = build_prompt(question, chunks)

    model_candidates = [settings.OPENROUTER_MODEL]
    fallback_model = getattr(settings, "OPENROUTER_FALLBACK_MODEL", "").strip()

    if fallback_model and fallback_model not in model_candidates:
        model_candidates.append(fallback_model)

    last_error = None

    async with httpx.AsyncClient(timeout=60.0) as client:
        for model_name in model_candidates:
            try:
                response = await client.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                        "Content-Type": "application/json",
                        "HTTP-Referer": "http://localhost:3000",
                        "X-Title": "RAG Research Assistant",
                    },
                    json={
                        "model": model_name,
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt,
                            }
                        ],
                        "max_tokens": 1000,
                        "temperature": settings.LLM_TEMPERATURE,
                    },
                )
            except httpx.RequestError as exc:
                last_error = f"{model_name} request failed: {exc}"
                print(last_error)
                continue

            if response.status_code != 200:
                last_error = (
                    f"{model_name} returned HTTP {response.status_code}: "
                    f"{response.text[:500]}"
                )
                print(last_error)
                continue

            try:
                data = response.json()
                choices = data.get("choices")

                if not choices:
                    raise ValueError("OpenRouter returned no completion choices.")

                choice = choices[0]
                message = choice.get("message") or {}
                content = _extract_text(message.get("content"))

                print(
                    "OpenRouter response: "
                    f"model={data.get('model', model_name)}, "
                    f"finish_reason={choice.get('finish_reason')}, "
                    f"content_chars={len(content)}"
                )

                if not content:
                    raise ValueError("OpenRouter returned an empty message.")

                result = _parse_model_result(content, len(chunks))
                usage = data.get("usage")
                if not isinstance(usage, dict):
                    usage = {}
                result.update(
                    {
                        "model_used": data.get("model") or model_name,
                        "fallback_used": model_name != settings.OPENROUTER_MODEL,
                        "prompt_tokens": usage.get("prompt_tokens"),
                        "completion_tokens": usage.get("completion_tokens"),
                    }
                )
                return result

            except (ValueError, TypeError, KeyError) as exc:
                last_error = f"{model_name} returned an unusable response: {exc}"
                print(last_error)
                continue

    raise Exception(
        f"All configured OpenRouter models failed. Last error: {last_error}"
    )
