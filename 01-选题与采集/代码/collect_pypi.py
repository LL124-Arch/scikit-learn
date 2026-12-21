import argparse
import csv
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor

import requests

PYPI = "https://pypi.org/pypi/{name}/json"
STATS = "https://pypistats.org/api/packages/{name}/recent"
HEADERS = {"User-Agent": "ml-course-project/1.0"}
PY_LANGS = {"Python", "Jupyter Notebook"}


def candidates(row):
    name = row["name"].lower()
    out = [name, name.replace("_", "-"), name.replace("-", "_"),
           name.replace("_", ""), name.replace("-", "")]
    return [c for c in dict.fromkeys(out) if c]


def probe(row):
    if row["language"] not in PY_LANGS:
        return None
    for cand in candidates(row):
        try:
            r = requests.get(PYPI.format(name=cand), headers=HEADERS, timeout=20)
            if r.status_code != 200:
                continue
            info = r.json()["info"]
            urls = " ".join(filter(None, [info.get("home_page") or "",
                                          info.get("download_url") or "",
                                          " ".join((info.get("project_urls") or {}).values())]))
            if row["full_name"].lower() not in urls.lower():
                continue
            releases = r.json().get("releases", {})
            dates = [f[0]["upload_time"] for f in releases.values() if f]
            s = requests.get(STATS.format(name=cand), headers=HEADERS, timeout=20)
            downloads = s.json().get("data", {}).get("last_month", 0) if s.status_code == 200 else 0
            return {
                "full_name": row["full_name"],
                "pypi_package": cand,
                "pypi_downloads_last_month": downloads,
                "pypi_releases": len(releases),
                "pypi_first_release": min(dates) if dates else "",
                "pypi_has_project_url": 1,
            }
        except (requests.RequestException, ValueError, KeyError):
            continue
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", default="data/raw/github_repos.csv")
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args()

    with open(args.repos, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    targets = [r for r in rows if r["language"] in PY_LANGS]
    print(f"待匹配的 Python 类仓库：{len(targets)}")

    results = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i, res in enumerate(pool.map(probe, targets), 1):
            if res:
                results.append(res)
            if i % 50 == 0:
                print(f"{i}/{len(targets)} 命中 {len(results)}")
                time.sleep(2)

    path = os.path.join(args.out, "pypi_packages.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()) if results else
                           ["full_name", "pypi_package"])
        w.writeheader()
        w.writerows(results)
    print(f"PyPI 命中 {len(results)} 条，写入 {path}")


if __name__ == "__main__":
    main()
