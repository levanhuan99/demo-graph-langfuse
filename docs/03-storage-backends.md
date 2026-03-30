# Category 3: Storages / Backends

> **File**: `service/storage_config.py`

---

## Tổng quan

LightRAG sử dụng **4 loại storage độc lập**, mỗi loại có nhiều implementation
có thể swap tùy môi trường (dev / staging / production):

```
┌─────────────────────────────────────────────────────────────────┐
│                    LightRAG Storage Stack                       │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  KV_STORAGE  │  │VECTOR_STORAGE│  │   GRAPH_STORAGE      │  │
│  │              │  │              │  │                      │  │
│  │ - LLM cache  │  │ - entity vec │  │ - entity nodes       │  │
│  │ - text chunks│  │ - relation v │  │ - relation edges     │  │
│  │ - doc meta   │  │ - chunk vec  │  │ - Knowledge Graph    │  │
│  └──────────────┘  └──────────────┘  └──────────────────────┘  │
│                                                                 │
│              ┌──────────────────────────┐                      │
│              │   DOC_STATUS_STORAGE     │                      │
│              │ - doc processing status  │                      │
│              │ - inserted / processing  │                      │
│              └──────────────────────────┘                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## 1. KV Storage — Key-Value store

Lưu trữ **LLM response cache**, **text chunks**, **document metadata**.

### Implementations

| Backend | Class | Môi trường | Yêu cầu |
|---------|-------|-----------|---------|
| **JSON File** (mặc định) | `JsonKVStorage` | Dev/Learning | Không cần gì |
| PostgreSQL | `PGKVStorage` | Production | PostgreSQL ≥ 16.6 |
| Redis | `RedisKVStorage` | Production | Redis + persistence config |
| MongoDB | `MongoKVStorage` | Production | MongoDB |
| OpenSearch | `OpenSearchKVStorage` | Enterprise | OpenSearch 3.x |

### Files tạo ra (JsonKVStorage)

```
data/storage/
├── kv_store_full_docs.json          # Full document texts
├── kv_store_text_chunks.json        # Chunked text pieces
├── kv_store_llm_response_cache.json # LLM response cache ← quan trọng
└── kv_store_community_reports.json  # Community summaries
```

---

## 2. Vector Storage — Embedding vectors

Lưu **768-dim vectors** cho entities, relations, và chunks.
Phục vụ **Approximate Nearest Neighbor (ANN)** search.

### Implementations

| Backend | Class | Môi trường | Đặc điểm |
|---------|-------|-----------|---------|
| **NanoVectorDB** (mặc định) | `NanoVectorDBStorage` | Dev/Small | Built-in, zero-dep |
| FAISS | `FaissVectorDBStorage` | Production | Meta AI, nhanh, on-premise |
| Milvus | `MilvusVectorDBStorage` | Enterprise | Distributed, scalable |
| Qdrant | `QdrantVectorDBStorage` | Production | Modern, payload filtering |
| PostgreSQL+pgvector | `PGVectorStorage` | Production | SQL + vector trong 1 DB |
| MongoDB Atlas | `MongoVectorDBStorage` | Cloud | Atlas Vector Search |

### Files tạo ra (NanoVectorDBStorage)

```
data/storage/
├── vdb_entities.json     # Entity embeddings
├── vdb_relationships.json # Relation embeddings
└── vdb_chunks.json        # Chunk embeddings
```

### Cosine threshold

```python
# Chỉ trả về kết quả có similarity > threshold
vector_db_storage_cls_kwargs={
    "cosine_better_than_threshold": 0.2  # mặc định
}
```

---

## 3. Graph Storage — Knowledge Graph

Lưu **entity nodes** và **relation edges** — backbone của Knowledge Graph.

### Implementations

| Backend | Class | Môi trường | Đặc điểm |
|---------|-------|-----------|---------|
| **NetworkX** (mặc định) | `NetworkXStorage` | Dev/Learning | In-memory, lưu `.graphml` |
| **Neo4J** | `Neo4JStorage` | Production ✅ | Hiệu suất cao nhất |
| PostgreSQL+AGE | `PGGraphStorage` | Production | Graph trong SQL |
| Memgraph | `MemgraphStorage` | Production | Neo4J-compatible |
| OpenSearch | `OpenSearchGraphStorage` | Enterprise | BFS via PPL |

### File tạo ra (NetworkXStorage)

```
data/storage/
└── graph_chunk_entity_relation.graphml  # Knowledge Graph (GraphML format)
```

### Chuyển sang Neo4J (production)

```python
# 1. Chạy Neo4J (Docker)
# docker run -p 7687:7687 -p 7474:7474 \
#   --env NEO4J_AUTH=neo4j/password neo4j

