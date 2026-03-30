# Category 2: Retrieval / Query Modes

> **File**: `service/query_service.py`

---

## Tổng quan

LightRAG cung cấp **5 chế độ truy vấn** (query modes), mỗi mode quyết định cách
kết hợp **Vector Search** và **Knowledge Graph** để tạo context trả lời câu hỏi.

---

## Sơ đồ so sánh

```
                    Không dùng KG      Dùng KG
                   ┌────────────┐  ┌─────────────┐
Vector Search      │   naive    │  │  mix (full) │
                   └────────────┘  └─────────────┘
                   ┌────────────┐  ┌─────────────┐
KG-focused         │  (không)   │  │local│global │
                   └────────────┘  └─────────────┘
                                   ┌─────────────┐
Combined                           │   hybrid    │
                                   └─────────────┘
```

---

## Chi tiết từng mode

### 1. `naive` — Vector Search thuần túy

```python
result = await rag.aquery(
    "What is machine learning?",
    param=QueryParam(mode="naive")
)
```

**Cơ chế:**
```
query text
    │
    ▼
Embedding (nomic-embed-text) → query vector
    │
    ▼
Vector similarity search trong chunk vectors
    │
    ▼
Top-k chunks → context
    │
    ▼
LLM(context + question) → answer
```

**Đặc điểm:**
- ✅ Nhanh nhất
- ✅ Không cần Knowledge Graph
- ❌ Không hiểu mối quan hệ giữa entities
- ❌ Kém với câu hỏi phức tạp, so sánh, tổng quan
- **Tương đương**: RAG truyền thống (naive RAG)

---

### 2. `local` — Context cục bộ quanh entities

```python
result = await rag.aquery(
    "Tell me about LightRAG's components",
    param=QueryParam(mode="local")
)
```

**Cơ chế:**
```
query text
    │
    ▼
LLM extract query keywords/entities
    │
    ▼
Vector search trên entity vectors → top-k related entities
    │
    ▼
Graph traversal: lấy direct neighbors + relations của entities tìm được
    │
    ▼
Kết hợp: entity descriptions + relations + related chunks
    │
    ▼
LLM(local context + question) → answer
```

**Đặc điểm:**
- ✅ Giỏi với câu hỏi về entity cụ thể và thuộc tính của nó
- ✅ Trả về thông tin chi tiết về một chủ đề hẹp
- ❌ Có thể bỏ sót context ở xa trong graph
- **Tốt cho**: "What does X do?", "Describe Y", "How does Z work?"

---

### 3. `global` — Kiến thức toàn cục từ KG

```python
result = await rag.aquery(
    "What are the main themes across all documents?",
    param=QueryParam(mode="global")
)
```

**Cơ chế:**
```
query text
    │
    ▼
LLM extract high-level keywords
    │
    ▼
Vector search trên relation vectors → top-k relevant relations
    │
    ▼
Aggregate relation descriptions + connected entity summaries
(duyệt broad graph, không deep)
    │
    ▼
LLM(global context + question) → answer
```

**Đặc điểm:**
- ✅ Xuất sắc với câu hỏi high-level, tổng quan
- ✅ Xử lý tốt câu hỏi so sánh giữa nhiều entities
- ❌ Có thể thiếu thông tin chi tiết cụ thể
- **Tốt cho**: "What are the main themes?", "Compare X and Y", "Summarize the domain"

---

### 4. `hybrid` — Kết hợp local + global

```python
result = await rag.aquery(
    "How does deep learning compare to classical ML?",
    param=QueryParam(mode="hybrid")
)
```

**Cơ chế:**
```
query text
    │
    ├──────────────────┬──────────────────┐
    ▼                  ▼                  │
Local retrieval    Global retrieval       │
(entity-centric)   (relation-centric)     │
    │                  │                  │
    └──────────────────┘                  │
              │                           │
              ▼                           │
     Merge + deduplicate contexts         │
              │                           │
              ▼                           │
    LLM(merged context + question) → answer
```

