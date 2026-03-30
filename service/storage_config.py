"""
Category 3: Storages / Backends
=================================
Mô tả và cấu hình các lớp lưu trữ của LightRAG.

LightRAG dùng 4 loại storage:
  1. KV_STORAGE      — cache LLM, text chunks, document metadata
  2. VECTOR_STORAGE  — embedding vectors (entity / relation / chunk)
  3. GRAPH_STORAGE   — entity-relation graph (Knowledge Graph)
  4. DOC_STATUS_STORAGE — trạng thái xử lý mỗi document

Mỗi loại có nhiều implementation để dùng trong các môi trường khác nhau.
"""

import os
from dataclasses import dataclass, field


# ── Thông tin từng backend ────────────────────────────────────────────────────
STORAGE_BACKENDS_INFO: dict[str, dict] = {
    # KV Storage
    "JsonKVStorage": {
        "type": "kv",
        "desc": "JSON file — mặc định, phù hợp development & prototype",
        "production": False,
    },
    "RedisKVStorage": {
        "type": "kv",
        "desc": "Redis in-memory KV — nhanh, phù hợp production",
        "production": True,
    },
    "PGKVStorage": {
        "type": "kv",
        "desc": "PostgreSQL KV — enterprise, bền vững",
        "production": True,
    },
    "MongoKVStorage": {
        "type": "kv",
        "desc": "MongoDB KV — flexible schema, horizontal scale",
        "production": True,
    },
    # Vector Storage
    "NanoVectorDBStorage": {
        "type": "vector",
        "desc": "NanoVectorDB built-in — mặc định, zero-dependency",
        "production": False,
    },
    "FaissVectorDBStorage": {
        "type": "vector",
        "desc": "FAISS — Meta AI, nhanh, phù hợp on-premise",
        "production": True,
    },
    "MilvusVectorDBStorage": {
        "type": "vector",
        "desc": "Milvus — distributed vector DB, enterprise scale",
        "production": True,
    },
    "QdrantVectorDBStorage": {
        "type": "vector",
        "desc": "Qdrant — modern vector DB, payload filtering",
        "production": True,
    },
    "PGVectorStorage": {
        "type": "vector",
        "desc": "PostgreSQL + pgvector extension",
        "production": True,
    },
    # Graph Storage
    "NetworkXStorage": {
        "type": "graph",
        "desc": "NetworkX in-memory graph — mặc định, lưu file GraphML",
        "production": False,
    },
    "Neo4JStorage": {
        "type": "graph",
        "desc": "Neo4J graph DB — hiệu suất cao nhất, production recommended",
        "production": True,
    },
    "PGGraphStorage": {
        "type": "graph",
        "desc": "PostgreSQL + Apache AGE — graph trong SQL",
        "production": True,
    },
    # Doc Status Storage
    "JsonDocStatusStorage": {
        "type": "doc_status",
        "desc": "JSON file tracking — mặc định",
        "production": False,
    },
    "PGDocStatusStorage": {
        "type": "doc_status",
        "desc": "PostgreSQL doc status tracking",
        "production": True,
    },
}


# ── Storage config presets ────────────────────────────────────────────────────
@dataclass
class StorageConfig:
    """Cấu hình đầy đủ 4 loại storage cho LightRAG."""

    kv_storage: str = "JsonKVStorage"
    vector_storage: str = "NanoVectorDBStorage"
    graph_storage: str = "NetworkXStorage"
    doc_status_storage: str = "JsonDocStatusStorage"
    vector_db_kwargs: dict = field(
        default_factory=lambda: {"cosine_better_than_threshold": 0.2}
    )


def get_default_storage() -> StorageConfig:
    """
    Default storage (dev/learning):
      JSON files + NanoVectorDB + NetworkX
      Không cần cài thêm gì, lưu tất cả vào ./data/storage/
    """
    return StorageConfig()


def get_neo4j_storage(
    uri: str = "neo4j://localhost:7687",
    username: str = "neo4j",
    password: str = "password",
) -> StorageConfig:
    """
    Production graph storage với Neo4J.
    Chạy Neo4J qua Docker:
      docker run -p 7687:7687 -p 7474:7474 --env NEO4J_AUTH=neo4j/password neo4j
    """
    os.environ["NEO4J_URI"] = uri
    os.environ["NEO4J_USERNAME"] = username
    os.environ["NEO4J_PASSWORD"] = password
    return StorageConfig(
        graph_storage="Neo4JStorage",
    )


def get_postgresql_storage(connection_string: str) -> StorageConfig:
    """
    Full PostgreSQL stack (KV + Vector via pgvector + Graph via AGE + DocStatus).
    Cần PostgreSQL ≥ 16.6 với pgvector và Apache AGE extensions.
    """
    os.environ["POSTGRES_CONNECTION"] = connection_string
    return StorageConfig(
        kv_storage="PGKVStorage",
        vector_storage="PGVectorStorage",
        graph_storage="PGGraphStorage",
        doc_status_storage="PGDocStatusStorage",
    )


def get_milvus_storage(
    uri: str = "http://localhost:19530",
    db_name: str = "lightrag",
) -> StorageConfig:
    """
    Milvus vector storage — scalable cho production với large datasets.
    """
    os.environ["MILVUS_URI"] = uri
    os.environ["MILVUS_DB_NAME"] = db_name
    return StorageConfig(
        vector_storage="MilvusVectorDBStorage",
        vector_db_kwargs={
            "milvus_uri": uri,
            "milvus_db_name": db_name,
            "cosine_better_than_threshold": 0.2,
        },
    )


def build_lightrag_storage_kwargs(config: StorageConfig) -> dict:
    """Convert StorageConfig thành kwargs dict để pass vào LightRAG constructor."""
    return {
        "kv_storage": config.kv_storage,
        "vector_storage": config.vector_storage,
        "graph_storage": config.graph_storage,
        "doc_status_storage": config.doc_status_storage,
        "vector_db_storage_cls_kwargs": config.vector_db_kwargs,
    }
