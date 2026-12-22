"""Refresh only the marked areas of the profile, using public GitHub data."""
from collections import Counter
from pathlib import Path
import json
import re
import subprocess
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
OWNER = "Smutek0814"
FEATURED = {
    1167167753: ("学迹", "Android · iOS", "StudyTrack"),
    1393355794: ("Smutek 博客 / Smutek Blog", "Web", "Smutek_Website"),
}


def api(path, pages=False):
    args = ["gh", "api", path]
    if pages:
        args += ["--paginate", "--slurp"]
    return json.loads(subprocess.check_output(args, timeout=120))


def eligible(repo):
    return (repo["owner"]["login"].lower() == OWNER.lower()
            and repo["visibility"] == "public" and not repo["private"]
            and not repo["fork"] and repo["name"].lower() != OWNER.lower())


def plain(value):
    # Keep descriptions on one line. Never interpret markup, mentions or links.
    value = " ".join((value or "").split())
    return re.sub(r"[^\w\s\u3000-\u303f\uff00-\uffef-]|_",
                  lambda m: f"&#{ord(m[0])};", value)


def projects(repos):
    items = []
    for rid, (label, platform, original) in FEATURED.items():
        if rid not in repos:
            continue
        repo = repos[rid]
        name = repo["name"]
        url = f"https://github.com/{OWNER}/{name}"
        title = f"{label} {plain(name)}" if rid == 1167167753 else f"{label} · {plain(name)}"
        intro = (ROOT / "scripts" / f"{original}.md").read_text(encoding="utf8").strip()
        intro = intro.replace("{repo}", url).replace("{branch}", quote(repo["default_branch"], safe="/"))
        desc = plain(repo["description"])
        items.append(f"### [{title}]({url})　<sub>{platform}　★ {repo['stargazers_count']}</sub>\n\n"
                     + (f"> {desc}\n\n" if desc else "") + intro)
    others = [repo for rid, repo in repos.items() if rid not in FEATURED]
    if others:
        rows = ["### 更多项目 · More projects", "",
                "| 仓库 · Repository | 简介 · Description | 语言 · Language | ★ |",
                "| :--- | :--- | :--- | ---: |"]
        for repo in sorted(others, key=lambda r: r["created_at"], reverse=True):
            name = repo["name"]
            url = f"https://github.com/{OWNER}/{name}"
            rows.append(f"| [{plain(name)}]({url}) | {plain(repo['description']) or '—'} "
                        f"| {plain(repo['language']) or '—'} | {repo['stargazers_count']} |")
        items.append("\n".join(rows))
    return "\n\n".join(items) or "暂无公开项目 · No public projects yet."


def languages(totals):
    total = sum(totals.values())
    if not total:
        return ""
    ranked = sorted(totals.items(), key=lambda item: (-item[1], item[0]))
    summary = []
    for name, size in ranked:
        pct = size * 100 / total
        share = f"{pct:.1f}%" if pct >= 0.1 else "&lt;0.1%"
        summary.append(f"{plain(name)} {share}")
    return ("**语言分布 · Languages**　<sub>按公开原创仓库的代码字节数统计 / By code bytes</sub>\n\n"
            + " · ".join(summary))


def replace(text, key, content):
    start, end = f"<!-- {key}:start -->", f"<!-- {key}:end -->"
    if text.count(start) != 1 or text.count(end) != 1 or text.index(start) > text.index(end):
        raise ValueError(f"Check README markers for {key}")
    return text.split(start)[0] + start + "\n\n" + content + "\n\n" + end + text.split(end)[1]


def main():
    pages = api(f"users/{OWNER}/repos?type=owner&per_page=100&sort=full_name", pages=True)
    public = [repo for page in pages for repo in page]
    if not any(r["full_name"].lower() == f"{OWNER}/{OWNER}".lower() for r in public):
        raise RuntimeError("Profile repository missing from response")
    repos = {r["id"]: r for r in public if eligible(r)}
    totals = Counter()
    for repo in repos.values():
        totals.update(api(f"repos/{repo['full_name']}/languages"))
    current = README.read_text(encoding="utf8")
    result = replace(current, "projects", projects(repos))
    result = replace(result, "languages", languages(totals))
    print(f"{len(repos)} public projects, {len(totals)} languages")
    if current != result:
        README.write_text(result, encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
