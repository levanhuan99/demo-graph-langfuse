# LightRAG Learning Service — Tổng Quan Kiến Trúc

> Service học tập tích hợp đầy đủ 6 category của LightRAG, chạy hoàn toàn local với Ollama.

---

## Cấu trúc thư mục

```
LightRag-learning/
├── main.py                        # Entry point — khởi động FastAPI server
├── demo_all_categories.py         # Demo script chạy standalone
├── requirements.txt
│
├── service/                       # Package chính
│   ├── config.py                  # CAT 1 — LLM + Embedding config (Ollama)
│   ├── lightrag_service.py        # CAT 1 — Core LightRAG wrapper
│   ├── query_service.py           # CAT 2 — Query modes definitions
│   ├── storage_config.py          # CAT 3 — Storage backend configs
│   ├── server.py                  # CAT 4 — FastAPI REST API server
│   ├── kg_service.py              # CAT 5 — Knowledge Graph operations
│   └── graph_viz.py               # CAT 6 — Graph visualization (vis.js)
│
├── data/
│   ├── sample_docs/               # Sample documents để test
│   │   ├── 01_ai_overview.txt
│   │   ├── 02_machine_learning.txt
│   │   └── 03_rag_and_knowledge_graphs.txt
│   └── storage/                   # LightRAG storage (auto-created)
│       ├── kv_store_*.json        # JsonKVStorage files
│       ├── vdb_*.json             # NanoVectorDB files
│       ├── graph_chunk_*.graphml  # NetworkX GraphML file
│       └── doc_status.json        # Document status tracking
│
└── docs/                          # Tài liệu chi tiết
    ├── 00-overview.md             ← bạn đang đọc
    ├── 01-core-sdk.md
    ├── 02-query-modes.md
    ├── 03-storage-backends.md
    ├── 04-server-api.md
    ├── 05-knowledge-graph.md
    └── 06-graph-visualization.md
```

---

## 6 Categories và mapping file

| # | Category | File(s) | Docs |
|---|----------|---------|------|
| 1 | **Core / SDK** | `service/config.py` `service/lightrag_service.py` | [01-core-sdk.md](01-core-sdk.md) |
| 2 | **Query Modes** | `service/query_service.py` | [02-query-modes.md](02-query-modes.md) |
| 3 | **Storage Backends** | `service/storage_config.py` | [03-storage-backends.md](03-storage-backends.md) |
| 4 | **LightRAG Server** | `service/server.py` | [04-server-api.md](04-server-api.md) |
| 5 | **Knowledge Graph** | `service/kg_service.py` | [05-knowledge-graph.md](05-knowledge-graph.md) |
| 6 | **Graph Visualization** | `service/graph_viz.py` | [06-graph-visualization.md](06-graph-visualization.md) |

---

## Flow tổng thể

```
┌──────────────────────────────────────────────────────────────────┐
│                        LightRAG Service                          │
│                                                                  │
│  ┌──────────┐    ┌─────────────────────────────────────────┐    │
│  │  Client  │───▶│            FastAPI Server (CAT 4)        │    │
│  │(curl/UI) │    │                                         │    │
│  └──────────┘    │  POST /api/documents/insert             │    │
│                  │  POST /api/query                        │    │
│                  │  GET  /api/kg/stats                     │    │
│                  │  GET  /graph  (HTML Visualization)      │    │
│                  └────────────────┬────────────────────────┘    │
│                                   │                              │
│                  ┌────────────────▼────────────────────────┐    │
│                  │         LightRAGService (CAT 1)          │    │
│                  │                                         │    │
│                  │  LightRAG(                              │    │
│                  │    llm_model_func = ollama_model_complete│    │
│                  │    embedding_func = nomic-embed-text    │    │
│                  │    kv/vector/graph/doc_status storage   │    │
│                  │  )                                      │    │
│                  └────────────────┬────────────────────────┘    │
│                                   │                              │
│           ┌───────────────────────┼─────────────────────┐       │
│           ▼                       ▼                     ▼       │
│  ┌─────────────────┐   ┌─────────────────┐   ┌──────────────┐  │
│  │  Ollama (LLM)   │   │  Ollama (Embed) │   │  Storages    │  │
│  │  llama3:latest  │   │ nomic-embed-text│   │  (CAT 3)     │  │
│  │  localhost:11434│   │  768-dim vectors│   │              │  │
│  └─────────────────┘   └─────────────────┘   │ ┌──────────┐│  │
│                                               │ │  KV JSON ││  │
│                                               │ ├──────────┤│  │
│                                               │ │ VectorDB ││  │
│                                               │ ├──────────┤│  │
│                                               │ │  GraphML ││  │
│                                               │ ├──────────┤│  │
│                                               │ │DocStatus ││  │
│                                               │ └──────────┘│  │
│                                               └──────────────┘  │
└──────────────────────────────────────────────────────────────────┘
```

