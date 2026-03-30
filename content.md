
Các category chính của LightRAG (đúng theo cấu trúc nội dung mà README của dự án chia ra) thường được hiểu như các mảng sau:

1. Core / SDK (Python library)
Tạo LightRAG, cấu hình LLM + embedding, khởi tạo storages, insert tài liệu, query.

2. Retrieval / Query modes (các chế độ truy hồi)
Các mode như: naive, local, global, hybrid, mix… (dùng để quyết định cách kết hợp vector search và knowledge graph khi trả lời).

3. Storages / Backends (các lớp lưu trữ)
Lưu vector store, doc/chunk store, graph store, và các KV/metadata store (tuỳ cấu hình backend).

4. LightRAG Server (Web UI + API)
Chạy như một service để insert/query qua API và thao tác qua Web UI.

5. Graph / Knowledge Graph features
Trích xuất entity/relationship từ tài liệu, lưu thành đồ thị tri thức, và dùng trong truy hồi.

6. Graph Visualization
Trực quan hoá knowledge graph: layout, node query, lọc subgraph