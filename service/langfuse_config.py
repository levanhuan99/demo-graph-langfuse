"""
service/langfuse_config.py — Langfuse Observability Integration
================================================================
Langfuse trace toàn bộ LLM calls trong LightRAG (insert + query).

Cơ chế hoạt động:
  - Thay vì dùng ollama_model_complete trực tiếp,
    ta tạo custom llm_model_func sử dụng Ollama's OpenAI-compatible API
    được bọc bởi langfuse.openai → mọi call đều tự động xuất hiện trên Langfuse dashboard.

⚠️  Lưu ý: Langfuse chỉ trace LLM calls qua OpenAI-compatible API.
    Embedding calls (nomic-embed-text) không được trace tự động.
    Dùng @observe để trace thủ công các operations khác.

Setup:
    cp .env.example .env
    # Điền LANGFUSE_SECRET_KEY, LANGFUSE_PUBLIC_KEY, LANGFUSE_HOST
    # Set LANGFUSE_ENABLE_TRACE=true
"""

import os
from functools import lru_cache


def is_langfuse_enabled() -> bool:
    """Kiểm tra Langfuse có được bật không qua env var."""
    return os.getenv("LANGFUSE_ENABLE_TRACE", "false").lower() == "true"


def load_env() -> None:
    """Load .env file nếu có."""
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass


@lru_cache(maxsize=1)
def get_langfuse_client():
    """
    Khởi tạo Langfuse client (singleton).
    Dùng để tạo manual traces, scores, và flush khi shutdown.
    """
    from langfuse import Langfuse
    return Langfuse(
        secret_key=os.getenv("LANGFUSE_SECRET_KEY"),
        public_key=os.getenv("LANGFUSE_PUBLIC_KEY"),
        host=os.getenv("LANGFUSE_HOST", "http://localhost:3000"),
    )


def get_traced_llm_func():
    """
    Tạo custom llm_model_func sử dụng Ollama OpenAI-compat API,
    bọc bởi Langfuse OpenAI instrumentation.

    Ollama expose endpoint OpenAI-compatible tại:
      http://localhost:11434/v1

    → langfuse.openai.OpenAI client tự động trace mọi call này.

    Returns:
        async callable tương thích với LightRAG llm_model_func interface.
    """
    from langfuse.openai import AsyncOpenAI  # Langfuse-instrumented client

    ollama_host = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    llm_model   = os.getenv("LLM_MODEL", "llama3:latest")

    # Client trỏ tới Ollama's OpenAI-compatible endpoint
    client = AsyncOpenAI(
        base_url=f"{ollama_host}/v1",
        api_key="ollama",  # Ollama không cần real API key
    )

    async def traced_llm_func(
        prompt: str,
        system_prompt: str | None = None,
        history_messages: list | None = None,
        keyword_extraction: bool = False,
        **kwargs,
    ) -> str:
        """
        Drop-in replacement cho ollama_model_complete với Langfuse tracing.
        Tương thích với LightRAG llm_model_func interface.
        """
        messages = []

        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        for msg in (history_messages or []):
            messages.append(msg)

        messages.append({"role": "user", "content": prompt})

        # Loại bỏ kwargs không tương thích với OpenAI API
        safe_kwargs = {k: v for k, v in kwargs.items()
                       if k in ("temperature", "max_tokens", "top_p", "stream")}

        response = await client.chat.completions.create(
            model=llm_model,
            messages=messages,
            **safe_kwargs,
        )
        return response.choices[0].message.content

    return traced_llm_func


def flush_langfuse() -> None:
    """
    Flush toàn bộ pending events sang Langfuse server.
    Gọi khi shutdown service.
    """
    if is_langfuse_enabled():
        try:
            lf = get_langfuse_client()
            lf.flush()
        except Exception:
            pass
