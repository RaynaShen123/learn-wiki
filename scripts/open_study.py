#!/usr/bin/env python3
"""一句话打开学习汇报：必要时建库，生成页面，启动本地服务和看守，并打开浏览器。"""

from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL_ROOT / "scripts"
DEFAULT_PORT = 8769
PORT_SPAN = 12


def run_py(script: str, extra: list[str]) -> None:
    cmd = [sys.executable, str(SCRIPTS / script), *extra]
    subprocess.run(cmd, check=True)


def health(port: int) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=1) as res:
            return json.loads(res.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def port_free(port: int) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", port))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def pick_port(root: Path, preferred: int) -> tuple[int, bool]:
    for port in range(preferred, preferred + PORT_SPAN):
        info = health(port)
        if info and info.get("ok"):
            served = Path(str(info.get("root") or "")).expanduser()
            if served == root:
                return port, True
            continue
        if port_free(port):
            return port, False
    raise SystemExit(f"从 {preferred} 起连续 {PORT_SPAN} 个端口都不可用")


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def read_pid(path: Path) -> int:
    if not path.exists():
        return 0
    try:
        return int(path.read_text(encoding="utf-8").strip() or 0)
    except ValueError:
        return 0


def start_detached(args: list[str], log_path: Path, pid_path: Path) -> int:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log = log_path.open("a", encoding="utf-8")
    proc = subprocess.Popen(
        args,
        stdout=log,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    pid_path.write_text(str(proc.pid), encoding="utf-8")
    return proc.pid


def wait_health(port: int, root: Path, timeout: float = 8) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        info = health(port)
        if info and info.get("ok") and Path(str(info.get("root") or "")).expanduser() == root:
            return
        time.sleep(0.2)
    raise SystemExit(f"本地服务没有在 {port} 就绪")


def ensure_library(root: Path, title: str) -> None:
    if (root / "TOPIC.md").exists():
        return
    if not title:
        raise SystemExit(f"还没有知识库：{root}。请带上 --title，或先建库。")
    if root.exists() and any(root.iterdir()):
        raise SystemExit(f"目录非空且不是知识库，停止：{root}")
    run_py("init_topic.py", ["--root", str(root), "--title", title])


def main() -> None:
    parser = argparse.ArgumentParser(description="一句话打开学习汇报")
    parser.add_argument("--root", default="", help="topic 库根目录。省略时，若当前目录有 TOPIC.md 就用当前目录")
    parser.add_argument("--title", default="", help="新建库时的标题")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-open", action="store_true", help="不打开浏览器")
    args = parser.parse_args()

    if args.root:
        root = Path(args.root).expanduser().resolve()
    elif (Path.cwd() / "TOPIC.md").exists():
        root = Path.cwd().resolve()
    else:
        raise SystemExit("请用 --root 指向 topic 库，或在库根目录运行")

    ensure_library(root, args.title.strip())
    port, reused = pick_port(root, args.port)
    run_py("build_qa_index.py", ["--root", str(root)])
    run_py("build_study_deck.py", ["--root", str(root), "--port", str(port)])

    state = root / ".learn-wiki"
    state.mkdir(exist_ok=True)
    if not reused:
        start_detached(
            [sys.executable, str(SCRIPTS / "serve.py"), "--root", str(root), "--port", str(port)],
            state / "serve.log",
            state / "serve.pid",
        )
        wait_health(port, root)
    else:
        wait_health(port, root, timeout=2)

    watch_pid = read_pid(state / "watch.pid")
    if not pid_alive(watch_pid):
        start_detached(
            [sys.executable, str(SCRIPTS / "watch_study.py"), "--port", str(port)],
            state / "watch.log",
            state / "watch.pid",
        )

    url = f"http://127.0.0.1:{port}/汇报_学习.html"
    if not args.no_open:
        webbrowser.open(url)
    print(json.dumps({
        "ok": True,
        "root": str(root),
        "port": port,
        "url": url,
        "reusedServer": reused,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
