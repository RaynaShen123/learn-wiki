#!/usr/bin/env python3
"""学习汇报有新的改本页或知识问答任务时发出唤醒信号，供当前对话处理。"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request

SEEN_EDIT: set[str] = set()
SEEN_ASK: set[str] = set()


def pending_ids(port: int, path: str) -> list[str]:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as res:
        data = json.loads(res.read().decode("utf-8"))
    return [job["id"] for job in data.get("jobs") or []]


def main() -> None:
    parser = argparse.ArgumentParser(description="看守学习汇报待办")
    parser.add_argument("--port", type=int, default=8769)
    args = parser.parse_args()
    while True:
        try:
            fresh_edit = [
                job_id
                for job_id in pending_ids(args.port, "/api/page-edit/pending")
                if job_id not in SEEN_EDIT
            ]
            if fresh_edit:
                SEEN_EDIT.update(fresh_edit)
                print(
                    'AGENT_LOOP_WAKE_pageedit {"prompt":"处理改本页待办：读取 pending 任务，按当前页事实改写，再写回结果。不要写 wiki，不要改 HTML 源文件。"}',
                    flush=True,
                )
            fresh_ask = [
                job_id
                for job_id in pending_ids(args.port, "/api/kb-ask/pending")
                if job_id not in SEEN_ASK
            ]
            if fresh_ask:
                SEEN_ASK.update(fresh_ask)
                print(
                    'AGENT_LOOP_WAKE_kbask {"prompt":"处理知识问答待办：读取 pending 问题，整页查找 wiki 和 raw 里与问题相关的段落，写成与对话相同的完整回答。库里没有再联网，只保留能回答问题的公开来源，标明尚未写入本库，再写回结果。不要写入 wiki。"}',
                    flush=True,
                )
        except Exception:
            pass
        time.sleep(1)


if __name__ == "__main__":
    main()
