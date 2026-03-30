# 07 · Langfuse Observability

> **Mục đích:** Theo dõi, debug, và tối ưu hoá toàn bộ LLM calls trong LightRAG thông qua Langfuse — một nền tảng observability mã nguồn mở.

---

## 1. Langfuse là gì?

**Langfuse** là nền tảng observability (quan sát / giám sát) dành riêng cho các ứng dụng LLM. Nó cung cấp:

| Tính năng | Mô tả |
|-----------|-------|
| **Tracing** | Ghi lại toàn bộ LLM call chains: prompt → response → latency → tokens |
| **Analytics** | Dashboard thống kê token usage, cost, latency theo thời gian |
| **Debugging** | Xem chi tiết từng prompt và response |
| **Evaluation** | So sánh output giữa các model / prompt versions |
| **Prompt Management** | Quản lý và versioning prompt templates |
| **Scores** | Đánh giá chất lượng response (human feedback / auto-eval) |

Langfuse sử dụng **OpenTelemetry** làm nền tảng (từ SDK v3/v4+), nên tích hợp tốt với hệ sinh thái observability hiện đại.

---

## 2. Kiến trúc tích hợp trong project này

```
┌─────────────────────────────────────────────────────────────┐
│                  LightRAG Learning Service                  │
│                                                             │
│  ┌──────────────┐    llm_model_func     ┌────────────────┐  │
│  │ LightRAGSvc  │ ──────────────────► │  traced_llm    │  │
│  │  insert()    │                      │  (Langfuse     │  │
│  │  query()     │                      │   OpenAI wrap) │  │
│  └──────────────┘                      └───────┬────────┘  │
│                                                │            │
│                                    Ollama OpenAI-compat API │
│                                    http://localhost:11434/v1│
│                                                │            │
└────────────────────────────────────────────────┼────────────┘
                                                 │
                                    ┌────────────▼────────────┐
                                    │   Ollama (llama3:latest) │
                                    └─────────────────────────┘
                                                 │
                              (auto OTLP export) │
                                    ┌────────────▼────────────┐
                                    │  Langfuse Server        │
                                    │  (cloud / self-hosted)  │
                                    └─────────────────────────┘
```

**Cơ chế hoạt động:**
- `langfuse.openai.AsyncOpenAI` là drop-in replacement cho `openai.AsyncOpenAI`
- Nó bọc mọi `chat.completions.create()` call và tự động gửi trace lên Langfuse
- Ollama expose endpoint OpenAI-compatible tại `http://localhost:11434/v1`
- LightRAG nhận `traced_llm_func` thay vì `ollama_model_complete` khi `LANGFUSE_ENABLE_TRACE=true`

> ⚠️ **Giới hạn:** Langfuse chỉ trace **LLM calls** (generation). Embedding calls (`nomic-embed-text`) không được trace tự động — cần dùng `@observe` thủ công nếu cần.

---

## 3. Setup: 3 bước

### Bước 1 — Đăng ký / chạy Langfuse

