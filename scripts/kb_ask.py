#!/usr/bin/env python3
"""学习汇报知识问答：先查当前库，没有直接依据再联网。不绑定某个 topic。"""

from __future__ import annotations

import html as html_lib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(".")
UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)
ASK_STOP = {
    "什么", "怎么", "如何", "哪些", "是否", "请问", "一下", "这个", "那个", "以及",
    "还有", "我们", "现在", "知识", "知识库", "区别", "分别", "为什么", "多少",
    "是不是", "可以", "一个", "一种", "进行", "相关", "问题", "回答", "是什么",
    "什么是", "指什么", "有哪些", "怎样", "怎么样",
}


def set_root(root: Path) -> None:
    global ROOT
    ROOT = Path(root).expanduser().resolve()


def fetch_url(url: str, timeout: int = 10) -> bytes:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": UA, "Accept": "application/json,text/html;q=0.9,*/*;q=0.8"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.read()


def clean_text(text: str) -> str:
    text = html_lib.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    return re.sub(r"\s+", " ", text).strip()


def strip_md(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    text = text.replace("**", "").replace("__", "")
    text = re.sub(r"^#+\s+", "", text, flags=re.M)
    return re.sub(r"\s+", " ", text).strip()


def ask_terms(question: str) -> list[str]:
    latin = re.findall(r"[A-Za-z0-9][A-Za-z0-9.+\-]{1,}", question)
    out: list[str] = []
    for tok in latin:
        if tok.lower() in ASK_STOP:
            continue
        if tok not in out:
            out.append(tok)
    hans = "".join(re.findall(r"[\u4e00-\u9fff]", question))
    for n in (4, 3, 2):
        for i in range(0, max(0, len(hans) - n + 1)):
            gram = hans[i : i + n]
            if gram in ASK_STOP or gram in out:
                continue
            out.append(gram)
            if len(out) >= 12:
                return out
    return out


def distinctive_terms(question: str) -> list[str]:
    text = question
    for stop in sorted(ASK_STOP, key=len, reverse=True):
        text = text.replace(stop, " ")
    text = re.sub(r"[和与及的在是有对]", " ", text)
    latin = [term for term in ask_terms(question) if re.search(r"[A-Za-z0-9]", term)]
    hans = [
        chunk
        for chunk in re.findall(r"[\u4e00-\u9fff]{2,}", text)
        if chunk not in ASK_STOP
    ]
    out: list[str] = []
    for term in latin + hans:
        if term not in out:
            out.append(term)
    return out[:8]


def library_files() -> list[Path]:
    files: list[Path] = []
    wiki = ROOT / "wiki"
    if wiki.exists():
        files.extend(sorted(wiki.rglob("*.md")))
    raw = ROOT / "raw"
    if raw.exists():
        for path in sorted(raw.rglob("*")):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix in {".md", ".txt"}:
                files.append(path)
            elif suffix in {".html", ".htm"} and not path.with_suffix(".txt").exists():
                files.append(path)
    for name in ("index.md", "TOPIC.md"):
        path = ROOT / name
        if path.exists():
            files.append(path)
    return files


def page_title(path: Path, text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return path.stem


def wiki_paragraphs(rel: str) -> list[str]:
    path = ROOT / rel
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="ignore")
    if path.suffix.lower() in {".html", ".htm"}:
        text = clean_text(text)
    paras: list[str] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith("|"):
            continue
        if line.startswith(("- 类型", "- 更新", "- 来源", "- 相关")):
            continue
        if line.startswith(("- ", "* ")):
            item = strip_md(line[2:])
            if len(item) >= 8:
                paras.append(item)
            continue
        chunk = strip_md(line)
        if len(chunk) >= 12:
            paras.append(chunk)
    return paras


def snippet_around(text: str, term: str, width: int = 220) -> str:
    lower = text.lower()
    key = term.lower()
    idx = lower.find(key)
    if idx < 0:
        return ""
    left = max(0, idx - width // 3)
    right = min(len(text), idx + width)
    return clean_text(text[left:right])


def concept_hits(question: str) -> list[dict]:
    hits: list[dict] = []
    folder = ROOT / "wiki" / "concepts"
    if not folder.exists():
        return hits
    for path in folder.glob("*.md"):
        if path.stem and path.stem in question:
            rel = path.relative_to(ROOT).as_posix()
            paras = wiki_paragraphs(rel)
            if paras:
                hits.append({"path": rel, "title": path.stem, "paras": paras})
    hits.sort(key=lambda item: len(item["title"]), reverse=True)
    return hits


def collect_library_pages(question: str) -> list[dict]:
    named = concept_hits(question)
    listing = bool(re.search(r"分别|哪些|几种", question))
    if named and re.search(r"是什么|什么是|定义|指什么", question) and not listing:
        return named[:1]
    terms = ask_terms(question)
    keys: list[str] = []
    for item in list(terms) + [item["title"] for item in named]:
        if item and item not in keys:
            keys.append(item)
    ranked: list[tuple] = []
    for path in library_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if path.suffix.lower() in {".html", ".htm"}:
            text = clean_text(text)
        blob = text.lower()
        hits = [key for key in keys if key.lower() in blob]
        rel = path.relative_to(ROOT).as_posix()
        title = page_title(path, text)
        title_hit = path.stem in question or title in question
        if not hits and not title_hit:
            continue
        if rel in {"wiki/overview.md", "index.md"} and "总览" not in question and "知识库" not in question:
            continue
        score = len(hits) * 3
        if rel.startswith("wiki/concepts/"):
            score += 8
        if title_hit:
            score += 40
        elif any(key in path.stem or key in title for key in keys):
            score += 6
        paras = wiki_paragraphs(rel)[:3]
        if not paras:
            snippets = []
            for term in hits[:3]:
                piece = snippet_around(text, term)
                if piece and piece not in snippets:
                    snippets.append(piece)
            paras = snippets
        if paras:
            ranked.append((score, rel, title, paras))
    ranked.sort(key=lambda item: item[0], reverse=True)
    pages = [
        {"path": rel, "title": title, "paras": paras}
        for _, rel, title, paras in ranked[:6]
    ]
    if named:
        seen = {item["path"] for item in named}
        pages = named + [item for item in pages if item["path"] not in seen]
    return pages[:6]


def library_covers(question: str, pages: list[dict]) -> bool:
    if not pages:
        return False
    if any((page.get("title") or "") in question for page in pages):
        latin = [term for term in distinctive_terms(question) if re.search(r"[A-Za-z0-9]", term)]
        if not latin:
            return True
    blob = " ".join(
        (page.get("title") or "") + " " + " ".join(page.get("paras") or [])
        for page in pages
    )
    low = blob.lower()
    latin = [term for term in distinctive_terms(question) if re.search(r"[A-Za-z0-9]", term)]
    if latin and not any(term.lower() in low for term in latin):
        return False
    hans = [term for term in distinctive_terms(question) if not re.search(r"[A-Za-z0-9]", term)]
    long_hans = [term for term in hans if len(term) >= 4]
    if long_hans and not any(term in blob for term in long_hans):
        if not any(term in blob for term in hans):
            return False
    return True


def search_library(question: str) -> dict | None:
    terms = ask_terms(question)
    if not terms:
        return None
    ranked = []
    for path in library_files():
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if path.suffix.lower() in {".html", ".htm"}:
            text = clean_text(text)
        blob = text.lower()
        hits = [term for term in terms if term.lower() in blob]
        if not hits:
            continue
        snippets = []
        for term in hits:
            piece = snippet_around(text, term)
            if piece and piece not in snippets:
                snippets.append(piece)
        if not snippets:
            continue
        score = len(hits) * 4 + sum(2 for term in hits if term.lower() in path.name.lower())
        ranked.append((score, path, snippets[:2]))
    if not ranked:
        return None
    ranked.sort(key=lambda item: item[0], reverse=True)
    lines = ["按库内资料，可以这样回答："]
    sources = []
    for _, path, snippets in ranked[:2]:
        rel = path.relative_to(ROOT).as_posix()
        title = path.stem
        lines.append(title + "：" + "；".join(snippets))
        sources.append({"title": title, "path": rel, "url": ""})
    return {"text": "\n".join(lines), "sources": sources, "web": False}


def invert_abstract(index: dict | None) -> str:
    if not index:
        return ""
    positions = [pos for pos_list in index.values() for pos in pos_list]
    if not positions:
        return ""
    size = max(positions) + 1
    words = [""] * size
    for word, pos_list in index.items():
        for pos in pos_list:
            if 0 <= pos < size:
                words[pos] = word
    return " ".join(w for w in words if w)


def pubmed_ids(term: str) -> list[str]:
    q = urllib.parse.quote(term)
    raw = json.loads(
        fetch_url(
            f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&retmode=json&retmax=5&term={q}"
        )
    )
    return raw.get("esearchresult", {}).get("idlist") or []


def search_pubmed(query: str) -> list[dict]:
    ids = pubmed_ids(query)
    if not ids:
        return []
    summary = json.loads(
        fetch_url(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&retmode=json&id="
            + ",".join(ids)
        )
    )
    abstract = fetch_url(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&rettype=abstract&retmode=text&id="
        + ",".join(ids[:3])
    ).decode("utf-8", "replace")
    abstract = clean_text(abstract)
    hits = []
    for pmid in ids:
        rec = (summary.get("result") or {}).get(pmid) or {}
        hits.append(
            {
                "title": rec.get("title") or f"PubMed {pmid}",
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                "snippet": f"{rec.get('source') or ''} {rec.get('pubdate') or ''}".strip(),
                "kind": "PubMed",
            }
        )
    if hits and abstract:
        hits[0]["snippet"] = abstract[:480]
        if len(hits) > 1:
            hits[1]["snippet"] = abstract[480:900] or hits[1]["snippet"]
    return hits


def search_openalex(query: str) -> list[dict]:
    url = "https://api.openalex.org/works?search=" + urllib.parse.quote(query) + "&per-page=3"
    data = json.loads(fetch_url(url))
    hits = []
    for work in data.get("results") or []:
        abstract = invert_abstract(work.get("abstract_inverted_index"))
        hits.append(
            {
                "title": work.get("display_name") or "OpenAlex 文献",
                "url": work.get("doi") or work.get("id") or "",
                "snippet": (abstract or "")[:360],
                "kind": "OpenAlex",
            }
        )
    return hits


def search_europepmc(query: str) -> list[dict]:
    terms = [term.strip('"') for term in re.findall(r'"[^"]+"|[A-Za-z0-9][A-Za-z0-9.+\-]{1,}', query)]
    terms = [term for term in terms if term.lower() not in {"and"}]
    q = " AND ".join(terms) if terms else query
    url = (
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query="
        + urllib.parse.quote(q)
        + "&format=json&pageSize=4&resultType=core"
    )
    data = json.loads(fetch_url(url, timeout=12))
    hits = []
    for rec in (data.get("resultList") or {}).get("result") or []:
        title = rec.get("title") or "Europe PMC 文献"
        abstract = rec.get("abstractText") or ""
        pmid = rec.get("pmid")
        link = (
            f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            if pmid
            else (rec.get("doi") and f"https://doi.org/{rec.get('doi')}" or "")
        )
        hits.append(
            {
                "title": clean_text(title),
                "url": link,
                "snippet": clean_text(abstract)[:420],
                "kind": "Europe PMC",
            }
        )
    return hits


def search_bing(query: str) -> list[dict]:
    url = "https://www.bing.com/search?q=" + urllib.parse.quote(query)
    page = fetch_url(url).decode("utf-8", "replace")
    hits = []
    for part in page.split('class="b_algo"')[1:6]:
        title = re.search(r'<h2[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', part, re.S)
        snippet = re.search(r"<p[^>]*>(.*?)</p>", part, re.S)
        if not title:
            continue
        href = title.group(1)
        if "bing.com" in href or href.startswith("/"):
            continue
        hits.append(
            {
                "title": clean_text(title.group(2)) or href,
                "url": href,
                "snippet": clean_text(snippet.group(1) if snippet else "")[:280],
                "kind": "网页",
            }
        )
    return hits


def web_queries(question: str) -> list[str]:
    queries = [question.strip()]
    terms = distinctive_terms(question)
    latin = [term for term in terms if re.search(r"[A-Za-z0-9]", term)]
    hans = [term for term in terms if not re.search(r"[A-Za-z0-9]", term)]
    extra = " ".join((latin + hans)[:6]).strip()
    if extra and extra not in queries:
        queries.append(extra)
    return queries


def hit_relevant(hit: dict, question: str) -> bool:
    blob = f"{hit.get('title') or ''} {hit.get('snippet') or ''}"
    low = blob.lower()
    terms = distinctive_terms(question)
    if not terms:
        return bool(hit.get("title") or hit.get("snippet"))
    hans = [term for term in terms if not re.search(r"[A-Za-z0-9]", term)]
    latin = [term for term in terms if re.search(r"[A-Za-z0-9]", term)]
    if hans and not any(term in blob for term in hans):
        return False
    if latin and not any(term.lower() in low for term in latin):
        return bool(hans)
    return True


def collect_web_hits(question: str) -> tuple[list[dict], str]:
    hits: list[dict] = []
    errors = []
    searchers = (
        ("Bing", search_bing),
        ("OpenAlex", search_openalex),
        ("PubMed", search_pubmed),
        ("Europe PMC", search_europepmc),
    )
    for query in web_queries(question):
        for name, fn in searchers:
            try:
                hits.extend(fn(query))
            except Exception as exc:
                errors.append(f"{name}: {exc}")
        if len(hits) >= 6:
            break
    seen = set()
    uniq = []
    for hit in hits:
        key = (hit.get("url") or hit.get("title") or "").lower()
        if not key or key in seen:
            continue
        seen.add(key)
        uniq.append(hit)
    useful = [h for h in uniq if hit_relevant(h, question) and (h.get("snippet") or h.get("title"))]
    return useful[:4], "；".join(errors)


def web_source_rows(hits: list[dict]) -> list[dict]:
    rows = []
    for hit in hits:
        rows.append(
            {
                "title": f"{hit.get('kind') or '网页'} · {(hit.get('title') or '')[:40]}",
                "url": hit.get("url") or "",
                "path": "",
            }
        )
    return rows


def format_web_line(hit: dict) -> str:
    title = (hit.get("title") or "").strip().rstrip("。.")
    kind = hit.get("kind") or "公开资料"
    snippet = (hit.get("snippet") or "").strip()
    if not title:
        return ""
    line = f"{kind}《{title}》。"
    if snippet:
        line += snippet[:220]
        if not line.endswith(("。", ".", "…")):
            line += "。"
    line += "这条是公开检索线索，尚未写入本库。"
    return line


def first_complete(text: str, limit: int = 280) -> str:
    text = (text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    for sep in ("。", "；", ". "):
        idx = cut.rfind(sep)
        if idx >= 80:
            return cut[: idx + len(sep)].strip()
    return cut.rstrip("，,;； ") + "…"


def best_page_para(page: dict, question: str) -> str:
    paras = page.get("paras") or []
    if not paras:
        return ""
    keys = [term for term in ask_terms(question) if term not in ASK_STOP]
    scored = []
    for para in paras:
        score = sum(2 for key in keys if key and key in para)
        scored.append((score, para))
    scored.sort(key=lambda item: item[0], reverse=True)
    chosen = scored[0][1] if scored and scored[0][0] else paras[0]
    return first_complete(chosen, 360)


def compose_answer(question: str, pages: list[dict], web_hits: list[dict]) -> dict:
    lines: list[str] = []
    sources: list[dict] = []
    if pages:
        listing = bool(re.search(r"分别|哪些|几种", question))
        definition = bool(re.search(r"是什么|什么是|定义|指什么", question)) and not listing
        chosen = pages[:1] if definition else pages[:3]
        if definition and chosen:
            lead = first_complete((chosen[0].get("paras") or [""])[0], 360)
            extra = chosen[0]["paras"][1] if len(chosen[0].get("paras") or []) > 1 else ""
            if lead:
                lines.append(lead)
            if extra:
                lines.append(first_complete(extra, 280))
            sources.append({"title": chosen[0]["title"], "path": chosen[0]["path"], "url": ""})
        else:
            lines.append("按库内资料，可以这样回答：")
            for page in chosen:
                lead = best_page_para(page, question)
                lines.append(page["title"] + "：" + lead)
                sources.append({"title": page["title"], "path": page["path"], "url": ""})
    if web_hits:
        if pages:
            lines.append("联网补充：公开检索还给出这些线索，尚未写入本库。")
        else:
            lines.append("库里没有直接依据。下面是公开检索到的线索，尚未写入本库。")
        for hit in web_hits[:3]:
            bit = format_web_line(hit)
            if bit:
                lines.append(bit)
        sources.extend(web_source_rows(web_hits[:3]))
    if not lines:
        return {
            "text": "库里没有直接依据。联网查询也没有拿到能直接回答的公开资料。",
            "sources": [],
            "web": True,
        }
    if pages and web_hits:
        lines.append("库内页负责已归档的判断和例子；联网条目只作补充，不自动写进知识库。")
    return {"text": "\n".join(lines), "sources": sources[:8], "web": bool(web_hits)}


def gather_kb_context(question: str) -> dict:
    pages = collect_library_pages(question)
    packed = []
    for page in pages[:6]:
        packed.append(
            {
                "title": page.get("title") or "",
                "path": page.get("path") or "",
                "paras": (page.get("paras") or [])[:4],
            }
        )
    miss = not library_covers(question, pages)
    return {
        "pages": packed,
        "libraryMiss": miss,
        "instruction": "先读库内页和 raw。库里没有直接依据时再联网。联网结果标明尚未写入本库。不要写入 wiki。回答写清依据来自哪一页或哪一条公开来源。",
    }


def answer_kb(question: str) -> dict:
    pages = collect_library_pages(question)
    if library_covers(question, pages):
        return compose_answer(question, pages, [])
    web_hits, web_error = collect_web_hits(question)
    if pages or web_hits:
        ans = compose_answer(question, pages, web_hits)
        if web_error and not web_hits:
            ans["error"] = web_error
        return ans
    local = search_library(question)
    if local:
        return local
    return {
        "text": "库里没有直接依据。联网查询也没有拿到能直接回答的公开资料。",
        "sources": [],
        "web": True,
        "error": web_error,
    }


if __name__ == "__main__":
    import argparse
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from kb_common import add_root_arg, resolve_root

    parser = argparse.ArgumentParser(description="按当前库回答问题，库中没有再联网")
    add_root_arg(parser)
    parser.add_argument("--question", required=True)
    args = parser.parse_args()
    set_root(resolve_root(args.root))
    print(json.dumps(answer_kb(args.question), ensure_ascii=False, indent=2))
