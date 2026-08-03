import httpx
from typing import List, Dict
from app.core.config import settings


def build_prompt(question: str, chunks: List[Dict]) -> str:
    """
    Builds the prompt we send to the LLM.

    Args:
        question: The user's question
        chunks: Retrieved chunks from Chroma with metadata

    Returns:
        A formatted prompt string
    """
    context_parts = []
    for i, chunk in enumerate(chunks):
        context_parts.append(
            f"[Chunk {i + 1} — Page {chunk['page_number']} of {chunk['filename']}]\n"
            f"{chunk['text']}"
        )

    context = "\n\n".join(context_parts)

    prompt = f"""You are a helpful research assistant. Your job is to answer 
questions based ONLY on the provided document context below.

Important rules:
- Only use information from the provided context
- If the answer is not in the context, respond with exactly: "NO_INFO_FOUND"
- Never make up information
- Always be concise and direct

---DOCUMENT CONTEXT---
{context}
---END CONTEXT---

Question: {question}

Answer:"""

    return prompt


async def generate_answer(question: str, chunks: List[Dict]) -> str:
    """
    Sends the question + retrieved chunks to OpenRouter
    and returns the LLM's answer.

    Args:
        question: The user's question
        chunks: Retrieved chunks from Chroma (with page numbers)

    Returns:
        The LLM's answer as a string
    """
    prompt = build_prompt(question, chunks)

    async with httpx.AsyncClient() as client:
        response = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost:3000",
                "X-Title": "RAG Research Assistant"
            },
            json={
                "model": settings.OPENROUTER_MODEL,
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "max_tokens": 1000,
                "temperature": 0.1
            },
            timeout=60.0
        )

    # Check for errors
    if response.status_code != 200:
        raise Exception(f"OpenRouter API error: {response.status_code} {response.text}")

    # Extract the answer from the response
    data = response.json()
    
    # Log the full response for debugging
    print(f"\nOpenRouter response: {data}")
    
    # Check if choices exists in response
    if "choices" not in data:
        raise Exception(f"Unexpected OpenRouter response format: {data}")

    answer = data["choices"][0]["message"]["content"]

    return answer.strip()