"""
main.py — Entry point cho LightRAG Learning Service
=====================================================
Khởi động FastAPI server với uvicorn.

Usage:
    python main.py
    # hoặc với hot-reload (dev mode):
    uvicorn service.server:app --reload --port 8000
"""

import uvicorn
from service.server import app

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8010,
        log_level="info",
    )
