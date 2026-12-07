"""Download the abstracts of the six papers from the arXiv API and cache them.

The arXiv id is read from each gold file's doi_or_url field. If you want to test
other text (e.g. an introduction), put a file called data/abstracts/<arxiv_id>.txt
in place before running; existing files are never overwritten.
"""
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLD = ROOT / "gold"
CACHE = ROOT / "data" / "abstracts"
NS = {"a": "http://www.w3.org/2005/Atom"}


def arxiv_id(url: str) -> str:
    m = re.search(r"(\d{4}\.\d{4,5})", url)
    if not m:
        raise ValueError(f"no arXiv id in {url}")
    return m.group(1)


def fetch(aid: str) -> str:
    api = f"http://export.arxiv.org/api/query?id_list={aid}"
    with urllib.request.urlopen(api, timeout=30) as r:
        root = ET.fromstring(r.read())
    entry = root.find("a:entry", NS)
    title = " ".join(entry.find("a:title", NS).text.split())
    summary = " ".join(entry.find("a:summary", NS).text.split())
    return f"{title}\n\n{summary}"


def get_text(url: str) -> str:
    aid = arxiv_id(url)
    path = CACHE / f"{aid}.txt"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        print(f"fetching {aid} ...")
        path.write_text(fetch(aid), encoding="utf-8")
    return path.read_text(encoding="utf-8")


def load_pairs():
    pairs = []
    for f in sorted(GOLD.glob("*.json")):
        gold = json.loads(f.read_text(encoding="utf-8"))
        pairs.append({
            "gold": gold,
            "text_a": get_text(gold["paper_a"]["doi_or_url"]),
            "text_b": get_text(gold["paper_b"]["doi_or_url"]),
        })
    return pairs


if __name__ == "__main__":
    for p in load_pairs():
        print(p["gold"]["pair_id"], "ok", len(p["text_a"]), len(p["text_b"]))
