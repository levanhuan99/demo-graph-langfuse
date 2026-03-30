# Category 4: LightRAG Server — FastAPI REST API

> **File**: `service/server.py`

---

## Tổng quan

LightRAG Server là lớp giao tiếp giữa client và LightRAG core.
Service này implement FastAPI server với đầy đủ endpoints cho tất cả 6 categories.

---

## Kiến trúc Server

```
HTTP Client
    │
    ▼
┌────────────────────────────────────────────────┐
│             FastAPI Application                │
│                                                │
│  ┌──────────────────────────────────────────┐  │
│  │  Lifespan Manager                        │  │
│  │  startup:  await service.initialize()    │  │
│  │  shutdown: await service.finalize()      │  │
│  └──────────────────────────────────────────┘  │
│                                                │
│  ┌───────────────┐  ┌───────────────────────┐  │
│  │ CORS Middleware│  │  Pydantic Validators  │  │
│  └───────────────┘  └───────────────────────┘  │
│                                                │
│  Routers by Category:                          │
│  ┌─────────────────────────────────────────┐   │
│  │ /health          → System               │   │
│  │ /api/documents/* → CAT 1 (Core SDK)     │   │
│  │ /api/query/*     → CAT 2 (Query Modes)  │   │
│  │ /api/storage/*   → CAT 3 (Storage)      │   │
│  │ /api/kg/*        → CAT 5 (Knowledge Graph)  │
│  │ /api/graph/*     → CAT 6 (Visualization) │  │
│  │ /graph           → CAT 6 (HTML UI)       │  │
│  └─────────────────────────────────────────┘   │
└────────────────────────────────────────────────┘
    │
    ▼
LightRAGService (Singleton)
    │
    ├── LightRAG Core
    ├── KnowledgeGraphService
    └── Ollama (LLM + Embedding)
```

---

## Khởi động Server

```bash
# Method 1: Qua main.py
python main.py

# Method 2: Trực tiếp uvicorn (với hot-reload cho dev)
uvicorn service.server:app --reload --port 8000 --host 0.0.0.0

# Method 3: Chạy background
uvicorn service.server:app --port 8000 &
```

Server khởi động tại: `http://localhost:8000`

---

## Endpoints chi tiết

### System

#### `GET /health`

Kiểm tra trạng thái service.

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "ok",
  "service": "LightRAG Learning Service",
  "rag_ready": true,
  "working_dir": "./data/storage"
}
```

---

### CAT 1 — Core SDK

#### `POST /api/documents/insert`

Insert một hoặc nhiều tài liệu.

```bash
# Insert một document
curl -X POST http://localhost:8000/api/documents/insert \
  -H "Content-Type: application/json" \
  -d '{
    "text": "LightRAG is a fast RAG system using knowledge graphs.",
    "doc_ids": "doc-001"
  }'

# Insert nhiều documents
curl -X POST http://localhost:8000/api/documents/insert \
  -H "Content-Type: application/json" \
  -d '{
    "text": ["First document content.", "Second document content."],
    "doc_ids": ["doc-001", "doc-002"],
    "file_paths": ["file1.txt", "file2.txt"]
  }'
```

**Request schema:**
```json
{
  "text":       "string | string[]",  // required
  "doc_ids":    "string | string[]",  // optional, custom IDs
  "file_paths": "string | string[]"   // optional, cho citation
}
```

#### `DELETE /api/documents/{doc_id}`

Xóa document và rebuild KG.

```bash
curl -X DELETE http://localhost:8000/api/documents/doc-001
```

---

### CAT 2 — Query Modes

#### `POST /api/query`

Truy vấn với mode cụ thể.

```bash
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the relationship between LightRAG and knowledge graphs?",
    "mode": "mix",
    "top_k": 60,
    "response_type": "Multiple Paragraphs"
  }'
