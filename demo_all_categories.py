"""
demo_all_categories.py — Demo script cho tất cả 6 category của LightRAG
=========================================================================
Chạy standalone (không cần server) để xem LightRAG hoạt động.

Usage:
    cd /Users/levanhuan/Developers/lab/LightRag-learning
    source .venv/bin/activate
    python demo_all_categories.py
"""

import asyncio
import os
import json

from service.lightrag_service import LightRAGService
from service.query_service import QUERY_MODE_DESCRIPTIONS
from service.kg_service import KnowledgeGraphService
from service.graph_viz import read_graph, graph_to_visjs
from service.config import WORKING_DIR


def print_section(title: str, category: str = "") -> None:
    line = "═" * 62
    print(f"\n{line}")
    if category:
        print(f"  {category}")
    print(f"  {title}")
    print(line)


async def main() -> None:

    # ══════════════════════════════════════════════════════════════
    # CATEGORY 1: Core / SDK
    # ══════════════════════════════════════════════════════════════
    print_section("Khởi tạo LightRAG với Ollama", "🔷 CATEGORY 1: Core / SDK")

    service = LightRAGService.get_instance()
    await service.initialize()

    print("✅ LightRAG initialized:")
    print("   LLM       : llama3:latest (Ollama)")
    print("   Embedding : nomic-embed-text / 768-dim (Ollama)")
    print("   KV store  : JsonKVStorage")
    print("   Vector DB : NanoVectorDBStorage")
    print("   Graph     : NetworkXStorage")
    print("   Doc track : JsonDocStatusStorage")

    # ── Insert sample documents ────────────────────────────────────
    print_section("Insert sample documents", "🔷 CATEGORY 1: Core / SDK — Insert")

    sample_dir = "./data/sample_docs"
    inserted = 0
    if os.path.exists(sample_dir):
        for fname in sorted(os.listdir(sample_dir)):
            if fname.endswith(".txt"):
                fpath = os.path.join(sample_dir, fname)
                with open(fpath, encoding="utf-8") as f:
                    content = f.read()
                print(f"   📄 Inserting '{fname}' ({len(content)} chars)…")
                await service.insert(content, doc_ids=fname.replace(".txt", ""))
                print(f"      ✅ Done")
                inserted += 1
    else:
        # Insert inline example nếu không có sample docs
        await service.insert(
            "LightRAG is a simple and fast retrieval-augmented generation system "
            "developed by HKUDS that integrates knowledge graphs with vector search.",
            doc_ids="inline-example",
        )
        inserted = 1

    print(f"\n   📦 Total documents inserted: {inserted}")

    # ══════════════════════════════════════════════════════════════
    # CATEGORY 2: Query Modes
    # ══════════════════════════════════════════════════════════════
    print_section("Demo tất cả 5 Query Modes", "🔶 CATEGORY 2: Retrieval / Query Modes")

    test_question = "What is machine learning and how does it relate to artificial intelligence?"

    print(f"\n   ❓ Question: {test_question}\n")

    for mode, info in QUERY_MODE_DESCRIPTIONS.items():
        print(f"   🔍 [{mode.upper()}] {info['name']}")
        print(f"      → {info['vi']}")
        try:
            result = await service.query(test_question, mode=mode)
            preview = result[:200].replace("\n", " ")
            print(f"      📝 {preview}…")
        except Exception as exc:
            print(f"      ❌ Error: {exc}")
        print()

    # ══════════════════════════════════════════════════════════════
    # CATEGORY 3: Storage Backends
    # ══════════════════════════════════════════════════════════════
    print_section("Storage Backends info", "🔷 CATEGORY 3: Storages / Backends")

    if os.path.exists(WORKING_DIR):
        files = sorted(os.listdir(WORKING_DIR))
        print(f"\n   📁 Working dir: {os.path.abspath(WORKING_DIR)}")
        print(f"   📂 Storage files:")
        for f in files:
            size = os.path.getsize(os.path.join(WORKING_DIR, f))
            print(f"      {f:45s} {size:>8,} bytes")

    print("\n   💡 Để dùng Neo4J thay NetworkX:")
    print("      from service.storage_config import get_neo4j_storage")
    print("      config = get_neo4j_storage('neo4j://localhost:7687', 'neo4j', 'password')")

    # ══════════════════════════════════════════════════════════════
    # CATEGORY 5: Knowledge Graph Features
    # ══════════════════════════════════════════════════════════════
    print_section("Knowledge Graph CRUD", "🔷 CATEGORY 5: Graph / Knowledge Graph")

    kg = KnowledgeGraphService(service)

    print("\n   ➕ Creating manual entities…")
    try:
        kg.create_entity("LightRAG", {
            "description": "A simple and fast RAG system combining knowledge graphs with vector search.",
            "entity_type": "technology",
        })
        kg.create_entity("HKUDS", {
            "description": "Hong Kong University - Data Science group that created LightRAG.",
            "entity_type": "organization",
        })
        kg.create_entity("Knowledge Graph", {
            "description": "A graph structure representing entities and their relationships.",
            "entity_type": "concept",
        })
        print("   ✅ Entities created: LightRAG, HKUDS, Knowledge Graph")
    except Exception as exc:
        print(f"   ⚠️  Entity creation: {exc}")

    print("\n   🔗 Creating manual relation…")
    try:
        kg.create_relation("HKUDS", "LightRAG", {
            "description": "HKUDS research group developed and maintains LightRAG.",
            "keywords": "developed created research",
            "weight": 2.0,
        })
        print("   ✅ Relation: HKUDS → LightRAG")
    except Exception as exc:
        print(f"   ⚠️  Relation creation: {exc}")

    stats = kg.get_graph_stats(WORKING_DIR)
    print(f"\n   📊 Graph Stats: {json.dumps(stats, indent=6)}")

    # ══════════════════════════════════════════════════════════════
    # CATEGORY 6: Graph Visualization
    # ══════════════════════════════════════════════════════════════
    print_section("Graph Visualization", "🟣 CATEGORY 6: Graph Visualization")

    G = read_graph(WORKING_DIR)
    if G.number_of_nodes() > 0:
        vis_data = graph_to_visjs(G)
        print(f"\n   📈 Graph loaded:")
        print(f"      Nodes : {len(vis_data['nodes'])}")
        print(f"      Edges : {len(vis_data['edges'])}")
        print(f"      (showing max 300 nodes with size proportional to degree)")
        print(f"\n   🌐 Visualization available at: http://localhost:8000/graph")
        print(f"   📡 JSON API endpoint: http://localhost:8000/api/graph/data")
    else:
        print("   ⚠️  Graph chưa có dữ liệu (insert documents qua API trước)")

    # ── Cleanup ────────────────────────────────────────────────────
    await service.finalize()

    print_section("Demo hoàn tất!", "✅ ALL 6 CATEGORIES DEMONSTRATED")
    print()
    print("   ▶  Để chạy server:  python main.py")
    print("   ▶  API Docs:        http://localhost:8000/docs")
    print("   ▶  Graph UI:        http://localhost:8000/graph")
    print()


if __name__ == "__main__":
    asyncio.run(main())
