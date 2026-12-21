import argparse
import csv
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import requests

REG = "https://registry.npmjs.org/{name}"
DL = "https://api.npmjs.org/downloads/point/last-month/{name}"
HEADERS = {"User-Agent": "ml-course-project/1.0"}
JS_LANGS = {"JavaScript", "TypeScript", "Vue", "HTML"}


def candidates(row):
    name = row["name"].lower()
    out = [name, name.replace("_", "-"), name.replace(".", "-")]
    if name.endswith("-js"):
        out.append(name[:-3])
    if name.endswith(".js"):
        out.append(name[:-3])
    out.append(f'{row["full_name"].split("/")[0].lower()}/{name}')
    return [c for c in dict.fromkeys(out) if c]


def probe(row):
    if row["language"] not in JS_LANGS:
        return None
    for cand in candidates(row):
        try:
            r = requests.get(REG.format(name=cand), headers=HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            meta = r.json()
            repo_field = meta.get("repository") or {}
            repo_url = repo_field.get("url", "") if isinstance(repo_field, dict) else str(repo_field)
            bugs = meta.get("bugs") or {}
            bugs_url = bugs.get("url", "") if isinstance(bugs, dict) else str(bugs)
            extra = " ".join([repo_url, meta.get("homepage") or "", bugs_url])
            if row["full_name"].lower() not in extra.lower():
                continue
            created = meta.get("time", {}).get("created", "")
            d = requests.get(DL.format(name=cand), headers=HEADERS, timeout=20)
            downloads = d.json().get("downloads", 0) if d.status_code == 200 else 0
            return {
                "full_name": row["full_name"],
                "npm_package": cand,
                "npm_downloads_last_month": downloads,
                "npm_versions": len(meta.get("versions", {})),
                "npm_first_publish": created,
                "npm_has_repo_field": 1,
            }
        except (requests.RequestException, ValueError):
            continue
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", default="data/raw/github_repos.csv")
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()

    with open(args.repos, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    targets = [r for r in rows if r["language"] in JS_LANGS]
    print(f"待匹配的 JS/TS 类仓库：{len(targets)}")

    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i, res in enumerate(pool.map(probe, targets), 1):
            if res:
                results.append(res)
            if i % 50 == 0:
                print(f"{i}/{len(targets)} 命中 {len(results)}")
                time.sleep(2)

    path = os.path.join(args.out, "npm_packages.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()) if results else
                           ["full_name", "npm_package"])
        w.writeheader()
        w.writerows(results)
    print(f"npm 命中 {len(results)} 条，写入 {path}")


if __name__ == "__main__":
    main()
