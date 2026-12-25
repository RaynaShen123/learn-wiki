#!/usr/bin/env python3
"""列出或提交学习汇报里的知识问答任务。完整回答由当前对话模型完成。"""

from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path


def get(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + path, timeout=5) as res:
        return json.loads(res.read().decode("utf-8"))


def post(base: str, path: str, payload: dict) -> dict:
    req = urllib.request.Request(
        base + path,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as res:
        return json.loads(res.read().decode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser(description="处理学习汇报知识问答待办")
    parser.add_argument("--port", type=int, default=8769)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--complete")
    parser.add_argument("--text")
    parser.add_argument("--text-file")
    parser.add_argument("--sources-file")
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--error")
    args = parser.parse_args()
    base = f"http://127.0.0.1:{args.port}"
    if args.list:
        data = get(base, "/api/kb-ask/pending")
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    if args.complete:
        payload: dict = {}
        if args.error:
            payload["error"] = args.error
        else:
            text = Path(args.text_file).read_text(encoding="utf-8") if args.text_file else (args.text or "")
            sources = json.loads(Path(args.sources_file).read_text(encoding="utf-8")) if args.sources_file else []
            payload["text"] = text
            payload["sources"] = sources
            payload["web"] = bool(args.web)
        print(json.dumps(post(base, f"/api/kb-ask/{args.complete}/complete", payload), ensure_ascii=False))
        return
    parser.error("用 --list 或 --complete")


if __name__ == "__main__":
    main()
