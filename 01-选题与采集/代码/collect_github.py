import argparse
import csv
import json
import os
import re
import time

import requests

API = "https://api.github.com/search/repositories"
RAW = "https://raw.githubusercontent.com/{full_name}/{branch}/{filename}"

HEADERS = {
    "Accept": "application/vnd.github+json",
    "User-Agent": "ml-course-project/1.0",
}

LANGS = [
    "Python", "JavaScript", "TypeScript", "Java",
    "Go", "Rust", "C++", "Jupyter Notebook",
]

FIELDS = [
    "full_name", "name", "owner_type", "language", "stargazers_count",
    "forks_count", "open_issues_count", "subscribers_count", "size_kb",
    "created_at", "pushed_at", "license", "has_wiki", "has_pages",
    "has_discussions", "archived", "topics", "description",
    "default_branch", "html_url",
]


def fetch_page(lang, sort, page, per_page):
    q = f"language:{lang} pushed:>2025-06-01 stars:>=10 fork:false archived:false"
    params = {"q": q, "sort": sort, "order": "desc",
              "per_page": per_page, "page": page}
    for attempt in range(3):
        try:
            r = requests.get(API, params=params, headers=HEADERS, timeout=30)
        except requests.RequestException as e:
            print(f"  [net] {e}，等待 30s")
            time.sleep(30)
            continue
        if r.status_code == 200:
            return r.json()["items"]
        # 403/429 为未认证访问的频率限制，退避后重试
        wait = 60 if r.status_code in (403, 429) else 15
        print(f"  [{r.status_code}] {lang} {sort} p{page} 等待 {wait}s 后重试")
        time.sleep(wait)
    return []


def flatten(item):
    return {
        "full_name": item["full_name"],
        "name": item["name"],
        "owner_type": item["owner"]["type"],
        "language": item.get("language") or "",
        "stargazers_count": item["stargazers_count"],
        "forks_count": item["forks_count"],
        "open_issues_count": item["open_issues_count"],
        "subscribers_count": item.get("subscribers_count", 0),
        "size_kb": item["size"],
        "created_at": item["created_at"],
        "pushed_at": item["pushed_at"],
        "license": (item.get("license") or {}).get("spdx_id", ""),
        "has_wiki": int(item["has_wiki"]),
        "has_pages": int(item["has_pages"]),
        "has_discussions": int(item.get("has_discussions", False)),
        "archived": int(item["archived"]),
        "topics": "|".join(item.get("topics", [])),
        "description": (item.get("description") or "").replace("\n", " "),
        "default_branch": item["default_branch"],
        "html_url": item["html_url"],
    }


def fetch_readme(full_name, branch):
    for fname in ("README.md", "readme.md", "README.rst", "README"):
        url = RAW.format(full_name=full_name, branch=branch, filename=fname)
        try:
            r = requests.get(url, timeout=20)
            if r.status_code == 200:
                text = r.text
                text = re.sub(r"```.*?```", " ", text, flags=re.S)
                text = re.sub(r"!\[.*?\]\(.*?\)", " ", text)
                text = re.sub(r"<[^>]+>", " ", text)
                text = re.sub(r"\s+", " ", text).strip()
                return text[:4000]
        except requests.RequestException:
            continue
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-lang", type=int, default=150,
                    help="每个语言的目标条数（50 星标序 + 其余按最近更新序）")
    ap.add_argument("--out", default="data/raw")
    ap.add_argument("--skip-readme", action="store_true")
    ap.add_argument("--sleep", type=float, default=12.0)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    rows, seen = [], set()
    per_page = 50
    star_pages = 1
    updated_pages = max(1, (args.per_lang - per_page) // per_page)

    for lang in LANGS:
        for sort, pages in (("stars", star_pages), ("updated", updated_pages)):
            for p in range(1, pages + 1):
                items = fetch_page(lang, sort, p, per_page)
                for it in items:
                    if it["full_name"] in seen:
                        continue
                    seen.add(it["full_name"])
                    rows.append(flatten(it))
                print(f"{lang:16s} sort={sort:8s} page={p} 累计 {len(rows)}", flush=True)
                time.sleep(args.sleep)

    csv_path = os.path.join(args.out, "github_repos.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"元数据已写入 {csv_path}：{len(rows)} 行")

    if args.skip_readme:
        return

    from concurrent.futures import ThreadPoolExecutor
    jsonl_path = os.path.join(args.out, "github_readme.jsonl")
    with ThreadPoolExecutor(max_workers=8) as pool, \
            open(jsonl_path, "w", encoding="utf-8") as f:
        futures = {
            pool.submit(fetch_readme, r["full_name"], r["default_branch"]): r["full_name"]
            for r in rows
        }
        done = 0
        for fut, name in futures.items():
            text = fut.result()
            f.write(json.dumps({"full_name": name, "readme": text},
                               ensure_ascii=False) + "\n")
            done += 1
            if done % 100 == 0:
                print(f"README {done}/{len(rows)}")
    print(f"README 已写入 {jsonl_path}")


if __name__ == "__main__":
    main()
