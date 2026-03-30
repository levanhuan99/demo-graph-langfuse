"""
Category 6: Graph Visualization
=================================
Đọc Knowledge Graph từ NetworkX storage và convert sang vis.js format.
Cung cấp:
  - graph_to_visjs()      : convert nx.Graph → dict tương thích vis.js
  - read_graph()          : đọc .graphml từ LightRAG storage
  - GRAPH_HTML_TEMPLATE   : HTML page với vis.js Network visualization
"""

import os
import json
import networkx as nx


# ── Graph reader ──────────────────────────────────────────────────────────────

def read_graph(working_dir: str) -> nx.Graph:
    """
    Đọc Knowledge Graph từ file GraphML do LightRAG/NetworkXStorage lưu.
    Trả về empty graph nếu chưa có dữ liệu.
    """
    graph_path = os.path.join(working_dir, "graph_chunk_entity_relation.graphml")
    if os.path.exists(graph_path):
        return nx.read_graphml(graph_path)
    return nx.DiGraph()


# ── Converter ─────────────────────────────────────────────────────────────────

_TYPE_COLORS: dict[str, str] = {
    "person":       "#FF6B6B",
    "organization": "#4ECDC4",
    "location":     "#45B7D1",
    "technology":   "#96CEB4",
    "concept":      "#FFEAA7",
    "event":        "#DDA0DD",
    "product":      "#FD79A8",
    "default":      "#74b9ff",
}


def graph_to_visjs(G: nx.Graph, max_nodes: int = 300) -> dict:
    """
    Convert NetworkX graph → vis.js Network format.

    Nếu graph quá lớn, chỉ lấy largest connected component (≤ max_nodes).
    Node size tỷ lệ với degree (số connections).
    """
    if G.number_of_nodes() == 0:
        return {"nodes": [], "edges": []}

    # Subgraph nếu quá lớn
    if G.number_of_nodes() > max_nodes:
        undirected = G.to_undirected()
        largest_cc = max(nx.connected_components(undirected), key=len)
        G = G.subgraph(largest_cc).copy()

    nodes: list[dict] = []
    edges: list[dict] = []

    # ── Nodes ─────────────────────────────────────────────────────────────────
    for node_id, data in G.nodes(data=True):
        entity_type = str(data.get("entity_type", "default")).lower()
        color = _TYPE_COLORS.get(entity_type, _TYPE_COLORS["default"])
        degree = G.degree(node_id)

        description = data.get("description", "No description")
        if len(description) > 250:
            description = description[:250] + "…"

        nodes.append({
            "id": node_id,
            "label": node_id[:35],
            "title": f"<b>{node_id}</b><br><i>{entity_type}</i><br>{description}",
            "color": {"background": color, "border": "#2d3436", "highlight": {"background": "#fdcb6e"}},
            "font": {"size": 12, "color": "#f0f0f0"},
            "shape": "dot",
            "size": 8 + min(degree * 3, 35),
        })

    # ── Edges ─────────────────────────────────────────────────────────────────
    for idx, (src, tgt, data) in enumerate(G.edges(data=True)):
        keywords = str(data.get("keywords", "") or "")
        label_text = keywords[:25] if keywords else ""
        description = data.get("description", "")
        if len(description) > 200:
            description = description[:200] + "…"

        edges.append({
            "id": idx,
            "from": src,
            "to": tgt,
            "title": description,
            "label": label_text,
            "font": {"size": 9, "align": "middle", "color": "#b2bec3"},
            "color": {"color": "#636e72", "opacity": 0.6},
            "arrows": {"to": {"enabled": True, "scaleFactor": 0.5}},
            "smooth": {"type": "continuous"},
        })

    return {"nodes": nodes, "edges": edges}


