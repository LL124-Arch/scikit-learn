import re
from datetime import datetime, timezone

try:
    import truststore
    truststore.inject_into_ssl()
except ImportError:
    pass

import requests

HEADERS = {"Accept": "application/vnd.github+json", "User-Agent": "ml-course-project/1.0"}
RAW = "https://raw.githubusercontent.com/{full_name}/{branch}/{filename}"


def _clean_readme(text):
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"!\[.*?\]\(.*?\)", " ", text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:4000]


def fetch_readme(full_name, branch):
    for fname in ("README.md", "readme.md", "README.rst", "README"):
        url = RAW.format(full_name=full_name, branch=branch, filename=fname)
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
        except requests.RequestException:
            continue
        if r.status_code == 200:
            return _clean_readme(r.text)
    return ""


def _registry_hit(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        return int(r.status_code == 200)
    except requests.RequestException:
        return 0


def fetch_repo(full_name):
    """按仓库全名在线抓取元数据与 README，构造与训练数据同口径的 18 个字段。"""
    full_name = full_name.strip().strip("/")
    if full_name.count("/") != 1 or not all(full_name.split("/")):
        raise ValueError("仓库全名格式应为 owner/repo，例如 pallets/flask")
    url = f"https://api.github.com/repos/{full_name}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
    except requests.RequestException as e:
        raise ConnectionError(f"网络请求失败：{e}") from e
    if r.status_code == 404:
        raise ValueError(f"仓库 {full_name} 不存在或为私有仓库")
    if r.status_code in (403, 429):
        raise ConnectionError("GitHub 接口访问频率受限（未认证每小时 60 次），请稍后再试")
    if r.status_code != 200:
        raise ConnectionError(f"GitHub 接口返回 {r.status_code}")
    it = r.json()

    lang = it.get("language") or ""
    created = datetime.fromisoformat(it["created_at"].replace("Z", "+00:00"))
    age_days = (datetime.now(timezone.utc) - created).days
    desc = it.get("description") or ""
    readme = fetch_readme(full_name, it.get("default_branch", "main"))
    name_variants = [it["name"], it["name"].lower(), it["name"].lower().replace("-", "")]
    has_npm = has_pypi = 0
    if lang in ("JavaScript", "TypeScript"):
        has_npm = max(_registry_hit(f"https://registry.npmjs.org/{v}") for v in name_variants)
    if lang == "Python":
        has_pypi = max(_registry_hit(f"https://pypi.org/pypi/{v}/json") for v in name_variants)

    row = {
        "full_name": it["full_name"],
        "language": lang,
        "owner_type": it["owner"]["type"],
        "age_days": age_days,
        "size_kb": it["size"],
        "topics_count": len(it.get("topics", [])),
        "desc_len": len(desc),
        "has_license": int((it.get("license") or {}).get("spdx_id", "NOASSERTION") not in ("", "NOASSERTION")),
        "has_wiki": int(it.get("has_wiki", False)),
        "has_pages": int(it.get("has_pages", False)),
        "has_discussions": int(it.get("has_discussions", False)),
        "readme_words": len(readme.split()) if readme else "",
        "readme_has_install": int("install" in readme.lower()),
        "readme_has_badge": readme.count("!["),
        "readme_truncated": int(len(readme) >= 3990),
        "readme_missing": int(len(readme) == 0),
        "description_missing": int(len(desc) == 0),
        "has_npm": has_npm,
        "has_pypi": has_pypi,
        "stargazers_count": it.get("stargazers_count", ""),
    }
    return row
