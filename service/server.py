"""
Category 4: LightRAG Server — FastAPI REST API
================================================
Cung cấp API để:
  - Insert tài liệu vào LightRAG (CAT 1)
  - Query với tất cả các mode (CAT 2)
  - Xem thông tin storage backends (CAT 3)
  - Thao tác Knowledge Graph (CAT 5)
  - Visualize Knowledge Graph (CAT 6)
"""

import os
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .lightrag_service import LightRAGService
from .kg_service import KnowledgeGraphService
from .graph_viz import read_graph, graph_to_visjs, GRAPH_HTML_TEMPLATE
from .storage_config import STORAGE_BACKENDS_INFO
from .query_service import QUERY_MODE_DESCRIPTIONS, query_all_modes
from .config import WORKING_DIR


# ── Lifespan: khởi tạo & cleanup khi server start/stop ───────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    service = LightRAGService.get_instance()
    await service.initialize()
    app.state.service = service
    app.state.kg = KnowledgeGraphService(service)
    yield
    await service.finalize()


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="🧠 LightRAG Learning Service",
    description=(
        "Service demo tất cả 6 category của LightRAG:\n\n"
        "- **CAT 1** Core/SDK  \n"
        "- **CAT 2** Query Modes  \n"
        "- **CAT 3** Storage Backends  \n"
        "- **CAT 4** Server API ← bạn đang ở đây  \n"
        "- **CAT 5** Knowledge Graph Features  \n"
        "- **CAT 6** Graph Visualization  \n"
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────

class InsertRequest(BaseModel):
    text: str | list[str] = Field(..., description="Văn bản hoặc danh sách văn bản cần insert")
    doc_ids: Optional[str | list[str]] = Field(None, description="Custom IDs cho từng document")
    file_paths: Optional[str | list[str]] = Field(None, description="Đường dẫn nguồn để citation")


class QueryRequest(BaseModel):
    question: str = Field(..., description="Câu hỏi cần trả lời")
    mode: str = Field("hybrid", description="naive | local | global | hybrid | mix")
    top_k: int = Field(60, description="Số lượng items retrieve")
    response_type: str = Field("Multiple Paragraphs", description="Định dạng response")
    stream: bool = Field(False, description="Streaming mode")
    user_prompt: Optional[str] = Field(None, description="Hướng dẫn thêm cho LLM")


class EntityRequest(BaseModel):
    name: str = Field(..., description="Tên entity")
    description: str = Field(..., description="Mô tả entity")
    entity_type: str = Field("concept", description="person | organization | technology | concept | ...")


class RelationRequest(BaseModel):
    src: str = Field(..., description="Entity nguồn")
    tgt: str = Field(..., description="Entity đích")
    description: str = Field(..., description="Mô tả relation")
    keywords: str = Field("", description="Keywords của relation")
    weight: float = Field(1.0, description="Trọng số relation")


class MergeRequest(BaseModel):
    source_entities: list[str] = Field(..., description="Các entities cần merge")
    target_entity: str = Field(..., description="Entity đích sau khi merge")
    merge_strategy: Optional[dict] = Field(None, description="Strategy merge")


# ═════════════════════════════════════════════════════════════════════════════
# Endpoints
# ═════════════════════════════════════════════════════════════════════════════

# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/health", tags=["System"])
async def health():
    """Kiểm tra trạng thái service."""
    svc: LightRAGService = app.state.service
    from .langfuse_config import is_langfuse_enabled
    return {
        "status": "ok",
        "service": "LightRAG Learning Service",
        "rag_ready": svc.is_ready,
        "working_dir": WORKING_DIR,
        "langfuse_enabled": is_langfuse_enabled(),
    }


# ── CAT 1: Core / SDK ─────────────────────────────────────────────────────────
@app.post("/api/documents/insert", tags=["CAT1 - Core SDK"])
async def insert_document(request: InsertRequest):
    """
    **Category 1 — Core SDK**: Insert tài liệu vào LightRAG.

    LightRAG pipeline nội bộ:
    1. Tokenize & Chunk văn bản.
    2. LLM extract entities & relations → Knowledge Graph.
    3. Tạo embeddings cho chunks, entities, relations.
    4. Lưu vào KV / Vector / Graph / DocStatus storage.
    """
    svc: LightRAGService = app.state.service
    try:
        await svc.insert(request.text, request.doc_ids, request.file_paths)
        count = len(request.text) if isinstance(request.text, list) else 1
        return {"message": f"✅ Inserted {count} document(s) successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/documents/{doc_id}", tags=["CAT1 - Core SDK"])
async def delete_document(doc_id: str):
    """**Category 1 — Core SDK**: Xóa document và rebuild KG liên quan."""
    svc: LightRAGService = app.state.service
    try:
        await svc.delete_document(doc_id)
        return {"message": f"✅ Document '{doc_id}' deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── CAT 2: Query Modes ────────────────────────────────────────────────────────
@app.post("/api/query", tags=["CAT2 - Query Modes"])
async def query(request: QueryRequest):
    """
    **Category 2 — Query Modes**: Truy vấn với mode tùy chọn.

    - `naive`  : vector search thuần
    - `local`  : context cục bộ quanh entities
    - `global` : kiến thức toàn cục từ KG
    - `hybrid` : kết hợp local + global
    - `mix`    : tích hợp KG + vector *(khuyên dùng)*
    """
    svc: LightRAGService = app.state.service
    valid = list(QUERY_MODE_DESCRIPTIONS.keys())
    if request.mode not in valid:
        raise HTTPException(400, detail=f"mode phải là một trong: {valid}")
    try:
        result = await svc.query(
            request.question,
            mode=request.mode,
            top_k=request.top_k,
            response_type=request.response_type,
            stream=request.stream,
        )
        return {
            "question": request.question,
            "mode": request.mode,
            "mode_description": QUERY_MODE_DESCRIPTIONS[request.mode]["desc"],
            "answer": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/query/compare", tags=["CAT2 - Query Modes"])
async def query_compare(question: str = Query(..., description="Câu hỏi để so sánh tất cả modes")):
    """
    **Category 2 — Query Modes**: Query với cả 5 modes cùng lúc để so sánh.
    ⚠️ Chậm hơn vì phải gọi LLM 5 lần.
    """
    svc: LightRAGService = app.state.service
    try:
        results = await query_all_modes(svc, question)
        return {
            "question": question,
            "mode_descriptions": {k: v["desc"] for k, v in QUERY_MODE_DESCRIPTIONS.items()},
            "results": results,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/query/modes", tags=["CAT2 - Query Modes"])
async def list_query_modes():
    """**Category 2**: Danh sách và mô tả tất cả query modes."""
    return {"modes": QUERY_MODE_DESCRIPTIONS}


# ── CAT 3: Storage Backends ───────────────────────────────────────────────────
@app.get("/api/storage/info", tags=["CAT3 - Storage Backends"])
async def storage_info():
    """
    **Category 3 — Storage Backends**: Thông tin về storage stack đang dùng
    và danh sách các backends có thể thay thế.
    """
    storage_files = []
    if os.path.exists(WORKING_DIR):
        storage_files = sorted(os.listdir(WORKING_DIR))

    return {
        "current_stack": {
            "kv":         "JsonKVStorage (JSON files)",
            "vector":     "NanoVectorDBStorage (built-in vector DB)",
            "graph":      "NetworkXStorage (NetworkX .graphml file)",
            "doc_status": "JsonDocStatusStorage (JSON file)",
        },
        "working_dir": os.path.abspath(WORKING_DIR),
        "storage_files": storage_files,
        "available_backends": STORAGE_BACKENDS_INFO,
    }


# ── CAT 5: Knowledge Graph Features ──────────────────────────────────────────
@app.post("/api/kg/entities", tags=["CAT5 - Knowledge Graph"])
async def create_entity(request: EntityRequest):
    """**Category 5 — KG**: Tạo entity mới trong Knowledge Graph."""
    kg: KnowledgeGraphService = app.state.kg
    try:
        entity = kg.create_entity(request.name, {
            "description": request.description,
            "entity_type": request.entity_type,
        })
        return {"message": f"✅ Entity '{request.name}' created", "entity": entity}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.put("/api/kg/entities/{entity_name}", tags=["CAT5 - Knowledge Graph"])
async def edit_entity(entity_name: str, request: EntityRequest):
    """**Category 5 — KG**: Cập nhật entity trong Knowledge Graph."""
    kg: KnowledgeGraphService = app.state.kg
    try:
        updated = kg.edit_entity(entity_name, {
            "description": request.description,
            "entity_type": request.entity_type,
        })
        return {"message": f"✅ Entity '{entity_name}' updated", "entity": updated}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/kg/entities/{entity_name}", tags=["CAT5 - Knowledge Graph"])
async def delete_entity(entity_name: str):
    """**Category 5 — KG**: Xóa entity và tất cả relations của nó."""
    kg: KnowledgeGraphService = app.state.kg
    try:
        await kg.delete_entity(entity_name)
        return {"message": f"✅ Entity '{entity_name}' and its relations deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/kg/relations", tags=["CAT5 - Knowledge Graph"])
async def create_relation(request: RelationRequest):
    """**Category 5 — KG**: Tạo relation giữa 2 entities."""
    kg: KnowledgeGraphService = app.state.kg
    try:
        relation = kg.create_relation(request.src, request.tgt, {
            "description": request.description,
            "keywords": request.keywords,
            "weight": request.weight,
        })
        return {
            "message": f"✅ Relation '{request.src}' → '{request.tgt}' created",
            "relation": relation,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/kg/relations", tags=["CAT5 - Knowledge Graph"])
async def delete_relation(
    src: str = Query(..., description="Entity nguồn"),
    tgt: str = Query(..., description="Entity đích"),
):
    """**Category 5 — KG**: Xóa relation giữa 2 entities."""
    kg: KnowledgeGraphService = app.state.kg
    try:
        await kg.delete_relation(src, tgt)
        return {"message": f"✅ Relation '{src}' → '{tgt}' deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/kg/merge", tags=["CAT5 - Knowledge Graph"])
async def merge_entities(request: MergeRequest):
    """**Category 5 — KG**: Merge nhiều entities thành một."""
    kg: KnowledgeGraphService = app.state.kg
    try:
        kg.merge_entities(
            request.source_entities,
            request.target_entity,
            request.merge_strategy,
        )
        return {
            "message": f"✅ Merged {request.source_entities} → '{request.target_entity}'"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/kg/stats", tags=["CAT5 - Knowledge Graph"])
async def kg_stats():
    """**Category 5 — KG**: Thống kê Knowledge Graph hiện tại."""
    kg: KnowledgeGraphService = app.state.kg
    return kg.get_graph_stats(WORKING_DIR)


@app.get("/api/kg/export", tags=["CAT5 - Knowledge Graph"])
async def export_kg(
    format: str = Query("csv", description="csv | excel | md | txt"),
):
    """**Category 5 — KG**: Export Knowledge Graph ra file."""
    kg: KnowledgeGraphService = app.state.kg
    valid = ["csv", "excel", "md", "txt"]
    if format not in valid:
        raise HTTPException(400, detail=f"format phải là: {valid}")
    try:
        ext = "xlsx" if format == "excel" else format
        output_path = os.path.join(WORKING_DIR, f"kg_export.{ext}")
        kg.export_graph(output_path, file_format=format)
        return {"message": f"✅ Exported to {output_path}", "path": output_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── CAT 6: Graph Visualization ────────────────────────────────────────────────
@app.get("/api/graph/data", tags=["CAT6 - Graph Visualization"])
async def graph_data():
    """
    **Category 6 — Visualization**: Trả về graph data dạng vis.js JSON.
    Dùng để render bằng vis.js Network ở frontend.
    """
    try:
        G = read_graph(WORKING_DIR)
        data = graph_to_visjs(G)
        return {
            "node_count": len(data["nodes"]),
            "edge_count": len(data["edges"]),
            "data": data,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/graph", response_class=HTMLResponse, tags=["CAT6 - Graph Visualization"])
async def graph_visualize():
    """
    **Category 6 — Visualization**: HTML page với vis.js để xem Knowledge Graph.

    Truy cập: http://localhost:8000/graph
    """
    return HTMLResponse(content=GRAPH_HTML_TEMPLATE)