**Option A: Cloud (nhanh nhất)**
1. Vào [cloud.langfuse.com](https://cloud.langfuse.com) → Sign up miễn phí
2. Tạo project mới (VD: `lightrag-learning`)
3. Vào **Settings → API Keys** → Copy `Secret Key` và `Public Key`

**Option B: Self-host bằng Docker (offline, private)**
```bash
# Clone langfuse
git clone https://github.com/langfuse/langfuse.git
cd langfuse

# Khởi động với docker compose
docker compose up -d

# Mở: http://localhost:3000
# Tạo account → tạo project → lấy API keys
```

---

### Bước 2 — Cập nhật `.env`

```bash
# Mở .env trong project
vi .env
```

Điền thông tin:
```env
LANGFUSE_ENABLE_TRACE=true            # ← Bật tracing

LANGFUSE_SECRET_KEY=sk-lf-xxx...      # ← Từ Langfuse dashboard
LANGFUSE_PUBLIC_KEY=pk-lf-xxx...      # ← Từ Langfuse dashboard
LANGFUSE_HOST=https://cloud.langfuse.com   # ← hoặc http://localhost:3000
```

---

### Bước 3 — Khởi động service và test

```bash
# Khởi động server (Langfuse tự detect qua .env)
python main.py

# Kiểm tra trạng thái Langfuse
curl http://localhost:8010/health
# → "langfuse_enabled": true

# Thực hiện một query để tạo trace
curl -X POST http://localhost:8010/api/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is machine learning?", "mode": "hybrid"}'
```

Mở [cloud.langfuse.com](https://cloud.langfuse.com) (hoặc `http://localhost:3000`) → vào **Traces** → thấy trace ngay lập tức.

---

## 4. Những gì xuất hiện trên Langfuse Dashboard

### Trace view của một `query()` call

```
Trace: "LightRAG Query"
├── LLM: chat.completions [llama3:latest]        ← Keyword extraction
│   ├── Input tokens: 512
│   ├── Output tokens: 48  
│   ├── Latency: 2.3s
│   └── Prompt: "Extract keywords from: What is machine learning?"
│
├── LLM: chat.completions [llama3:latest]        ← Context retrieval & generation
│   ├── Input tokens: 3,841
│   ├── Output tokens: 312
│   ├── Latency: 8.7s
│   └── Prompt: "<Retrieved context...> Answer the question: ..."
│
└── Total: 4,353 tokens | 11.0s
```

### Trace view của một `insert()` call

```
Trace: "LightRAG Insert"
├── LLM: chat.completions [llama3:latest]        ← Entity extraction (chunk 1)
│   └── Input: "Extract entities from: Artificial Intelligence is..."
├── LLM: chat.completions [llama3:latest]        ← Entity extraction (chunk 2)
│   └── Input: "Extract entities from: Machine Learning is..."
├── LLM: chat.completions [llama3:latest]        ← Relation summary
│   └── Input: "Summarize relationships between: [AI, ML, DL, NLP]..."
└── Total: ~12,000 tokens | ~45s (per document)
```

---

## 5. Files liên quan trong project

```
.
├── .env                         ← Cấu hình Langfuse (LANGFUSE_ENABLE_TRACE=true)
├── .env.example                 ← Template cấu hình
└── service/
    ├── langfuse_config.py       ← Core: init, traced_llm_func, flush
    └── lightrag_service.py      ← Tự động chọn traced/non-traced LLM
```

### `service/langfuse_config.py` — Các hàm chính

| Hàm | Mô tả |
|-----|-------|
| `is_langfuse_enabled()` | Đọc env `LANGFUSE_ENABLE_TRACE`, trả về `bool` |
| `get_langfuse_client()` | Singleton `Langfuse` client để tạo manual traces |
| `get_traced_llm_func()` | Trả về `async llm_model_func` bọc bởi `langfuse.openai` |
| `flush_langfuse()` | Flush pending events, gọi khi shutdown |

### Flow trong `lightrag_service.py`

```python
# Khi initialize():
if is_langfuse_enabled():
    active_llm_func = get_traced_llm_func()   # ← Langfuse-traced
    active_llm_kwargs = {}                     # OpenAI client tự xử lý options
else:
    active_llm_func = llm_model_func          # ← Ollama default
    active_llm_kwargs = LLM_MODEL_KWARGS

self.rag = LightRAG(llm_model_func=active_llm_func, ...)
```

---

## 6. Các metrics quan trọng để theo dõi

### Token Usage (Cost Control)
```
Insert 1 document (~3,000 chars):
  Entity extraction: ~8,000–15,000 tokens
  Relation summaries: ~2,000–5,000 tokens
  Total: ~10,000–20,000 tokens / document

Query (hybrid mode):
  Keyword extraction: ~500 tokens
  Context + generation: ~3,000–8,000 tokens
  Total: ~3,500–8,500 tokens / query
```

### Latency Benchmarks (llama3:latest local)
| Operation | Typical Latency |
|-----------|----------------|
| Insert 1 doc | 2–5 phút |
| Query (naive) | 5–15 giây |
| Query (hybrid) | 15–45 giây |
| Query (mix) | 20–60 giây |

---

## 7. Manual Tracing với `@observe`

Khi cần trace custom operations (ngoài LLM calls):

```python
from langfuse import observe
from service.langfuse_config import get_langfuse_client

@observe(name="custom-insert-pipeline")
async def my_insert_pipeline(texts: list[str]):
    lf = get_langfuse_client()
    
    # Tạo span thủ công
    with lf.start_as_current_span("preprocess"):
        processed = preprocess(texts)
    
    # Insert vào LightRAG (LLM calls được trace tự động)
    await service.insert(processed)
    
    # Thêm metadata vào trace
    lf.update_current_observation(
        metadata={"doc_count": len(texts)},
        tags=["insert", "production"]
    )
```

---

## 8. Troubleshooting

| Vấn đề | Nguyên nhân | Giải pháp |
|--------|-------------|-----------|
| Không thấy trace trên dashboard | Key sai hoặc `LANGFUSE_ENABLE_TRACE=false` | Kiểm tra `.env` và `/health` endpoint |
| Traces delay | Langfuse buffer chưa flush | Gọi `flush_langfuse()` hoặc chờ 30s |
| LLM calls chậm hơn | Overhead từ OTLP export | Bình thường, overhead < 50ms |
| `langfuse_enabled: false` ở `/health` | `.env` chưa load | Restart server sau khi sửa `.env` |
| Ollama timeout trong Langfuse | `num_ctx=32768` cần nhiều VRAM | Giảm xuống `num_ctx=16384` trong `.env` |

---

## 9. So sánh: Có và không có Langfuse

| | Không Langfuse | Có Langfuse |
|-|---------------|------------|
| Debug slow query | ❌ Không biết bước nào chậm | ✅ Thấy chính xác LLM call nào mất nhiều thời gian |
| Optimize cost | ❌ Không biết tốn bao nhiêu token | ✅ Dashboard token usage theo ngày/operation |
| Improve prompts | ❌ Không xem được full prompt | ✅ Xem raw prompt + response cho mọi call |
| Compare models | ❌ Manual testing | ✅ A/B test giữa llama3 vs mistral qua Langfuse |
| Production monitoring | ❌ Blind | ✅ Alerts + analytics real-time |

---

## Liên kết

- [Langfuse Docs](https://langfuse.com/docs)
- [Langfuse GitHub](https://github.com/langfuse/langfuse)
- [Langfuse Python SDK](https://langfuse.com/docs/sdk/python)
- [Self-hosted Docker Guide](https://langfuse.com/docs/deployment/self-host)
- `service/langfuse_config.py` — Implementation trong project này
