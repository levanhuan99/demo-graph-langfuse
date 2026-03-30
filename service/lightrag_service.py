"""
Category 1: Core / SDK — LightRAG Service Wrapper
===================================================
Quản lý toàn bộ vòng đời của một LightRAG instance:
  initialize() → insert() → query() → finalize()

Sử dụng Singleton pattern để toàn ứng dụng dùng chung một instance.
"""

import os
import asyncio
from lightrag import LightRAG, QueryParam
from lightrag.utils import setup_logger

from .config import (
    WORKING_DIR,
    LLM_MODEL,
    LLM_MODEL_KWARGS,
    embedding_func,
    llm_model_func,
)
from .langfuse_config import is_langfuse_enabled, get_traced_llm_func, load_env

load_env()  # load .env nếu có

setup_logger("lightrag", level="INFO")


class LightRAGService:
    """
    Singleton wrapper cho LightRAG core.

    Flow:
        1. Tạo LightRAG instance với cấu hình LLM + Embedding (CAT 1).
        2. Khai báo storage backends (CAT 3).
        3. Gọi initialize_storages() — BẮT BUỘC trước khi dùng.
        4. insert() — Chunk → Extract KG → Embed → Store.
        5. query()  — Retrieve → Generate (các mode ở CAT 2).
        6. finalize_storages() — Đóng kết nối khi shutdown.
    """

    _instance: "LightRAGService | None" = None

    def __init__(self) -> None:
        self.rag: LightRAG | None = None
        self._initialized = False

    # ── Singleton ────────────────────────────────────────────────────────────
    @classmethod
    def get_instance(cls) -> "LightRAGService":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    # ── Initialize ───────────────────────────────────────────────────────────
    async def initialize(self) -> None:
        """
        Khởi tạo LightRAG và toàn bộ storage backends.

        Category 3 — Default storage stack:
          KV          : JsonKVStorage           (JSON file, cache LLM + chunks)
          Vector      : NanoVectorDBStorage     (built-in vector DB)
          Graph       : NetworkXStorage         (in-memory NetworkX graph)
          Doc-status  : JsonDocStatusStorage    (tracking trạng thái xử lý doc)
        """
        if self._initialized:
            return

        os.makedirs(WORKING_DIR, exist_ok=True)

        # ── Chọn LLM func: Langfuse-traced hoặc default Ollama ────────────────
        if is_langfuse_enabled():
            active_llm_func = get_traced_llm_func()
            active_llm_kwargs: dict = {}   # OpenAI client tự quản lý options
            setup_logger("langfuse", level="INFO")
            print("🔍 Langfuse tracing ENABLED — traces sẽ xuất hiện trên dashboard")
        else:
            active_llm_func = llm_model_func
            active_llm_kwargs = LLM_MODEL_KWARGS

        # ── Category 1: Tạo LightRAG với Ollama config ───────────────────────
        self.rag = LightRAG(
            working_dir=WORKING_DIR,

            # LLM (llama3:latest via Ollama)
            llm_model_func=active_llm_func,
            llm_model_name=LLM_MODEL,
            llm_model_kwargs=active_llm_kwargs,

            # Embedding (nomic-embed-text via Ollama)
            embedding_func=embedding_func,

            # ── Category 3: Storage backends ─────────────────────────────────
            kv_storage="JsonKVStorage",            # lưu chunks, LLM cache, KV data
            vector_storage="NanoVectorDBStorage",  # lưu embedding vectors
            graph_storage="NetworkXStorage",       # lưu entity/relation graph
            doc_status_storage="JsonDocStatusStorage",  # tracking doc status

            # Chunking config
            chunk_token_size=1200,
            chunk_overlap_token_size=100,

            # Cache LLM responses để tiết kiệm thời gian khi re-run
            enable_llm_cache=True,
            enable_llm_cache_for_entity_extract=True,

            # Entity extraction language
            addon_params={"language": "English"},
        )

        # ⚠️ QUAN TRỌNG: phải gọi initialize_storages() trước khi dùng
        await self.rag.initialize_storages()
        self._initialized = True

    # ── Insert ───────────────────────────────────────────────────────────────
    async def insert(
        self,
        text: str | list[str],
        doc_ids: str | list[str] | None = None,
        file_paths: str | list[str] | None = None,
    ) -> None:
        """
        Insert tài liệu vào LightRAG.

        Pipeline nội bộ:
          1. Chunk văn bản → danh sách text chunks.
          2. LLM extract entities & relations → Knowledge Graph (CAT 5).
          3. Tạo embeddings cho chunks, entities, relations.
          4. Lưu vào KV / Vector / Graph / DocStatus storage (CAT 3).
        """
        self._check_initialized()
        kwargs: dict = {}
        if doc_ids:
            kwargs["ids"] = [doc_ids] if isinstance(doc_ids, str) else doc_ids
        if file_paths:
            kwargs["file_paths"] = (
                [file_paths] if isinstance(file_paths, str) else file_paths
            )
        await self.rag.ainsert(text, **kwargs)

    # ── Query ────────────────────────────────────────────────────────────────
    async def query(
        self,
        question: str,
        mode: str = "hybrid",
        top_k: int = 60,
        response_type: str = "Multiple Paragraphs",
        stream: bool = False,
        conversation_history: list | None = None,
    ) -> str:
        """
        Truy vấn knowledge base (Category 2 — Query Modes).

        mode có thể là:
          naive   — vector search thuần (không dùng KG)
          local   — tìm kiếm context cục bộ quanh entities
          global  — sử dụng kiến thức toàn cục từ KG
          hybrid  — kết hợp local + global
          mix     — tích hợp KG + vector retrieval (recommended)
        """
        self._check_initialized()
        param = QueryParam(
            mode=mode,
            top_k=top_k,
            response_type=response_type,
            stream=stream,
            conversation_history=conversation_history or [],
        )
        return await self.rag.aquery(question, param=param)

    # ── Document management ──────────────────────────────────────────────────
    async def delete_document(self, doc_id: str) -> None:
        """Xóa document và rebuild lại KG cho các entities liên quan."""
        self._check_initialized()
        await self.rag.adelete_by_doc_id(doc_id)

    # ── Export ───────────────────────────────────────────────────────────────
    def export_data(self, output_path: str, file_format: str = "csv") -> None:
        """Export toàn bộ entities + relations ra file."""
        self._check_initialized()
        self.rag.export_data(output_path, file_format=file_format)

    # ── Finalize ─────────────────────────────────────────────────────────────
    async def finalize(self) -> None:
        """Đóng tất cả storage connections khi shutdown."""
        if self.rag and self._initialized:
            await self.rag.finalize_storages()
            self._initialized = False
            # Flush pending Langfuse events trước khi tắt
            from .langfuse_config import flush_langfuse
            flush_langfuse()

    # ── Helpers ──────────────────────────────────────────────────────────────
    def _check_initialized(self) -> None:
        if not self._initialized or self.rag is None:
            raise RuntimeError(
                "LightRAGService chưa được khởi tạo. "
                "Gọi await service.initialize() trước."
            )

    @property
    def is_ready(self) -> bool:
        return self._initialized
