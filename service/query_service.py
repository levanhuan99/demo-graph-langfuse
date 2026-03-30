"""
Category 2: Retrieval / Query Modes
=====================================
Định nghĩa và giải thích tất cả 5 chế độ truy vấn của LightRAG.

Mỗi mode quyết định cách kết hợp vector search và knowledge graph
khi tạo context để trả lời câu hỏi.
"""

from typing import Literal
from lightrag import QueryParam

# ── Type alias ───────────────────────────────────────────────────────────────
QueryMode = Literal["naive", "local", "global", "hybrid", "mix"]

# ── Mô tả từng mode ──────────────────────────────────────────────────────────
QUERY_MODE_DESCRIPTIONS: dict[str, dict] = {
    "naive": {
        "name": "Naive Search",
        "vi": "Tìm kiếm vector thuần túy",
        "desc": (
            "Chỉ dùng vector similarity search trên text chunks. "
            "Không sử dụng Knowledge Graph. Tương tự RAG truyền thống. "
            "Nhanh nhất, phù hợp câu hỏi đơn giản, factual."
        ),
        "use_kg": False,
        "use_vector": True,
    },
    "local": {
        "name": "Local Context Search",
        "vi": "Tìm kiếm context cục bộ",
        "desc": (
            "Tìm kiếm trong vùng context cục bộ quanh các entities liên quan. "
            "Dùng KG để tìm các entity gần nhau, lấy relations và mô tả. "
            "Phù hợp câu hỏi về thông tin cụ thể, chi tiết của một entity."
        ),
        "use_kg": True,
        "use_vector": True,
    },
    "global": {
        "name": "Global Knowledge Search",
        "vi": "Tìm kiếm kiến thức toàn cục",
        "desc": (
            "Sử dụng kiến thức toàn cục từ Knowledge Graph: aggregate các "
            "relations và descriptions trên toàn đồ thị. "
            "Phù hợp câu hỏi high-level, tổng quan, so sánh giữa nhiều concepts."
        ),
        "use_kg": True,
        "use_vector": False,
    },
    "hybrid": {
        "name": "Hybrid Search",
        "vi": "Tìm kiếm kết hợp local + global",
        "desc": (
            "Kết hợp local retrieval và global retrieval. "
            "Lấy context từ cả hai nguồn rồi merge lại. "
            "Cân bằng giữa chi tiết (local) và tổng quan (global)."
        ),
        "use_kg": True,
        "use_vector": True,
    },
    "mix": {
        "name": "Mix Search (Recommended)",
        "vi": "Tích hợp KG + vector retrieval",
        "desc": (
            "Tích hợp cả Knowledge Graph traversal lẫn vector retrieval. "
            "Dùng thêm reranker (nếu có) để sắp xếp lại kết quả. "
            "Hiệu suất cao nhất, được khuyến nghị là default mode."
        ),
        "use_kg": True,
        "use_vector": True,
    },
}


# ── Factory ───────────────────────────────────────────────────────────────────
def create_query_param(
    mode: QueryMode = "hybrid",
    top_k: int = 60,
    response_type: str = "Multiple Paragraphs",
    stream: bool = False,
    conversation_history: list | None = None,
    user_prompt: str | None = None,
) -> QueryParam:
    """
    Factory tạo QueryParam với đầy đủ tùy chọn.

    Args:
        mode            : query mode (naive/local/global/hybrid/mix)
        top_k           : số lượng top items retrieve
        response_type   : định dạng response ("Multiple Paragraphs", "Bullet Points", ...)
        stream          : streaming response
        conversation_history : lịch sử hội thoại (multi-turn)
        user_prompt     : hướng dẫn thêm cho LLM xử lý kết quả (không ảnh hưởng retrieval)
    """
    param = QueryParam(
        mode=mode,
        top_k=top_k,
        response_type=response_type,
        stream=stream,
        conversation_history=conversation_history or [],
    )
    if user_prompt:
        param.user_prompt = user_prompt
    return param


# ── Demo: query tất cả modes ─────────────────────────────────────────────────
async def query_all_modes(service, question: str) -> dict[str, str]:
    """
    Query với tất cả 5 modes và trả về kết quả so sánh.
    Hữu ích để đánh giá sự khác biệt giữa các chế độ.
    """
    results: dict[str, str] = {}
    for mode in QUERY_MODE_DESCRIPTIONS:
        try:
            result = await service.query(question, mode=mode)
            results[mode] = result
        except Exception as exc:
            results[mode] = f"[Error] {exc}"
    return results
