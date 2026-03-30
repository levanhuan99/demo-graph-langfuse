# Hướng dẫn đọc hiểu Graph Visualization UI

> **URL**: `http://localhost:8010/graph`  
> **Dữ liệu thực tế của project**: 63 nodes · 16 edges

---

## Mục lục

1. [Knowledge Graph là gì?](#1-knowledge-graph-là-gì)
2. [Nodes là gì?](#2-nodes-là-gì)
3. [Edges là gì?](#3-edges-là-gì)
4. [Entity Types là gì?](#4-entity-types-là-gì)
5. [Màu sắc và kích thước nodes](#5-màu-sắc-và-kích-thước-nodes)
6. [Force Layout vs Hierarchical Layout](#6-force-layout-vs-hierarchical-layout)
7. [Các thành phần trên UI](#7-các-thành-phần-trên-ui)
8. [Cách đọc graph để hiểu được nhiều thông tin nhất](#8-cách-đọc-graph-để-hiểu-được-nhiều-thông-tin-nhất)
9. [Các pattern phổ biến trong graph](#9-các-pattern-phổ-biến-trong-graph)
10. [Tips & Tricks](#10-tips--tricks)

---

## 1. Knowledge Graph là gì?

**Knowledge Graph (KG)** là một mạng lưới thể hiện **kiến thức có cấu trúc** dưới dạng đồ thị. LightRAG tự động xây dựng KG bằng cách:

1. Đọc documents bạn insert (ví dụ: `01_ai_overview.txt`, `02_machine_learning.txt`)
2. Dùng LLM (llama3) để **trích xuất entities** (thực thể) và **relations** (mối quan hệ)
3. Lưu kết quả vào file `data/storage/graph_chunk_entity_relation.graphml`
4. Hiển thị bằng vis.js tại `/graph`

**Ví dụ thực tế từ graph của bạn:**
```
Văn bản gốc: "Machine Learning is a subset of Artificial Intelligence"
           ↓ LLM extract
Node: "Machine Learning" (concept)
Node: "Artificial Intelligence" (concept)
Edge: Artificial Intelligence → Machine Learning  [keywords: "subset of"]
```

---

## 2. Nodes là gì?

**Node** (điểm tròn trên graph) = **một thực thể (entity)** được trích xuất từ documents.

### Thông tin của một node

Khi bạn **hover chuột** lên một node, tooltip hiện ra:

```
┌─────────────────────────────────────────────┐
│  Machine Learning                           │  ← Tên entity
│  concept                                    │  ← Entity type
│  A subset of AI that enables systems to     │  ← Mô tả (tối đa 250 ký tự)
│  learn and improve from experience...       │
└─────────────────────────────────────────────┘
```

### Dữ liệu thực tế trong graph của bạn (63 nodes)

| Node (Entity) | Type | Degree (số kết nối) |
|---------------|------|---------------------|
| Machine Learning | concept | **4** ← Hub lớn nhất |
| Artificial Intelligence | concept | 2 |
| Deep Learning | concept | 2 |
| Transformer Architecture | method | 2 |
| LLaMA 3 | software | 2 |
| OpenAI | organization | 1 |
| Alan Turing | person | 1 |
| Hugging Face | organization | 1 |

> **63 nodes** = LightRAG đã tìm ra 63 thực thể khác nhau từ 3 documents của bạn.

---

## 3. Edges là gì?

**Edge** (đường nối có mũi tên) = **mối quan hệ** giữa hai entities.

### Thông tin của một edge

Hover lên một edge để xem tooltip:

```
┌─────────────────────────────────────────────┐
│  Artificial Intelligence is the broader     │  ← Mô tả quan hệ
│  field that encompasses Machine Learning    │
│  as a subset discipline                     │
└─────────────────────────────────────────────┘
```

Label ngắn hiện trên đường nối = **keywords** của quan hệ (tối đa 25 ký tự):

```
Artificial Intelligence ──[subset of]──→ Machine Learning
```

### Dữ liệu thực tế (16 edges)

| Nguồn (Source) | Đích (Target) | Keywords |
|----------------|---------------|----------|
| Artificial Intelligence | Machine Learning | concept relationship, subset of |
| Artificial Intelligence | Deep Learning | concept relationship, specialization of |
| Machine Learning | Retrieval-Augmented Generation (RAG) | combination of, technique relationship |
| Machine Learning | Alan Turing | concept, pioneer |
| Deep Learning | Knowledge Graphs | application of, concept relationship |
| OpenAI | Hugging Face | connection between, organization relationship |
| Google DeepMind | Meta AI Research (FAIR) | connection between, organization relationship |

> **Mũi tên** chỉ **chiều của quan hệ**: `A → B` có nghĩa là A liên quan đến B theo hướng đó.  
> Ví dụ: `AI → Machine Learning` = "AI bao gồm Machine Learning" (không phải ngược lại).

### Tại sao graph này chỉ có 16 edges nhưng 63 nodes?

Graph của bạn **sparse** (thưa) — nhiều nodes nhưng ít kết nối. Điều này xảy ra vì:
- 3 documents còn ít, LLM extract được nhiều entities nhưng ít relations rõ ràng
- Mỗi entity xuất hiện trong nhiều văn cảnh khác nhau nhưng LLM chỉ tạo edge khi 2 entities có quan hệ trực tiếp

---

## 4. Entity Types là gì?

**Entity type** = phân loại thực thể, do LLM tự động phán đoán từ context.

### Entity types trong graph của bạn

| Type | Số lượng | Ví dụ thực tế |
|------|----------|---------------|
| **software** | 22 | LLaMA 3, GPT-4, BERT, Transformer Architecture |
| **concept** | 14 | Machine Learning, Deep Learning, Artificial Intelligence |
| **organization** | 10 | OpenAI, Google DeepMind, Meta AI Research (FAIR), Hugging Face |
| **method** | 5 | Backpropagation, Gradient Descent |
| **knowledgebase** | 3 | Knowledge Graphs |
| **person** | 3 | Alan Turing, Geoffrey Hinton, Yann LeCun |
| **content** | 2 | Các loại nội dung/tài liệu |
| **award** | 1 | Turing Award |
| **system** | 1 | Hệ thống |
| **platform** | 1 | Platform |
| **UNKNOWN** | 1 | LLM không xác định được type |

> **Lưu ý**: Types như `software`, `method`, `knowledgebase` là do LLM của bạn tự đặt — LightRAG không ép buộc một bộ types cố định. LLM tự suy ra từ context. Đây là điểm khác biệt so với màu sắc trong legend (chỉ cover 8 types chuẩn).

### Tại sao nhiều nodes có màu xanh nhạt (default)?

Vì graph của bạn dùng types như `software`, `method`, `knowledgebase`... **không nằm** trong 8 colors chuẩn được định nghĩa trong code, nên chúng đều rơi vào màu `default` (`#74b9ff` — xanh nhạt).

```python
_TYPE_COLORS = {
    "person":       "#FF6B6B",   # đỏ
    "organization": "#4ECDC4",   # teal
    "location":     "#45B7D1",   # xanh dương
    "technology":   "#96CEB4",   # xanh lá
    "concept":      "#FFEAA7",   # vàng
    "event":        "#DDA0DD",   # tím
    "product":      "#FD79A8",   # hồng
    "default":      "#74b9ff",   # xanh nhạt ← software/method/system/... đều ra đây
}
```

---

## 5. Màu sắc và kích thước nodes

### Màu sắc = Entity Type

```
🟡 Vàng    (#FFEAA7) = concept      → Machine Learning, Deep Learning, AI
🟢 Teal    (#4ECDC4) = organization  → OpenAI, Google DeepMind, Hugging Face
🔴 Đỏ     (#FF6B6B) = person        → Alan Turing, Geoffrey Hinton
🔵 Xanh nhạt (#74b9ff) = default    → software, method, knowledgebase...
```

### Kích thước = Số lượng connections (Degree)

```
Công thức: size = 8 + min(degree × 3, 35)

degree = 0  → size = 8   (điểm nhỏ, isolated node)
degree = 1  → size = 11  (kết nối ít)
degree = 4  → size = 20  (hub — Machine Learning trong graph của bạn)
degree = 10 → size = 38  (super hub)
```

**Quy tắc đọc nhanh:**
> **Node càng to = càng quan trọng = nhiều entities khác liên quan đến nó**

Trong graph của bạn, `Machine Learning` là node lớn nhất (degree = 4).

### Màu khi selected/highlight

Khi click chọn một node, nó chuyển sang màu **vàng cam** (`#fdcb6e`) để phân biệt.

---

## 6. Force Layout vs Hierarchical Layout

### Force Layout (mặc định)

```
Physics simulation — các nodes tự đẩy/kéo nhau như lực vật lý:

  ┌──────────────────────────────────────────────────────┐
  │                                                      │
  │       [OpenAI]──────[Hugging Face]                  │
  │                                                      │
  │  [Alan Turing]──[Machine Learning]──[Deep Learning] │
  │                        │                            │
  │               [Artificial Intelligence]             │
  │                                                      │
  └──────────────────────────────────────────────────────┘
  Nodes liên kết nhiều → co cụm lại gần nhau (cluster)
  Nodes không liên kết → bị đẩy ra xa
```

**Physics parameters:**
| Tham số | Ý nghĩa | Giá trị trong code |
|---------|---------|-------------------|
| `gravitationalConstant: -8000` | Lực đẩy giữa các nodes | Càng âm = nodes đẩy nhau mạnh |
| `centralGravity: 0.3` | Lực kéo về trung tâm | Giữ graph không bị văng ra ngoài |
| `springLength: 100` | Độ dài edge mong muốn | Khoảng cách giữa 2 nodes liên kết |
| `springConstant: 0.04` | Độ cứng của spring | Càng lớn = edges càng giữ nodes gần |
| `damping: 0.09` | Giảm chấn dao động | Giúp hệ thống ổn định |

**Khi nào dùng Force Layout:**
- Muốn thấy **clusters** (nhóm entities liên quan)
- Muốn tìm **hub nodes** (nodes to = trung tâm kết nối)
- Graph với nhiều connections tự nhiên

---

### Hierarchical Layout

```
Sắp xếp theo tầng từ trên xuống dưới (Top-Down):

  ┌──────────────────────────────────────────────────────┐
  │         [Artificial Intelligence]                   │  ← Tầng 0 (root)
  │                 │         │                         │
  │      [Machine Learning] [Deep Learning]             │  ← Tầng 1
  │            │                 │                      │
  │    [RAG] [Alan Turing]  [Knowledge Graphs]          │  ← Tầng 2
  └──────────────────────────────────────────────────────┘
  Theo chiều của directed edges
```

**Khi nào dùng Hierarchical:**
- Muốn thấy **cấu trúc phân cấp** (cái gì là parent của cái gì)
- Graph có nhiều edges theo một chiều rõ ràng (ví dụ: `AI → ML → Deep Learning`)
- Muốn trace **dependency chain**

> **Graph của bạn**: Hierarchical khá phù hợp vì có chain `AI → Machine Learning → RAG` thể hiện quan hệ phân cấp khái niệm.

---

## 7. Các thành phần trên UI

```
┌────────────────────────────────────────────────────────────────────┐
│  🧠 LightRAG — Knowledge Graph Visualization    Category 6 · vis.js│  ← Header
├────────────────────────────────────────────────────────────────────┤
│  [🔍 Tìm kiếm node…] [Tìm] [↺ Reset] [⟳ Reload] [Layout▼] [Type▼]│  ← Controls
├────────────────────────────────────────────────────────────────────┤
│  Nodes: 63   Edges: 16   Status: ✅ Ready                          │  ← Stats bar
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│                    [Graph canvas]                                  │  ← Network
│                                                                    │
│                                          ┌─────────────────┐      │
│                                          │ Entity Types    │      │  ← Legend
│                                          │ ● Person        │      │
│                                          │ ● Organization  │      │
│                                          └─────────────────┘      │
└────────────────────────────────────────────────────────────────────┘
```

### Giải thích từng thành phần

#### 🔍 Search box + nút "Tìm"
- Nhập tên entity (ví dụ: `Machine Learning`) → Enter hoặc click "Tìm"
- Graph sẽ **zoom** vào node đó và **highlight** (chọn) nó
- Tìm kiếm theo cả **tên** và **nội dung description**

#### ↺ Reset
- Fit toàn bộ graph vào viewport
- Dùng khi bạn đã zoom quá vào một khu vực và muốn xem lại toàn cảnh

#### ⟳ Reload
- Gọi lại `/api/graph/data` để lấy dữ liệu mới nhất
- Cần dùng sau khi bạn insert thêm documents hoặc thêm entities/relations qua API

#### Layout selector
| Option | Mô tả |
|--------|-------|
| **Force Layout** | Physics simulation, tự clustering |
| **Hierarchical** | Top-down tầng bậc |

#### Type filter (All Types / Person / Organization / Technology / Concept / Location)
- Lọc để chỉ hiển thị **một loại entity**
- Rất hữu ích khi graph nhiều nodes: lọc `Organization` để chỉ thấy các tổ chức
- **Lưu ý**: Filter chỉ áp dụng với 6 types chuẩn. `software`, `method`... sẽ ẩn khi lọc

#### Stats bar
| Field | Ý nghĩa |
|-------|---------|
| **Nodes** | Số entities đang hiển thị (có thể thay đổi khi filter) |
| **Edges** | Số relations đang hiển thị |
| **Status** | `✅ Ready` = đã load xong · `Loading…` = đang tải · `⚠️` = chưa có data |

#### Legend (góc phải dưới)
- Bảng màu = entity type
- Là reference nhanh khi nhìn graph

#### Navigation buttons (vis.js built-in)
- Xuất hiện ở góc phải dưới canvas: `+`, `-`, và directional arrows
- Zoom in/out và pan (kéo) graph

---

## 8. Cách đọc graph để hiểu được nhiều thông tin nhất

### Bước 1: Nhìn tổng quan — tìm Hub nodes

> **Hub = node to nhất** = entity quan trọng nhất trong knowledge base

Trong graph của bạn → `Machine Learning` là hub lớn nhất (4 connections).  
**Điều này nghĩa là**: Machine Learning là khái niệm trung tâm được nhắc đến nhiều nhất trong 3 documents, liên quan đến nhiều thứ nhất.

```
Cách làm:
1. Mở /graph → Force Layout
2. Quan sát ngay: nodes to nhất ở đâu?
3. Hover vào nodes to → đọc description
```

### Bước 2: Đọc clusters — tìm nhóm kiến thức

Trong Force Layout, các nodes liên quan sẽ **co cụm** lại. Mỗi cụm = một chủ đề:

```
Ví dụ có thể thấy trong graph của bạn:
  Cụm 1: [AI] → [Machine Learning] → [Deep Learning]   (AI core concepts)
  Cụm 2: [OpenAI] ↔ [Hugging Face]                      (AI Organizations)
  Cụm 3: [Google DeepMind] ↔ [Meta AI Research (FAIR)]  (Research Labs)
  
  Nodes đứng một mình xa xa = isolated nodes (ít liên kết)
```

### Bước 3: Follow the arrows — trace relationships

Mũi tên chỉ chiều quan hệ. Đọc edge = đọc một câu:

```
[Artificial Intelligence] ──[subset of]──→ [Machine Learning]
= "Artificial Intelligence contains Machine Learning as a subset"

[Machine Learning] ──[pioneer]──→ [Alan Turing]
= "Machine Learning field was pioneered by Alan Turing"
```

**Cách làm:**
1. Click vào một node (ví dụ: `Machine Learning`)
2. Nhìn tất cả edges nối vào/ra
3. Hover từng edge để đọc description đầy đủ

### Bước 4: Dùng filter để deep-dive từng nhóm

```
Ví dụ: Muốn hiểu "Các tổ chức nào được nhắc đến?"
→ Filter: Organization
→ Chỉ còn OpenAI, Google DeepMind, Hugging Face, Meta AI Research...
→ Thấy ngay ai liên kết với ai
```

### Bước 5: Search để navigate nhanh

```
Ví dụ: Muốn tìm "LLaMA 3 liên quan đến gì?"
→ Search: "LLaMA 3"
→ Graph zoom vào node đó
→ Nhìn edges xung quanh
→ Hover để đọc relations
```

### Bước 6: Switch sang Hierarchical để thấy "cái gì sinh ra cái gì"

```
Force Layout → thấy: "ai liên quan đến ai"
Hierarchical → thấy: "cấu trúc phân cấp, cái gì là nền tảng của cái gì"

Với graph AI concepts: Hierarchical sẽ cho thấy
AI (tầng gốc) → ML, DL (tầng con) → RAG, Knowledge Graph (tầng lá)
```

---

## 9. Các pattern phổ biến trong graph

### Pattern 1: Star (Hình sao)
```
        [B]
         |
[A] ─── [Hub] ─── [C]
         |
        [D]
```
**Nghĩa là**: Hub là entity trung tâm, nhiều thứ liên quan đến nó.  
**Ví dụ của bạn**: `Machine Learning` là star center.

### Pattern 2: Chain (Chuỗi)
```
[A] → [B] → [C] → [D]
```
**Nghĩa là**: Chuỗi phụ thuộc hoặc phát triển theo thứ tự.  
**Ví dụ của bạn**: `AI → Machine Learning → RAG`

### Pattern 3: Cluster (Cụm đứng riêng)
```
Nhóm 1: [A]──[B]──[C]      Nhóm 2: [X]──[Y]
```
**Nghĩa là**: Hai nhóm hoàn toàn không liên quan trong documents.  
**Đây là vấn đề**: Nếu bạn thấy nhiều isolated nodes = documents chưa đủ phong phú để LLM tạo relations.

### Pattern 4: Isolated node
```
                    [Z]   ← không có edge nào
```
**Nghĩa là**: Entity được nhắc đến nhưng không có quan hệ rõ ràng với entity nào khác trong cùng document.

---

## 10. Tips & Tricks

### Tip 1: Zoom & Pan
- **Scroll wheel** → zoom in/out
- **Click + drag** (trên background) → pan (kéo canvas)
- **Click + drag** (trên node) → di chuyển node
- Nút **↺ Reset** → về lại toàn cảnh

### Tip 2: Multi-select
- `Ctrl + Click` → chọn nhiều nodes cùng lúc
- Giúp so sánh các nodes

### Tip 3: Stabilization
Khi load lần đầu, graph **chạy physics** để tự sắp xếp vị trí (~250 iterations). Sau khi ổn định, physics **tắt tự động** → graph không còn di chuyển.

Nếu muốn physics chạy lại:
- Click `⟳ Reload` → graph sẽ recalculate positions

### Tip 4: Đọc graph sparse (như graph của bạn)
Graph 63 nodes / 16 edges = **rất sparse**. Cách đọc hiệu quả:
1. **Focus vào 10 hub nodes** (danh sách ở Bảng Section 2)
2. **Dùng Hierarchical** để thấy cấu trúc rõ hơn với graph nhỏ
3. **Hover từng edge** vì mỗi edge mang nhiều thông tin

### Tip 5: Mở rộng graph — insert thêm documents
63 nodes / 16 edges → graph vẫn sparse. Thêm documents → LLM tìm ra nhiều relations hơn:
```bash
# Insert thêm docs
python insert_docs.py
# Reload graph
click ⟳ Reload trên UI
```

### Tip 6: Performance
Graph được giới hạn `max_nodes = 300`. Nếu graph > 300 nodes, hệ thống chỉ lấy **largest connected component**. Với graph hiện tại của bạn (63 nodes) → không bị giới hạn này.

---

## Quick Reference Card

```
Nhìn vào graph → hỏi ngay những câu này:

Q: Entity nào quan trọng nhất?
A: → Node to nhất (nhiều connections)

Q: Hai entities có liên quan không?
A: → Có edge nối? Mũi tên đi hướng nào?

Q: Nhóm kiến thức này về chủ đề gì?
A: → Nhìn cluster, đọc label các nodes trong cụm

Q: Entity này là loại gì (người / tổ chức / công nghệ)?
A: → Nhìn màu + hover xem type trong tooltip

Q: Cấu trúc phân cấp của domain?
A: → Switch Hierarchical layout

Q: Tìm entity cụ thể?
A: → Search box → Enter → graph zoom vào

Q: Chỉ muốn xem người / tổ chức?
A: → Type filter dropdown
```

---

*Tài liệu này được generate từ graph thực tế của project với 63 nodes và 16 edges trích xuất từ 3 sample documents về AI/ML.*