---

## Flow chi tiết: Insert Document

```
Client
  │
  ▼
POST /api/documents/insert
  │  text: "..."
  ▼
LightRAGService.insert()
  │
  ├─ 1. Tokenize & Chunk
  │     └─ text → [chunk_1, chunk_2, ..., chunk_n]  (≤1200 tokens/chunk)
  │
  ├─ 2. LLM Extract (llama3 via Ollama)
  │     └─ Mỗi chunk → LLM → entities[] + relations[]
  │        Ví dụ: "LightRAG" (technology), "HKUDS" (org), "developed_by"
  │
  ├─ 3. Embedding (nomic-embed-text via Ollama)
  │     └─ entities, relations, chunks → 768-dim vectors
  │
  └─ 4. Store (CAT 3)
        ├─ KV JSON     : chunks content, LLM cache, metadata
        ├─ VectorDB    : entity vectors, relation vectors, chunk vectors
        ├─ GraphML     : entity nodes + relation edges (NetworkX)
        └─ DocStatus   : doc_id → processing status
```

---

## Flow chi tiết: Query

```
Client
  │
  ▼
POST /api/query  { question: "...", mode: "hybrid" }
  │
  ▼
LightRAGService.query(question, mode="hybrid")
  │
  ├─ [naive]  Vector search on chunks → top-k chunks → LLM → answer
  │
  ├─ [local]  Extract query keywords → find related entities in KG
  │           → retrieve local subgraph + related chunks → LLM → answer
  │
  ├─ [global] Retrieve high-level community summaries from KG
  │           → aggregate global context → LLM → answer
  │
  ├─ [hybrid] local retrieval + global retrieval → merged context → LLM → answer
  │
  └─ [mix]    KG traversal + vector search → unified context
              → (optional reranker) → LLM → answer
```

---

## Quick Start

```bash
# 1. Đảm bảo Ollama đang chạy
ollama serve &
ollama pull llama3:latest
ollama pull nomic-embed-text

# 2. Kích hoạt virtual environment
cd /Users/levanhuan/Developers/lab/LightRag-learning
source .venv/bin/activate

# 3. Chạy demo script (không cần server)
python demo_all_categories.py

# 4. Hoặc chạy server
python main.py
# → Server: http://localhost:8000
# → API Docs: http://localhost:8000/docs
# → Graph UI: http://localhost:8000/graph
```

---

## API Endpoints tóm tắt

| Method | Endpoint | Category | Mô tả |
|--------|----------|----------|-------|
| `GET` | `/health` | System | Health check |
| `POST` | `/api/documents/insert` | CAT 1 | Insert document |
| `DELETE` | `/api/documents/{id}` | CAT 1 | Xóa document |
| `POST` | `/api/query` | CAT 2 | Query với mode |
| `GET` | `/api/query/compare` | CAT 2 | So sánh tất cả modes |
| `GET` | `/api/query/modes` | CAT 2 | Danh sách modes |
| `GET` | `/api/storage/info` | CAT 3 | Thông tin storage |
| `POST` | `/api/kg/entities` | CAT 5 | Tạo entity |
| `PUT` | `/api/kg/entities/{name}` | CAT 5 | Sửa entity |
| `DELETE` | `/api/kg/entities/{name}` | CAT 5 | Xóa entity |
| `POST` | `/api/kg/relations` | CAT 5 | Tạo relation |
| `DELETE` | `/api/kg/relations` | CAT 5 | Xóa relation |
| `POST` | `/api/kg/merge` | CAT 5 | Merge entities |
| `GET` | `/api/kg/stats` | CAT 5 | KG statistics |
| `GET` | `/api/kg/export` | CAT 5 | Export KG |
| `GET` | `/api/graph/data` | CAT 6 | Graph JSON data |
| `GET` | `/graph` | CAT 6 | Graph visualization UI |
