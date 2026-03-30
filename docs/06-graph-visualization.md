# Category 6: Graph Visualization

> **File**: `service/graph_viz.py`

---

## Tổng quan

LightRAG lưu Knowledge Graph dưới dạng NetworkX DiGraph trong file `.graphml`.
Category 6 đọc file này, convert sang format tương thích **vis.js Network**,
và render thành interactive HTML page.

---

## Pipeline Visualization

```
data/storage/
graph_chunk_entity_relation.graphml
         │
         ▼
    read_graph()
    nx.read_graphml(path)
    → nx.DiGraph (in-memory)
         │
         ▼
    graph_to_visjs()
    Convert nodes + edges
    → vis.js format (dict)
         │
         ├──────────────────┐
         ▼                  ▼
  GET /api/graph/data    GET /graph
  JSON response          HTML page
  (vis.js data)          (vis.js Network)
```

---

## Cấu trúc dữ liệu vis.js

```python
{
  "nodes": [
    {
      "id": "LightRAG",
      "label": "LightRAG",
      "title": "<b>LightRAG</b><br><i>technology</i><br>A fast RAG system...",
      "color": {
        "background": "#96CEB4",       # Màu theo entity_type
        "border": "#2d3436",
        "highlight": {"background": "#fdcb6e"}
      },
      "size": 18,                       # Tỷ lệ với degree (số connections)
      "shape": "dot",
      "font": {"size": 12, "color": "#f0f0f0"}
    }
  ],
  "edges": [
    {
      "id": 0,
      "from": "HKUDS",
      "to": "LightRAG",
      "title": "HKUDS developed and maintains LightRAG...",
      "label": "developed",            # keywords truncated to 25 chars
      "arrows": {"to": {"enabled": True, "scaleFactor": 0.5}},
      "color": {"color": "#636e72", "opacity": 0.6}
    }
  ]
}
```

---

## Entity Type → Màu sắc

| Entity Type | Màu | Hex |
|-------------|-----|-----|
| Person | 🔴 Red | `#FF6B6B` |
| Organization | 🟢 Teal | `#4ECDC4` |
| Location | 🔵 Blue | `#45B7D1` |
| Technology | 🟩 Green | `#96CEB4` |
| Concept | 🟡 Yellow | `#FFEAA7` |
| Event | 🟣 Purple | `#DDA0DD` |
| Product | 🩷 Pink | `#FD79A8` |
| Default | 🔵 Light Blue | `#74b9ff` |

---

## Node Size = Degree Centrality

```python
# Size tỷ lệ với số connections (degree)
size = 8 + min(G.degree(node_id) * 3, 35)
# → Hub nodes (nhiều connections) sẽ to hơn
# → Isolated nodes sẽ nhỏ hơn
```

---

## HTML Visualization Features

### Layout Options

| Layout | Đặc điểm |
|--------|---------|
| **Force Layout** (mặc định) | Physics-based, nodes tự đẩy nhau, clusters rõ ràng |
| **Hierarchical** | Top-down, phù hợp graph có hierarchy |

### Physics Engine (Force Layout)

```javascript
physics: {
  forceAtlas2Based: {
    gravitationalConstant: -30,   // Lực đẩy giữa nodes
    centralGravity: 0.005,        // Lực kéo vào trung tâm
    springLength: 200,            // Độ dài edge mong muốn
    springConstant: 0.18,         // Độ cứng của spring
  },
  stabilization: { iterations: 200 }  // Số iterations để stabilize
}
```

### Interactive Controls

| Control | Chức năng |
|---------|----------|
| 🔍 Search box | Tìm kiếm nodes theo tên hoặc description |
| 🔄 Reload | Reload graph data từ API |
| ↺ Reset | Fit toàn bộ graph vào viewport |
| Layout select | Chuyển giữa Force và Hierarchical |
| Type filter | Lọc nodes theo entity_type |

### Hover Tooltip

Khi hover lên node:
```
┌─────────────────────────────────┐
│ LightRAG                        │
│ technology                      │
│ A simple and fast RAG system... │
└─────────────────────────────────┘
```

---

## Max Nodes và Performance

```python
def graph_to_visjs(G: nx.Graph, max_nodes: int = 300) -> dict:
    """
    Nếu graph > 300 nodes → chỉ lấy largest connected component.
    Tránh performance issues khi render quá nhiều nodes trong browser.
    """
    if G.number_of_nodes() > max_nodes:
        undirected = G.to_undirected()
        largest_cc = max(nx.connected_components(undirected), key=len)
        G = G.subgraph(largest_cc).copy()
```

**Tips khi graph lớn:**
- Dùng filter theo entity type để xem từng nhóm
- Zoom vào khu vực quan tâm
- Dùng search để navigate đến node cụ thể
- Switch sang Hierarchical layout cho overview

---

## GraphML Format

NetworkXStorage lưu graph dưới dạng GraphML:

```xml
<?xml version='1.0' encoding='utf-8'?>
<graphml>
  <graph edgedefault="directed">
    <node id="LightRAG">
      <data key="entity_type">technology</data>
      <data key="description">A fast RAG system...</data>
      <data key="source_id">doc-001</data>
    </node>
    <node id="HKUDS">
      <data key="entity_type">organization</data>
      <data key="description">Hong Kong University...</data>
    </node>
    <edge source="HKUDS" target="LightRAG">
      <data key="description">HKUDS developed LightRAG</data>
      <data key="keywords">developed created</data>
      <data key="weight">2.0</data>
    </edge>
  </graph>
</graphml>
```

---

## API: Lấy graph data

```bash
# Lấy JSON data
curl http://localhost:8000/api/graph/data

# Response
{
  "node_count": 145,
  "edge_count": 312,
  "data": {
    "nodes": [...],
    "edges": [...]
  }
}
```

---

## Mở Visualization UI

```bash
# Chạy server
python main.py

# Mở browser
open http://localhost:8000/graph
```

---

## Alternatives cho Visualization

| Tool | Pros | Cons |
|------|------|------|
| **vis.js** (service này) | Zero-dep, interactive, đẹp | Client-side only |
| **Gephi** | Mạnh nhất, nhiều layouts | Phần mềm riêng |
| **Pyvis** | Python, dễ dùng | Static HTML |
| **D3.js** | Customizable tối đa | Cần code nhiều |
| **Neo4J Browser** | Best for Neo4J | Chỉ cho Neo4J |
| **LightRAG WebUI** | Official UI | Cần build frontend |

---

## LightRAG Official WebUI

LightRAG có WebUI chính thức với tính năng đầy đủ hơn:

```bash
# Cài lightrag-hku[api]
pip install "lightrag-hku[api]"

# Tạo .env từ env.example
cp env.example .env
# Cấu hình OLLAMA settings trong .env

# Chạy official server
lightrag-server
# → Truy cập: http://localhost:9621/webui/
```

WebUI chính thức có thêm:
- Document management UI
- Query interface với real-time display
- Advanced graph visualization với gravity settings
- Subgraph filtering và node detail panel