```

**Response:**
```json
{
  "question": "What is...",
  "mode": "mix",
  "mode_description": "Tích hợp KG + vector retrieval...",
  "answer": "LightRAG integrates knowledge graphs..."
}
```

#### `GET /api/query/compare?question=...`

Query với tất cả 5 modes và so sánh kết quả.

```bash
curl "http://localhost:8000/api/query/compare?question=What+is+deep+learning%3F"
```

```json
{
  "question": "What is deep learning?",
  "mode_descriptions": {
    "naive": "Tìm kiếm vector thuần túy...",
    "local": "Tìm kiếm context cục bộ...",
    ...
  },
  "results": {
    "naive": "Deep learning is...",
    "local": "According to entities...",
    "global": "From a high-level perspective...",
    "hybrid": "Combining local and global...",
    "mix": "Deep learning, as a subfield..."
  }
}
```

#### `GET /api/query/modes`

Xem danh sách và mô tả tất cả modes.

---

### CAT 3 — Storage Backends

#### `GET /api/storage/info`

Thông tin chi tiết về storage stack đang dùng.

---

### CAT 5 — Knowledge Graph

#### `POST /api/kg/entities`

Tạo entity thủ công.

```bash
curl -X POST http://localhost:8000/api/kg/entities \
  -H "Content-Type: application/json" \
  -d '{
    "name": "PyTorch",
    "description": "Open-source ML framework by Meta AI",
    "entity_type": "technology"
  }'
```

#### `POST /api/kg/relations`

Tạo relation giữa 2 entities.

```bash
curl -X POST http://localhost:8000/api/kg/relations \
  -H "Content-Type: application/json" \
  -d '{
    "src": "Meta AI",
    "tgt": "PyTorch",
    "description": "Meta AI developed and maintains PyTorch",
    "keywords": "developed created maintains",
    "weight": 2.0
  }'
```

#### `POST /api/kg/merge`

Merge nhiều entities thành một (xử lý aliases).

```bash
curl -X POST http://localhost:8000/api/kg/merge \
  -H "Content-Type: application/json" \
  -d '{
    "source_entities": ["AI", "Artificial Intelligence", "Machine Intelligence"],
    "target_entity": "Artificial Intelligence",
    "merge_strategy": {"description": "concatenate"}
  }'
```

#### `GET /api/kg/stats`

Thống kê KG.

```json
{
  "node_count": 145,
  "edge_count": 312,
  "components": 3,
  "avg_degree": 4.3
}
```

#### `GET /api/kg/export?format=csv`

Export KG ra file. Formats: `csv`, `excel`, `md`, `txt`.

---

### CAT 6 — Graph Visualization

#### `GET /api/graph/data`

JSON data tương thích vis.js Network.

```json
{
  "node_count": 145,
  "edge_count": 312,
  "data": {
    "nodes": [
      {
        "id": "LightRAG",
        "label": "LightRAG",
        "title": "<b>LightRAG</b><br>...",
        "color": {"background": "#96CEB4"},
        "size": 18
      }
    ],
    "edges": [
      {
        "from": "HKUDS",
        "to": "LightRAG",
        "label": "developed",
        "title": "HKUDS developed LightRAG..."
      }
    ]
  }
}
```

#### `GET /graph`

HTML visualization page với vis.js.

---

## Interactive API Docs

FastAPI tự động tạo Swagger UI và ReDoc:

| URL | Mô tả |
|-----|-------|
| `http://localhost:8000/docs` | Swagger UI — thử API trực tiếp |
| `http://localhost:8000/redoc` | ReDoc — tài liệu đẹp hơn |
| `http://localhost:8000/openapi.json` | OpenAPI spec JSON |

---

## Lifespan Management

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── Startup ──────────────────────────────────────
    service = LightRAGService.get_instance()
    await service.initialize()    # Khởi tạo LightRAG + storage
    app.state.service = service   # Gắn vào app.state
    app.state.kg = KnowledgeGraphService(service)
    
    yield  # Server running...
    
    # ── Shutdown ─────────────────────────────────────
    await service.finalize()      # Đóng storage connections
```

- **`app.state`** được dùng để chia sẻ service instances giữa các request handlers
- Không dùng global variables để tránh race conditions trong async context

---

## Error Handling

Tất cả endpoints bắt exceptions và trả về HTTP errors chuẩn:

```python
try:
    result = await service.query(...)
    return {"answer": result}
except Exception as e:
    raise HTTPException(status_code=500, detail=str(e))
```

| HTTP Code | Tình huống |
|-----------|-----------|
| `200` | Thành công |
| `400` | Bad request (invalid mode, format, ...) |
| `500` | Internal error (LLM/storage error) |