**Đặc điểm:**
- ✅ Cân bằng giữa chi tiết và tổng quan
- ✅ Phù hợp cho phần lớn use cases
- ⚠️ Chậm hơn vì chạy cả 2 retrieval paths
- **Đây là mode mặc định tốt** cho câu hỏi chung

---

### 5. `mix` — Tích hợp KG + Vector (Recommended)

```python
result = await rag.aquery(
    "Explain the relationship between RAG and Knowledge Graphs",
    param=QueryParam(mode="mix")
)
```

**Cơ chế:**
```
query text
    │
    ├─────────────────┬─────────────────┐
    ▼                 ▼                 ▼
KG traversal      Vector search     Keywords
(entities +       on chunks         extraction
 relations)
    │                 │
    └────────┬─────────┘
             │
             ▼
    Unified context pool
             │
             ▼
    (Optional) Reranker → reorder by relevance
             │
             ▼
    LLM(rich context + question) → answer
```

**Đặc điểm:**
- ✅ Hiệu suất cao nhất (tích hợp đầy đủ nhất)
- ✅ Khi có Reranker → tốt nhất cho phần lớn queries
- ⚠️ Chậm nhất vì nhiều retrieval operations
- **Recommended**: dùng làm default mode cho production

---

## QueryParam — Cấu hình chi tiết

```python
from lightrag import QueryParam

param = QueryParam(
    mode="hybrid",              # naive | local | global | hybrid | mix

    top_k=60,                   # Số items retrieve (entities cho local,
                                # relations cho global, chunks cho naive)

    response_type="Multiple Paragraphs",  # Định dạng trả lời:
                                          # "Multiple Paragraphs"
                                          # "Single Paragraph"
                                          # "Bullet Points"

    stream=False,               # True = streaming response

    max_entity_tokens=6000,     # Max tokens cho entity context
    max_relation_tokens=8000,   # Max tokens cho relation context
    max_total_tokens=30000,     # Total budget cho toàn bộ context

    conversation_history=[      # Lịch sử hội thoại (multi-turn)
        {"role": "user", "content": "prev question"},
        {"role": "assistant", "content": "prev answer"},
    ],

    user_prompt="Answer in Vietnamese",  # Hướng dẫn cho LLM sau khi retrieve
                                         # KHÔNG ảnh hưởng đến retrieval phase
)
```

---

## Khi nào dùng mode nào?

| Use Case | Recommended Mode |
|----------|-----------------|
| Tìm kiếm factual đơn giản | `naive` |
| Câu hỏi về entity cụ thể | `local` |
| Câu hỏi tổng quan, themes | `global` |
| Câu hỏi thông thường | `hybrid` |
| Production, best quality | `mix` |
| Chatbot multi-turn | `mix` với conversation_history |

---

## So sánh kết quả thực tế

Với câu hỏi: **"What is the relationship between deep learning and NLP?"**

| Mode | Context Source | Typical Output |
|------|---------------|----------------|
| naive | chunks về DL và NLP | Trả lời từng phần riêng lẻ |
| local | DL entity + NLP entity + direct relations | Chi tiết về mỗi entity, connections trực tiếp |
| global | High-level DL-NLP relation summaries | Tổng quan, overview, so sánh rộng |
| hybrid | local + global | Cân bằng, đầy đủ nhất |
| mix | KG + chunks + reranked | Tốt nhất, context phong phú nhất |

---

## API Usage

```bash
# Query với mode cụ thể
curl -X POST http://localhost:8000/api/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is machine learning?",
    "mode": "hybrid",
    "top_k": 60,
    "response_type": "Bullet Points"
  }'

# So sánh tất cả modes cùng lúc
curl "http://localhost:8000/api/query/compare?question=What+is+RAG%3F"

# Xem danh sách modes
curl http://localhost:8000/api/query/modes
```
