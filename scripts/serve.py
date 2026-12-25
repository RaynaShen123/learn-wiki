#!/usr/bin/env python3
"""学习汇报本地服务。

改本页：页面把当前页和自然语言指令交到这里。当前对话里的模型读取待办、改写，再写回。
知识问答：问题交给当前对话模型，按 wiki、raw 整页查找相关段落后写成与对话里相同的完整回答；库里没有再联网。
当前对话没有及时写回时，才退回本地检索稿（同样先库后联网，联网丢掉跑题结果）。
不写 wiki，不改 HTML 源文件。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
import uuid
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kb_ask import answer_kb, gather_kb_context, set_root

LOCK = threading.Lock()
ROOT = Path(".")
JOB_DIR = ROOT / ".page-edit"
KB_DIR = ROOT / ".kb-ask"
PORT = 8769
WAIT_SEC = 8
KB_WAIT_SEC = int(os.environ.get("LEARN_WIKI_KB_WAIT") or 90)


def job_path(folder: Path, job_id: str) -> Path:
    return folder / f"{job_id}.json"


def read_job(folder: Path, job_id: str) -> dict | None:
    path = job_path(folder, job_id)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_job(folder: Path, job: dict) -> None:
    folder.mkdir(exist_ok=True)
    job_path(folder, job["id"]).write_text(json.dumps(job, ensure_ascii=False, indent=2), encoding="utf-8")


def pending(folder: Path) -> list[dict]:
    if not folder.exists():
        return []
    jobs = []
    for path in sorted(folder.glob("*.json")):
        job = json.loads(path.read_text(encoding="utf-8"))
        if job.get("status") == "pending":
            jobs.append(job)
    return jobs


def strip_html(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text or "")
    return re.sub(r"\s+", " ", text).strip()


def local_rewrite(job: dict) -> dict:
    title = job.get("title") or ""
    body = job.get("bodyHtml") or ""
    instruction = job.get("instruction") or ""
    text = strip_html(body)
    sentences = [s.strip() for s in re.split(r"[。！？]", text) if s.strip()]
    cards = "".join(
        f"<div class='card'><h3>{s[:16]}{'…' if len(s) > 16 else ''}</h3><p>{s}。</p></div>"
        for s in sentences[:6]
    )
    new_body = (
        f"<p class='bridge'>按你的要求改过：{instruction}</p>"
        f"<div class='grid2'>{cards}</div>"
        "<p class='src'>这是本地按当前页事实重排的预览，不写回 wiki，也不改 HTML 源文件。</p>"
    )
    if "标题" in instruction:
        m = re.search(r"标题改[成为成]?\s*[「\"']?([^「」\"'\n]+)", instruction)
        if m:
            title = m.group(1).strip()
    return {"title": title, "bodyHtml": new_body, "reply": "本页已按你的要求改过。改动保存在本机，说「恢复本页」可还原。"}


def finish_later(kind: str, job_id: str) -> None:
    time.sleep(WAIT_SEC if kind == "edit" else KB_WAIT_SEC)
    with LOCK:
        folder = JOB_DIR if kind == "edit" else KB_DIR
        job = read_job(folder, job_id)
        if not job or job.get("status") != "pending":
            return
        if kind == "edit":
            result = local_rewrite(job)
            job["status"] = "done"
            job["resultTitle"] = result["title"]
            job["resultBody"] = result["bodyHtml"]
            job["reply"] = result["reply"]
            job["via"] = "local"
        else:
            try:
                draft = answer_kb(job.get("question") or "")
            except Exception as exc:
                draft = {"text": "这次没有写成完整回答。", "sources": [], "web": True, "error": str(exc)}
            job["status"] = "done"
            job["via"] = "local"
            job["result"] = draft
        write_job(folder, job)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, fmt: str, *args) -> None:
        print("[%s] %s" % (self.log_date_time_string(), fmt % args))

    def end_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.end_headers()

    def read_json(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = unquote(urlparse(self.path).path)
        if path == "/api/health":
            self.send_json(200, {"ok": True, "model": "current-session", "port": PORT, "root": str(ROOT)})
            return
        if path == "/api/page-edit/pending":
            self.send_json(200, {"jobs": pending(JOB_DIR)})
            return
        if path == "/api/kb-ask/pending":
            self.send_json(200, {"jobs": pending(KB_DIR)})
            return
        edit = re.fullmatch(r"/api/page-edit/([a-zA-Z0-9\-]+)", path)
        if edit:
            job = read_job(JOB_DIR, edit.group(1))
            if not job:
                self.send_json(404, {"error": "没有这项改页任务"})
                return
            self.send_json(200, {
                "id": job["id"],
                "status": job["status"],
                "title": job.get("resultTitle") or job.get("title"),
                "bodyHtml": job.get("resultBody") or "",
                "reply": job.get("reply") or "",
                "error": job.get("error") or "",
            })
            return
        ask = re.fullmatch(r"/api/kb-ask/([a-zA-Z0-9\-]+)", path)
        if ask:
            job = read_job(KB_DIR, ask.group(1))
            if not job:
                self.send_json(404, {"error": "没有这项问答任务"})
                return
            result = job.get("result") or {}
            self.send_json(200, {
                "id": job["id"],
                "status": job["status"],
                "question": job.get("question") or "",
                "text": result.get("text") or "",
                "sources": result.get("sources") or [],
                "web": bool(result.get("web")),
                "via": job.get("via") or "",
                "error": job.get("error") or "",
                "context": job.get("context") or {},
            })
            return
        super().do_GET()

    def do_POST(self) -> None:
        path = unquote(urlparse(self.path).path)
        if path == "/api/page-edit":
            payload = self.read_json()
            instruction = (payload.get("instruction") or "").strip()
            if not instruction:
                self.send_json(400, {"error": "没有改页指令"})
                return
            job = {
                "id": uuid.uuid4().hex[:12],
                "status": "pending",
                "createdAt": time.time(),
                "slideId": payload.get("slideId") or "",
                "title": payload.get("title") or "",
                "bodyHtml": payload.get("bodyHtml") or "",
                "instruction": instruction,
            }
            with LOCK:
                write_job(JOB_DIR, job)
            threading.Thread(target=finish_later, args=("edit", job["id"]), daemon=True).start()
            self.send_json(200, {"id": job["id"], "status": "pending"})
            return
        if path == "/api/kb-ask":
            payload = self.read_json()
            question = (payload.get("question") or "").strip()
            if not question:
                self.send_json(400, {"error": "没有问题"})
                return
            job = {
                "id": uuid.uuid4().hex[:12],
                "status": "pending",
                "createdAt": time.time(),
                "question": question,
                "slideId": payload.get("slideId") or "",
                "title": payload.get("title") or "",
                "context": {},
            }
            try:
                job["context"] = gather_kb_context(question)
            except Exception as exc:
                job["context"] = {"pages": [], "libraryMiss": True, "webError": str(exc)}
            with LOCK:
                write_job(KB_DIR, job)
            threading.Thread(target=finish_later, args=("ask", job["id"]), daemon=True).start()
            self.send_json(200, {"id": job["id"], "status": "pending"})
            return
        done_edit = re.fullmatch(r"/api/page-edit/([a-zA-Z0-9\-]+)/complete", path)
        if done_edit:
            payload = self.read_json()
            with LOCK:
                job = read_job(JOB_DIR, done_edit.group(1))
                if not job:
                    self.send_json(404, {"error": "没有这项改页任务"})
                    return
                job["status"] = "done"
                job["via"] = "agent"
                job["resultTitle"] = payload.get("title") or job.get("title")
                job["resultBody"] = payload.get("bodyHtml") or ""
                job["reply"] = payload.get("reply") or "本页已按你的要求改过。"
                write_job(JOB_DIR, job)
            self.send_json(200, {"ok": True})
            return
        done_ask = re.fullmatch(r"/api/kb-ask/([a-zA-Z0-9\-]+)/complete", path)
        if done_ask:
            payload = self.read_json()
            with LOCK:
                job = read_job(KB_DIR, done_ask.group(1))
                if not job:
                    self.send_json(404, {"error": "没有这项问答任务"})
                    return
                if payload.get("error"):
                    job["status"] = "error"
                    job["error"] = str(payload.get("error"))
                else:
                    job["status"] = "done"
                    job["via"] = "agent"
                    job["result"] = {
                        "text": payload.get("text") or "",
                        "sources": payload.get("sources") or [],
                        "web": bool(payload.get("web")),
                    }
                write_job(KB_DIR, job)
            self.send_json(200, {"ok": True})
            return
        self.send_json(404, {"error": "未知接口"})


def main() -> None:
    global ROOT, JOB_DIR, KB_DIR, PORT
    parser = argparse.ArgumentParser(description="学习汇报本地服务")
    parser.add_argument("--root", required=True)
    parser.add_argument("--port", type=int, default=8769)
    args = parser.parse_args()
    ROOT = Path(args.root).expanduser().resolve()
    set_root(ROOT)
    JOB_DIR = ROOT / ".page-edit"
    KB_DIR = ROOT / ".kb-ask"
    PORT = args.port
    JOB_DIR.mkdir(exist_ok=True)
    KB_DIR.mkdir(exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"serving {ROOT} at http://127.0.0.1:{PORT}/汇报_学习.html")
    server.serve_forever()


if __name__ == "__main__":
    main()
