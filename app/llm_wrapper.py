# llm_wrapper.py
import os
from app.llm_vllm_client import call_vllm

USE_VLLM = os.getenv("USE_VLLM", "0") == "1"


async def llm_generate(prompt: str):
    """Mock yerine gerçek Qwen modeli isteğe bağlı devreye girer."""
    
    if USE_VLLM:
        # Qwen/vLLM aktif
        return await call_vllm(prompt)

    # MOCK MODU (test ederken hızlı)
    return f"[MOCK LLM YANITI]\n\nPrompt alındı:\n{prompt}"

