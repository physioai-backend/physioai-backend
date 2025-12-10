# llm_vllm_client.py
import os
import httpx

VLLM_URL = os.getenv("VLLM_URL", "http://vllm:8000/v1")
MODEL_NAME = os.getenv("MODEL_NAME", "Qwen/Qwen2.5-3B-Instruct-AWQ")

async def call_vllm(prompt: str):
    """vLLM (Qwen2.5) ile gerçek LLM yanıtı al."""
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": "You are a helpful physiotherapy assistant."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.1,
        "max_tokens": 400
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(f"{VLLM_URL}/chat/completions", json=payload)
        r.raise_for_status()
        data = r.json()

    return data["choices"][0]["message"]["content"]
