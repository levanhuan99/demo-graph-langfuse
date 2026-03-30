# Category 5: Graph / Knowledge Graph Features

> **File**: `service/kg_service.py`

---

## Tổng quan

Knowledge Graph (KG) là trái tim của LightRAG, phân biệt nó với RAG truyền thống.
LightRAG tự động **extract entities và relations** từ documents và xây dựng KG —
nhưng cũng cho phép thao tác thủ công trực tiếp lên graph.

---

## Cách LightRAG xây dựng Knowledge Graph tự động

Khi insert document, LLM (llama3) nhận prompt đặc biệt:

```
Given the following text, extract all entities and relationships:

Text: "Google was founded by Larry Page and Sergey Brin at Stanford University
       in 1998. Google later developed the search engine that became the world's
       most used search platform."

Extract:
- Entities (name, type, description)
- Relationships (source, target, description, keywords, weight)
```

LLM trả về structured JSON:
```json
{
  "entities": [
    {"name": "Google", "type": "organization", "desc": "Multinational tech company..."},
    {"name": "Larry Page", "type": "person", "desc": "Co-founder of Google..."},
    {"name": "Sergey Brin", "type": "person", "desc": "Co-founder of Google..."},
    {"name": "Stanford University", "type": "location", "desc": "University in California..."}
  ],
  "relationships": [
    {"src": "Larry Page", "tgt": "Google", "desc": "Larry Page co-founded Google", "keywords": "founded created"},
    {"src": "Sergey Brin", "tgt": "Google", "desc": "Sergey Brin co-founded Google", "keywords": "founded created"},
    {"src": "Google", "tgt": "Stanford University", "desc": "Google was founded at Stanford", "keywords": "founded location"}
  ]
}
```

Kết quả được lưu vào NetworkX graph và NanoVectorDB.

---

## Cấu trúc Knowledge Graph

```
Entity Node:
  ├── id          : tên entity (unique key)
  ├── description : mô tả đầy đủ
  ├── entity_type : person | organization | location | technology | concept | ...
  └── source_id   : document nào đã tạo ra entity này

Relation Edge:
  ├── source      : entity nguồn
  ├── target      : entity đích
  ├── description : mô tả relationship
  ├── keywords    : key terms của relationship
  ├── weight      : trọng số (float)
  └── source_id   : document nguồn
```

---

## API: CRUD Entities

### Tạo entity

```python
from service.kg_service import KnowledgeGraphService

kg = KnowledgeGraphService(service)

entity = kg.create_entity("PyTorch", {
    "description": "Open-source deep learning framework developed by Meta AI Research.",
    "entity_type": "technology",
})
```

```bash
curl -X POST http://localhost:8000/api/kg/entities \
  -H "Content-Type: application/json" \
  -d '{"name": "PyTorch", "description": "...", "entity_type": "technology"}'
```

### Sửa entity

```python
# Cập nhật description
kg.edit_entity("PyTorch", {
    "description": "Updated description here.",
    "entity_type": "framework",
})

# Đổi tên entity (rename + migrate tất cả relations)
kg.edit_entity("PyTorch", {
    "entity_name": "PyTorch Framework",  # key đặc biệt để rename
    "description": "...",
})
```

### Xóa entity

```python
# Xóa entity + tất cả relations của nó
await kg.delete_entity("PyTorch")
```

> **Xóa entity** tự động:
> - Xóa node khỏi graph
> - Xóa tất cả edges liên quan
> - Xóa entity vector khỏi vector store
> - Maintain graph integrity

---

## API: CRUD Relations

### Tạo relation

```python
relation = kg.create_relation("Meta AI", "PyTorch", {
    "description": "Meta AI Research developed and open-sourced PyTorch.",
    "keywords": "developed created open-source",
    "weight": 2.5,
})
```

### Sửa relation

```python
kg.edit_relation("Meta AI", "PyTorch", {
    "description": "Meta AI is the primary maintainer of PyTorch.",
    "keywords": "maintains supports develops",
    "weight": 3.0,
})
```

### Xóa relation

```python
# Chỉ xóa edge, giữ nguyên 2 nodes
await kg.delete_relation("Meta AI", "PyTorch")
```

---

## Insert Custom KG Structure

Thay vì extract từ documents, có thể inject KG trực tiếp:

