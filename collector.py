#!/usr/bin/env python3
"""Threads 키워드 수집기.

config.json 의 키워드로 Threads 공식 API(keyword_search)를 호출해
data/posts.json 에 누적 저장한다. 표준 라이브러리만 사용.

사용법:
    export THREADS_ACCESS_TOKEN=...   # 장기 액세스 토큰
    python collector.py
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API_BASE = "https://graph.threads.net/v1.0"
FIELDS = "id,text,media_type,media_url,permalink,timestamp,username,shortcode,is_quote_post"

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
DATA_PATH = ROOT / "data" / "posts.json"


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def search(token: str, q: str, search_type: str, limit: int) -> list[dict]:
    params = urllib.parse.urlencode({
        "q": q,
        "search_type": search_type,
        "fields": FIELDS,
        "limit": limit,
        "access_token": token,
    })
    url = f"{API_BASE}/keyword_search?{params}"
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                return json.load(resp).get("data", [])
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503) and attempt < 2:
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f"API 오류 {e.code} (q={q!r}): {body}") from None
    return []


def keep(post: dict, cfg: dict) -> bool:
    text = post.get("text") or ""
    if len(text) < cfg.get("min_text_length", 0):
        return False
    return not any(w in text for w in cfg.get("exclude_words", []))


def merge(archive: dict, results: list[dict], kw: dict, ts: str) -> int:
    """결과를 아카이브에 합치고 새로 추가된 글 수를 반환."""
    by_id = {p["id"]: p for p in archive["posts"]}
    added = 0
    for rank, post in enumerate(results, start=1):
        pid = post.get("id")
        if not pid:
            continue
        entry = by_id.get(pid)
        if entry is None:
            entry = {
                **post,
                "tags": [],
                "keywords": [],
                "first_seen": ts,
                "seen_count": 0,
                "best_rank": rank,
            }
            archive["posts"].append(entry)
            by_id[pid] = entry
            added += 1
        else:
            # 본문 등 최신 값으로 갱신 (수집 메타데이터는 유지)
            entry.update({k: v for k, v in post.items() if v is not None})
            entry["best_rank"] = min(entry.get("best_rank", rank), rank)
        entry["last_seen"] = ts
        entry["seen_count"] = entry.get("seen_count", 0) + 1
        entry["tags"] = sorted(set(entry["tags"]) | set(kw.get("tags", [])))
        entry["keywords"] = sorted(set(entry["keywords"]) | {kw["q"]})
    return added


def build_html(archive: dict) -> None:
    """데이터를 넣은 archive.html 생성 — 내려받아 더블클릭만 하면 열림."""
    template = (ROOT / "index.html").read_text(encoding="utf-8")
    data = json.dumps(archive, ensure_ascii=False).replace("</", "<\\/")
    html = template.replace("/*ARCHIVE_DATA*/", f"window.__ARCHIVE__ = {data};", 1)
    (ROOT / "archive.html").write_text(html, encoding="utf-8")


def main() -> int:
    token = os.environ.get("THREADS_ACCESS_TOKEN")
    if not token:
        print("THREADS_ACCESS_TOKEN 환경변수가 필요합니다.", file=sys.stderr)
        return 1

    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    archive = (json.loads(DATA_PATH.read_text(encoding="utf-8"))
               if DATA_PATH.exists() else {"posts": []})
    ts = now_iso()
    total_added, failures = 0, 0

    for kw in cfg["keywords"]:
        try:
            results = search(token, kw["q"], cfg.get("search_type", "TOP"),
                             cfg.get("per_keyword_limit", 25))
        except RuntimeError as e:
            print(e, file=sys.stderr)
            failures += 1
            continue
        results = [p for p in results if keep(p, cfg)]
        added = merge(archive, results, kw, ts)
        total_added += added
        print(f"[{kw['q']}] {len(results)}건 조회, 신규 {added}건")
        time.sleep(1)

    archive["updated_at"] = ts
    archive["posts"].sort(key=lambda p: p.get("timestamp", ""), reverse=True)
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(archive, ensure_ascii=False, indent=1),
                         encoding="utf-8")
    build_html(archive)
    print(f"완료: 신규 {total_added}건, 전체 {len(archive['posts'])}건")
    return 1 if failures == len(cfg["keywords"]) else 0


if __name__ == "__main__":
    sys.exit(main())
