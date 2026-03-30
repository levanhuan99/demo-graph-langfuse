#!/usr/bin/env python3
"""
insert_docs.py — Gọi API POST /api/documents/insert cho tất cả .txt trong sample_docs
Chạy khi server đang chạy:  python insert_docs.py
"""
import asyncio
import httpx
import os

BASE     = "http://localhost:8010"
DOCS_DIR = "data/sample_docs"

async def insert_file(client: httpx.AsyncClient, fname: str) -> None:
    fpath  = os.path.join(DOCS_DIR, fname)
    doc_id = fname.replace(".txt", "")
    text   = open(fpath, encoding="utf-8").read()

    print(f"📥  [{doc_id}]  ({len(text):,} chars) — sending to API...")
    try:
        resp = await client.post(
            f"{BASE}/api/documents/insert",
            json={"text": text, "doc_ids": doc_id, "file_paths": fpath},
            timeout=600,          # 10 phút — LLM cần thời gian extract entities
        )
        resp.raise_for_status()
        print(f"    ✅  {resp.json().get('message', resp.text)}")
    except httpx.ReadTimeout:
        print(f"    ⏳  Timeout — LLM vẫn đang xử lý, kiểm tra /tmp/server.log")
    except Exception as exc:
        print(f"    ❌  {exc}")

async def main() -> None:
    # Kiểm tra server
    async with httpx.AsyncClient() as client:
        try:
            h = await client.get(f"{BASE}/health", timeout=5)
            print(f"✅  Server ready: {h.json()}\n")
        except Exception:
            print("❌  Server chưa chạy — hãy chạy: python main.py")
            return

        files = sorted(f for f in os.listdir(DOCS_DIR) if f.endswith(".txt"))
        print(f"📂  {len(files)} files sẽ được insert:\n")

        for fname in files:
            await insert_file(client, fname)

    print("\n🎉  Xong! Xem knowledge graph tại: http://localhost:8010/graph")

if __name__ == "__main__":
    asyncio.run(main())