```python
custom_kg = {
    "chunks": [
        {
            "content": "Alice and Bob collaborate on quantum computing research at MIT.",
            "source_id": "doc-qc-001",
            "file_path": "quantum_research.txt"
        }
    ],
    "entities": [
        {
            "entity_name": "Alice",
            "entity_type": "person",
            "description": "Quantum physics researcher at MIT.",
            "source_id": "doc-qc-001",
            "file_path": "quantum_research.txt"
        },
        {
            "entity_name": "Bob",
            "entity_type": "person",
            "description": "Applied mathematician specializing in quantum algorithms.",
            "source_id": "doc-qc-001",
            "file_path": "quantum_research.txt"
        },
        {
            "entity_name": "MIT",
            "entity_type": "organization",
            "description": "Massachusetts Institute of Technology.",
            "source_id": "doc-qc-001",
            "file_path": "quantum_research.txt"
        }
    ],
    "relationships": [
        {
            "src_id": "Alice",
            "tgt_id": "Bob",
            "description": "Alice and Bob are research collaborators.",
            "keywords": "collaboration research partners",
            "weight": 1.0,
            "source_id": "doc-qc-001",
            "file_path": "quantum_research.txt"
        },
        {
            "src_id": "Alice",
            "tgt_id": "MIT",
            "description": "Alice is affiliated with MIT.",
            "keywords": "affiliated works institution",
            "weight": 1.5,
            "source_id": "doc-qc-001",
            "file_path": "quantum_research.txt"
        }
    ]
}

kg.insert_custom_kg(custom_kg)
```

---

## Merge Entities

Xử lý aliases và duplicate entity names:

```python
# Case 1: Merge aliases
kg.merge_entities(
    source_entities=["AI", "Artificial Intelligence", "Machine Intelligence"],
    target_entity="Artificial Intelligence",
    merge_strategy={"description": "concatenate"},
)

# Case 2: Merge với custom target data
kg.merge_entities(
    source_entities=["NY", "New York", "NYC", "Big Apple"],
    target_entity="New York City",
    merge_strategy={
        "description": "concatenate",
        "source_id": "join_unique",
    },
    target_entity_data={
        "entity_type": "location",
        "description": "New York City is the most populous city in the United States.",
    },
)
```

**Merge strategies:**

| Strategy | Hành động |
|----------|----------|
| `concatenate` | Nối tất cả descriptions lại |
| `keep_first` | Giữ description của entity đầu tiên |
| `join_unique` | Nối unique source_ids |

**Sau khi merge:**
- Tất cả relations của source entities → chuyển sang target entity
- Duplicate relations được merge
- Self-loops bị xóa
- Source entities bị xóa

---

## Export Knowledge Graph

```python
# Export ra CSV
kg.export_graph("./data/storage/kg_export.csv", file_format="csv")

# Export ra Excel
kg.export_graph("./data/storage/kg_export.xlsx", file_format="excel")

# Export ra Markdown
kg.export_graph("./data/storage/kg_export.md", file_format="md")
```

```bash
# Qua API
curl "http://localhost:8000/api/kg/export?format=csv"
curl "http://localhost:8000/api/kg/export?format=md"
```

**Nội dung export bao gồm:**
- Entity names, types, descriptions, source IDs
- Relation descriptions, keywords, weights
- Vector embedding metadata

---

## Thống kê Knowledge Graph

```python
stats = kg.get_graph_stats(WORKING_DIR)
# → {
#     "node_count": 145,
#     "edge_count": 312,
#     "components": 3,
#     "avg_degree": 4.3
# }
```

```bash
curl http://localhost:8000/api/kg/stats
```

---

## Entity types được LightRAG nhận diện

LightRAG dùng LLM để phân loại entities. Các types phổ biến:

| Type | Ví dụ |
|------|-------|
| `person` | Elon Musk, Yann LeCun, Alan Turing |
| `organization` | OpenAI, Google, Meta AI, HKUDS |
| `location` | Stanford University, San Francisco |
| `technology` | PyTorch, Transformer, BERT |
| `concept` | Machine Learning, Backpropagation |
| `event` | Turing Award 2018, Dartmouth Conference |
| `product` | ChatGPT, GitHub Copilot, AlphaGo |

---

## Workflow thực tế

```
1. Insert documents
       ↓
2. LightRAG tự động build KG
       ↓
3. Review KG stats: GET /api/kg/stats
       ↓
4. Visualize: GET /graph
       ↓
5. (Optional) Thêm manual entities/relations
       ↓
6. (Optional) Merge duplicate entities
       ↓
7. Export: GET /api/kg/export
       ↓
8. Query: POST /api/query với mode="mix"
```