# ── HTML Template (Category 6 UI) ─────────────────────────────────────────────
GRAPH_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>LightRAG — Knowledge Graph Visualization</title>
  <script src="https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"></script>
  <style>
    *, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }
    body { font-family: 'Segoe UI', Arial, sans-serif; background: #1a1a2e; color: #eee; height: 100vh; display: flex; flex-direction: column; }

    /* ── Header ── */
    header {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      padding: 12px 24px; display: flex; align-items: center;
      justify-content: space-between; flex-shrink: 0;
    }
    header h1 { font-size: 1.3em; font-weight: 700; }
    header .badge {
      font-size: 0.75em; background: rgba(255,255,255,.15);
      padding: 3px 10px; border-radius: 20px;
    }

    /* ── Controls ── */
    #controls {
      background: #16213e; padding: 10px 24px;
      display: flex; gap: 10px; align-items: center; flex-wrap: wrap;
      flex-shrink: 0; border-bottom: 1px solid #2d3436;
    }
    #controls input {
      flex: 1; min-width: 180px; padding: 6px 12px;
      border-radius: 6px; border: 1px solid #4a4a6a;
      background: #0f3460; color: #fff; font-size: 0.9em;
    }
    #controls input::placeholder { color: #636e72; }
    #controls button, #controls select {
      padding: 6px 14px; border-radius: 6px; border: none;
      background: #667eea; color: white; cursor: pointer;
      font-weight: 600; font-size: 0.88em;
    }
    #controls button:hover { background: #764ba2; }
    #controls select { background: #0f3460; border: 1px solid #4a4a6a; }

    /* ── Stats bar ── */
    #statsbar {
      background: #0f3460; padding: 5px 24px;
      font-size: 0.82em; display: flex; gap: 20px; flex-shrink: 0;
    }
    #statsbar span { color: #4ECDC4; font-weight: 700; }

    /* ── Network canvas ── */
    #network { width: 100%; height: calc(100vh - 130px); }

    /* ── Legend ── */
    #legend {
      position: absolute; bottom: 20px; right: 20px;
      background: rgba(22,33,62,.92); border: 1px solid #4a4a6a;
      border-radius: 10px; padding: 12px 16px; font-size: 0.8em;
      pointer-events: none;
    }
    #legend b { display: block; margin-bottom: 6px; color: #a29bfe; }
    .l-item { display: flex; align-items: center; gap: 8px; margin: 4px 0; }
    .l-dot  { width: 11px; height: 11px; border-radius: 50%; flex-shrink: 0; }

    /* ── Tooltip override ── */
    .vis-tooltip {
      background: #2d3436 !important; color: #fff !important;
      border: 1px solid #636e72 !important; border-radius: 6px !important;
      padding: 6px 10px !important; font-size: 0.82em !important;
      max-width: 280px;
    }
  </style>
