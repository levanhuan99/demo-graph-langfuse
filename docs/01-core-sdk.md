# Category 1: Core / SDK

> **Files**: `service/config.py` · `service/lightrag_service.py`

---

## Tổng quan

Core/SDK là nền tảng của toàn bộ LightRAG. Đây là nơi:
- Cấu hình **LLM** và **Embedding model**
- Khởi tạo **LightRAG instance** với storage backends
- Thực hiện **insert** (indexing) và **query** (retrieval+generation)

---

## 1. Cấu hình LLM + Embedding (`config.py`)

### LLM: `llama3:latest` via Ollama

```python
from lightrag.llm.ollama import ollama_model_complete

LLM_MODEL       = "llama3:latest"
OLLAMA_HOST     = "http://localhost:11434"

# Tăng context window lên 32k (default Ollama = 8k)
# LightRAG yêu cầu ≥ 32k để extract entities hiệu quả
LLM_MODEL_KWARGS = {
    "host": OLLAMA_HOST,
    "options": {"num_ctx": 32768},
}
```

> **Tại sao cần num_ctx=32768?**
> LightRAG gửi toàn bộ chunk (≤ 1200 tokens) kèm system prompt extract entities
> vào LLM. Nếu context quá nhỏ, LLM sẽ bị truncate và bỏ sót entities.

### Embedding: `nomic-embed-text` via Ollama

```python
from lightrag.llm.ollama import ollama_embed
from lightrag.utils import wrap_embedding_func_with_attrs

@wrap_embedding_func_with_attrs(
    embedding_dim=768,       # nomic-embed-text → 768 dims
    max_token_size=8192,
    model_name="nomic-embed-text",
)
async def embedding_func(texts: list[str]) -> np.ndarray:
    return await ollama_embed.func(
        texts,
        embed_model="nomic-embed-text",
        host=OLLAMA_HOST,
    )
```

> **Lưu ý quan trọng**: Decorator `@wrap_embedding_func_with_attrs` gắn metadata
> (dim, max_token_size, model_name) vào function. LightRAG đọc metadata này để khởi
> tạo vector store với đúng số chiều. **Không được thay đổi embedding model sau khi
> đã insert documents** — vector dimensions sẽ không khớp.

---

## 2. Khởi tạo LightRAG (`lightrag_service.py`)

### Vòng đời bắt buộc

```python
# 1. Tạo instance
rag = LightRAG(
    working_dir=WORKING_DIR,
    llm_model_func=ollama_model_complete,
    llm_model_name="llama3:latest",
    llm_model_kwargs={"host": "...", "options": {"num_ctx": 32768}},
    embedding_func=embedding_func,
    # storage config...
)

# 2. ⚠️ BẮT BUỘC: initialize_storages() trước khi dùng
await rag.initialize_storages()

# 3. Sử dụng
await rag.ainsert("...")
result = await rag.aquery("...", param=QueryParam(mode="hybrid"))

# 4. Cleanup khi shutdown
await rag.finalize_storages()
```

> **Nếu quên gọi `initialize_storages()`** → lỗi `AttributeError: __aenter__`
> hoặc `KeyError: 'history_messages'`

### Các tham số khởi tạo quan trọng

| Tham số | Mặc định | Ý nghĩa |
|---------|----------|---------|
| `working_dir` | `lightrag_cache+timestamp` | Thư mục lưu tất cả storage files |
| `chunk_token_size` | `1200` | Kích thước tối đa mỗi chunk (tokens) |
| `chunk_overlap_token_size` | `100` | Overlap giữa 2 chunks liên tiếp |
| `enable_llm_cache` | `True` | Cache responses LLM → tránh gọi lại khi cùng prompt |
| `enable_llm_cache_for_entity_extract` | `True` | Cache riêng cho entity extraction |
| `entity_extract_max_gleaning` | `1` | Số lần LLM re-extract để tìm thêm entities |
| `addon_params` | `{"language": "English"}` | Ngôn ngữ cho entity extraction |

---

## 3. Insert Pipeline (Indexing)

```
text input
    │
    ▼
┌─────────────────────────────────┐
│     1. Tokenize & Chunk         │
│  text → [chunk_1, ..., chunk_n] │
│  mỗi chunk ≤ 1200 tokens        │
│  overlap = 100 tokens           │
└───────────────┬─────────────────┘
                │
    ┌───────────▼───────────┐
    │  2. LLM Extraction    │  ← llama3:latest via Ollama
    │  Mỗi chunk → LLM →   │
    │  - entities: []       │
    │  - relations: []      │
    └───────────┬───────────┘
                │
    ┌───────────▼───────────┐
    │  3. Embedding         │  ← nomic-embed-text via Ollama
    │  - entity vectors     │
    │  - relation vectors   │
    │  - chunk vectors      │
    └───────────┬───────────┘
                │
    ┌───────────▼───────────┐
    │  4. Store             │
    │  - KV JSON            │
    │  - NanoVectorDB       │
    │  - NetworkX Graph     │
    │  - DocStatus JSON     │
    └───────────────────────┘
```

### Insert các kiểu khác nhau

```python
# Insert text đơn
await service.insert("Your text here")

# Insert nhiều documents
await service.insert(["doc1 text", "doc2 text", "doc3 text"])

# Insert với custom IDs (để có thể delete sau)
await service.insert("text", doc_ids="my-doc-id")

# Insert với citation (file paths)
await service.insert("text", file_paths="docs/report.pdf")
```

---

## 4. Singleton Pattern

`LightRAGService` dùng Singleton để:
- Chỉ có một LightRAG instance trong toàn bộ ứng dụng
- Tránh khởi tạo storage nhiều lần
- FastAPI lifespan manager gọi `initialize()` và `finalize()` một lần

```python
# Lấy hoặc tạo instance (thread-safe trong một process)
service = LightRAGService.get_instance()
await service.initialize()  # chỉ chạy 1 lần dù gọi nhiều lần
```

---

## 5. Cache cơ chế

LightRAG có 2 lớp cache:

| Cache | File | Mục đích |
|-------|------|---------|
| LLM Response Cache | `kv_store_llm_response_cache.json` | Cache kết quả LLM cho cùng prompt |
| Embedding Cache | trong NanoVectorDB | Cache vectors đã tính |

> **Lợi ích**: Khi chạy lại với cùng documents, LightRAG đọc cache thay vì gọi LLM
> → tiết kiệm thời gian và tài nguyên đáng kể.