# 2. Set environment variables
import os
os.environ["NEO4J_URI"]      = "neo4j://localhost:7687"
os.environ["NEO4J_USERNAME"] = "neo4j"
os.environ["NEO4J_PASSWORD"] = "password"

# 3. Khởi tạo LightRAG với Neo4J
rag = LightRAG(
    working_dir=WORKING_DIR,
    llm_model_func=...,
    embedding_func=...,
    graph_storage="Neo4JStorage",  # ← chỉ thay dòng này
)
await rag.initialize_storages()
```

---

## 4. Doc Status Storage — Tracking trạng thái document

Theo dõi trạng thái xử lý của từng document: `pending → processing → done / failed`.

### Implementations

| Backend | Class | Môi trường |
|---------|-------|-----------|
| **JSON File** (mặc định) | `JsonDocStatusStorage` | Dev/Learning |
| PostgreSQL | `PGDocStatusStorage` | Production |
| MongoDB | `MongoDocStatusStorage` | Production |
| OpenSearch | `OpenSearchDocStatusStorage` | Enterprise |

---

## 5. Default stack (service này)

```python
LightRAG(
    kv_storage        = "JsonKVStorage",           # ← dev default
    vector_storage    = "NanoVectorDBStorage",     # ← dev default
    graph_storage     = "NetworkXStorage",         # ← dev default
    doc_status_storage= "JsonDocStatusStorage",    # ← dev default
)
```

Toàn bộ dữ liệu lưu trong `./data/storage/` dưới dạng files.
**Không cần cài database nào** → phù hợp cho học tập và prototype.

---

## 6. Production Stack khuyến nghị

### Option A: PostgreSQL (all-in-one)

```python
# Một DB duy nhất cho cả 4 loại storage
LightRAG(
    kv_storage        = "PGKVStorage",
    vector_storage    = "PGVectorStorage",    # cần pgvector extension
    graph_storage     = "PGGraphStorage",     # cần Apache AGE extension
    doc_status_storage= "PGDocStatusStorage",
)
```

```bash
# Setup: PostgreSQL 16.6+ với pgvector + AGE
# docker run --name postgres-rag -p 5432:5432 \
#   -e POSTGRES_PASSWORD=rag \
#   gzdaniel/postgres-for-rag
```

### Option B: Neo4J + Qdrant (hiệu suất cao nhất)

```python
LightRAG(
    kv_storage        = "JsonKVStorage",      # hoặc Redis
    vector_storage    = "QdrantVectorDBStorage",
    graph_storage     = "Neo4JStorage",       # graph performance tốt nhất
    doc_status_storage= "JsonDocStatusStorage",
)
```

---

## 7. Data Isolation (Workspace)

LightRAG hỗ trợ chạy nhiều instances với data độc lập nhau qua `workspace` param:

```python
rag_books = LightRAG(working_dir=WORKING_DIR, workspace="books")
rag_hr    = LightRAG(working_dir=WORKING_DIR, workspace="hr_policies")

# Hai instances này hoàn toàn tách biệt dữ liệu
# Với JsonKVStorage: dùng subdirectory
# Với Neo4J: dùng separate labels
# Với PostgreSQL: dùng workspace column trong tables
```

---

## 8. API: Xem thông tin storage

```bash
curl http://localhost:8000/api/storage/info
```

Response:
```json
{
  "current_stack": {
    "kv": "JsonKVStorage (JSON files)",
    "vector": "NanoVectorDBStorage (built-in vector DB)",
    "graph": "NetworkXStorage (NetworkX .graphml file)",
    "doc_status": "JsonDocStatusStorage (JSON file)"
  },
  "working_dir": "/path/to/data/storage",
  "storage_files": [
    "graph_chunk_entity_relation.graphml",
    "kv_store_full_docs.json",
    "kv_store_llm_response_cache.json",
    "kv_store_text_chunks.json",
    "vdb_chunks.json",
    "vdb_entities.json",
    "vdb_relationships.json"
  ],
  "available_backends": { ... }
}
```
