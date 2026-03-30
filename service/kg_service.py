"""
Category 5: Graph / Knowledge Graph Features
=============================================
Các thao tác trực tiếp lên Knowledge Graph:
  - CRUD entities và relations
  - Insert custom KG structure
  - Merge entities
  - Export graph data
  - Lấy graph data để visualize
"""

import os
import networkx as nx
from lightrag import LightRAG


class KnowledgeGraphService:
    """
    Service layer cho Knowledge Graph operations.

    LightRAG tự động extract KG từ documents khi insert(),
    nhưng class này cho phép thao tác thủ công lên graph:
      - Tạo entity / relation mới
      - Sửa / xóa entity / relation
      - Insert KG structure tùy chỉnh
      - Merge các entity trùng lặp
    """

    def __init__(self, rag_service) -> None:
        self._rag_service = rag_service

    @property
    def rag(self) -> LightRAG:
        if not self._rag_service.rag:
            raise RuntimeError("LightRAGService chưa initialize.")
        return self._rag_service.rag

    # ── Entity CRUD ───────────────────────────────────────────────────────────

    def create_entity(self, name: str, data: dict) -> dict:
        """
        Tạo entity mới trong KG.

        Args:
            name : tên entity (unique key)
            data : {"description": "...", "entity_type": "person|org|tech|..."}
        """
        return self.rag.create_entity(name, data)

    def edit_entity(self, name: str, data: dict) -> dict:
        """
        Cập nhật entity hiện có.
        Nếu data có key 'entity_name' → đổi tên entity (rename).
        """
        return self.rag.edit_entity(name, data)

    async def delete_entity(self, name: str) -> None:
        """
        Xóa entity + tất cả relations của nó.
        Tự động cập nhật vector store và graph store.
        """
        await self.rag.adelete_by_entity(name)

    # ── Relation CRUD ─────────────────────────────────────────────────────────

    def create_relation(self, src: str, tgt: str, data: dict) -> dict:
        """
        Tạo relation giữa 2 entities.

        Args:
            src  : entity nguồn
            tgt  : entity đích
            data : {"description": "...", "keywords": "...", "weight": 1.0}
        """
        return self.rag.create_relation(src, tgt, data)

    def edit_relation(self, src: str, tgt: str, data: dict) -> dict:
        """Cập nhật relation giữa 2 entities."""
        return self.rag.edit_relation(src, tgt, data)

    async def delete_relation(self, src: str, tgt: str) -> None:
        """Xóa relation giữa 2 entities (giữ nguyên 2 nodes)."""
        await self.rag.adelete_by_relation(src, tgt)

    # ── Custom KG Insert ──────────────────────────────────────────────────────

    def insert_custom_kg(self, kg_data: dict) -> None:
        """
        Insert KG structure tùy chỉnh mà không cần extract từ document.

        kg_data format:
        {
            "chunks": [{"content": "...", "source_id": "doc-1", "file_path": "..."}],
            "entities": [{"entity_name": "...", "entity_type": "...",
                          "description": "...", "source_id": "doc-1"}],
            "relationships": [{"src_id": "A", "tgt_id": "B",
                               "description": "...", "keywords": "...",
                               "weight": 1.0, "source_id": "doc-1"}]
        }
        """
        self.rag.insert_custom_kg(kg_data)

    # ── Merge Entities ────────────────────────────────────────────────────────

    def merge_entities(
        self,
        source_entities: list[str],
        target_entity: str,
        merge_strategy: dict | None = None,
        target_entity_data: dict | None = None,
    ) -> None:
        """
        Merge nhiều entities thành một (xử lý alias, duplicate names).

        Ví dụ: merge ["AI", "Artificial Intelligence", "Machine Intelligence"]
                into "Artificial Intelligence"

        merge_strategy options:
          "concatenate"  — nối tất cả descriptions
          "keep_first"   — giữ description của entity đầu tiên
          "join_unique"  — nối unique source_ids
        """
        kwargs: dict = {
            "source_entities": source_entities,
            "target_entity": target_entity,
            "merge_strategy": merge_strategy or {"description": "concatenate"},
        }
        if target_entity_data:
            kwargs["target_entity_data"] = target_entity_data
        self.rag.merge_entities(**kwargs)

    # ── Export ────────────────────────────────────────────────────────────────

    def export_graph(self, output_path: str, file_format: str = "csv") -> str:
        """
        Export toàn bộ entities + relations ra file.

        Formats: "csv", "excel", "md", "txt"
        """
        self.rag.export_data(output_path, file_format=file_format)
        return output_path

    # ── Graph Statistics ──────────────────────────────────────────────────────

    def get_graph_stats(self, working_dir: str) -> dict:
        """Thống kê cơ bản về Knowledge Graph hiện tại."""
        graph_path = os.path.join(working_dir, "graph_chunk_entity_relation.graphml")
        if not os.path.exists(graph_path):
            return {"node_count": 0, "edge_count": 0, "components": 0}

        G = nx.read_graphml(graph_path)
        components = nx.number_connected_components(G.to_undirected())
        return {
            "node_count": G.number_of_nodes(),
            "edge_count": G.number_of_edges(),
            "components": components,
            "avg_degree": (
                round(sum(d for _, d in G.degree()) / G.number_of_nodes(), 2)
                if G.number_of_nodes() > 0
                else 0
            ),
        }
