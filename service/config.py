"""
Category 1: Core / SDK — LLM & Embedding Configuration
=======================================================
Cấu hình LightRAG sử dụng Ollama local:
  - LLM  : llama3:latest  (chạy sẵn trên máy)
  - Embed : nomic-embed-text  (768 dims, đã pull sẵn)
"""

import os
import numpy as np
from lightrag.utils import wrap_embedding_func_with_attrs
from lightrag.llm.ollama import ollama_model_complete, ollama_embed

# ─── Ollama endpoints ────────────────────────────────────────────────────────
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
LLM_MODEL   = os.getenv("LLM_MODEL",   "llama3:latest")
EMBED_MODEL  = os.getenv("EMBED_MODEL",  "nomic-embed-text")

# ─── Working / storage directory ─────────────────────────────────────────────
WORKING_DIR = os.getenv("WORKING_DIR", "./data/storage")

# ─── Embedding dimensions ─────────────────────────────────────────────────────
# nomic-embed-text produces 768-dim vectors
EMBEDDING_DIM       = 768
EMBEDDING_MAX_TOKEN = 8192

# ─── LLM kwargs ───────────────────────────────────────────────────────────────
# Tăng context window lên 32 k (Ollama mặc định chỉ 8 k, LightRAG cần ≥ 32 k)
LLM_MODEL_KWARGS = {
    "host": OLLAMA_HOST,
    "options": {"num_ctx": 32768},
}


# ─── Embedding function ───────────────────────────────────────────────────────
@wrap_embedding_func_with_attrs(
    embedding_dim=EMBEDDING_DIM,
    max_token_size=EMBEDDING_MAX_TOKEN,
    model_name=EMBED_MODEL,
)
async def embedding_func(texts: list[str]) -> np.ndarray:
    """
    Wrap ollama_embed để tạo vector embeddings với nomic-embed-text.
    Decorator @wrap_embedding_func_with_attrs gắn metadata (dim, token-size, name)
    vào function — LightRAG đọc metadata này khi khởi tạo vector store.
    """
    return await ollama_embed.func(
        texts,
        embed_model=EMBED_MODEL,
        host=OLLAMA_HOST,
    )


# ─── LLM function ─────────────────────────────────────────────────────────────
# Dùng trực tiếp ollama_model_complete từ lightrag.llm.ollama
llm_model_func = ollama_model_complete