</head>
<body>
  <header>
    <h1>🧠 LightRAG — Knowledge Graph Visualization</h1>
    <div class="badge">Category 6 · vis.js Network</div>
  </header>

  <div id="controls">
    <input type="text" id="searchInput" placeholder="🔍 Tìm kiếm node…" />
    <button onclick="searchNode()">Tìm</button>
    <button onclick="resetView()">↺ Reset</button>
    <button onclick="loadGraph()">⟳ Reload</button>
    <select id="layoutSel" onchange="changeLayout()">
      <option value="physics">Force Layout</option>
      <option value="hierarchical">Hierarchical</option>
    </select>
    <select id="filterType" onchange="filterByType()">
      <option value="all">All Types</option>
      <option value="person">Person</option>
      <option value="organization">Organization</option>
      <option value="technology">Technology</option>
      <option value="concept">Concept</option>
      <option value="location">Location</option>
    </select>
  </div>

  <div id="statsbar">
    <div>Nodes: <span id="nodeCount">0</span></div>
    <div>Edges: <span id="edgeCount">0</span></div>
    <div>Status: <span id="statusText">Loading…</span></div>
  </div>

  <div id="network"></div>

  <div id="legend">
    <b>Entity Types</b>
    <div class="l-item"><div class="l-dot" style="background:#FF6B6B"></div>Person</div>
    <div class="l-item"><div class="l-dot" style="background:#4ECDC4"></div>Organization</div>
    <div class="l-item"><div class="l-dot" style="background:#45B7D1"></div>Location</div>
    <div class="l-item"><div class="l-dot" style="background:#96CEB4"></div>Technology</div>
    <div class="l-item"><div class="l-dot" style="background:#FFEAA7"></div>Concept</div>
    <div class="l-item"><div class="l-dot" style="background:#FD79A8"></div>Product</div>
    <div class="l-item"><div class="l-dot" style="background:#DDA0DD"></div>Event</div>
    <div class="l-item"><div class="l-dot" style="background:#74b9ff"></div>Default</div>
  </div>

  <script>
    let network   = null;
    let allNodes  = [];
    let allEdges  = [];
    const container = document.getElementById('network');

    const baseOptions = {
      nodes:   { borderWidth: 1.5, shadow: { enabled: true, size: 5 } },
      edges:   { shadow: { enabled: true, size: 3 } },
      physics: {
        enabled: true,
        barnesHut: {
          gravitationalConstant: -8000,
          centralGravity: 0.3,
          springLength: 100,
          springConstant: 0.04,
          damping: 0.09,
        },
        maxVelocity: 50,
        solver: 'barnesHut',
        stabilization: { iterations: 250, fit: true },
      },
      interaction: {
        hover: true, tooltipDelay: 100,
        navigationButtons: true, keyboard: true,
        multiselect: true,
      },
    };

    async function loadGraph() {
      document.getElementById('statusText').textContent = 'Loading…';
      try {
        const res  = await fetch('/api/graph/data');
        const json = await res.json();

        if (json.data && json.data.nodes.length > 0) {
          allNodes = json.data.nodes;
          allEdges = json.data.edges;

          document.getElementById('nodeCount').textContent  = json.node_count;
          document.getElementById('edgeCount').textContent  = json.edge_count;
          document.getElementById('statusText').textContent = '✅ Ready';

          const dataset = {
            nodes: new vis.DataSet(allNodes),
            edges: new vis.DataSet(allEdges),
          };

          if (network) {
            network.setData(dataset);
          } else {
            network = new vis.Network(container, dataset, baseOptions);
          }

          network.once('stabilizationIterationsDone', () => {
            network.fit({ animation: { duration: 500 } });
            network.setOptions({ physics: { enabled: false } }); // tắt physics sau khi ổn định
          });
          // Fallback fit sau 3s
          setTimeout(() => { if (network) network.fit({ animation: { duration: 400 } }); }, 3000);
        } else {
          document.getElementById('statusText').textContent =
            '⚠️ Chưa có dữ liệu — hãy insert documents trước';
        }
      } catch (err) {
        document.getElementById('statusText').textContent = '❌ ' + err.message;
      }
    }

    function searchNode() {
      const q = document.getElementById('searchInput').value.toLowerCase();
      if (!network || !q) return;
      const hits = allNodes.filter(n =>
        n.label.toLowerCase().includes(q) ||
        (n.title && n.title.toLowerCase().includes(q))
      );
      if (hits.length > 0) {
        network.selectNodes(hits.map(n => n.id));
        network.focus(hits[0].id, { scale: 1.8, animation: { duration: 600 } });
      }
    }

    function resetView() {
      if (network) network.fit({ animation: { duration: 500 } });
    }

    function changeLayout() {
      if (!network) return;
      const v = document.getElementById('layoutSel').value;
      if (v === 'hierarchical') {
        network.setOptions({ layout: { hierarchical: { enabled: true, direction: 'UD', sortMethod: 'directed' } }, physics: { enabled: false } });
      } else {
        network.setOptions({ layout: { hierarchical: { enabled: false } }, physics: baseOptions.physics });
      }
    }

    function filterByType() {
      if (!network) return;
      const t = document.getElementById('filterType').value;
      let filtered = allNodes;
      if (t !== 'all') {
        filtered = allNodes.filter(n =>
          n.title && n.title.toLowerCase().includes('<i>' + t + '</i>')
        );
      }
      const ids = new Set(filtered.map(n => n.id));
      const filteredEdges = allEdges.filter(e => ids.has(e.from) && ids.has(e.to));
      const dataset = { nodes: new vis.DataSet(filtered), edges: new vis.DataSet(filteredEdges) };
      network.setData(dataset);
      document.getElementById('nodeCount').textContent  = filtered.length;
      document.getElementById('edgeCount').textContent  = filteredEdges.length;
    }

    document.getElementById('searchInput').addEventListener('keyup', e => {
      if (e.key === 'Enter') searchNode();
    });

    window.addEventListener('load', loadGraph);
  </script>
</body>
</html>
"""
