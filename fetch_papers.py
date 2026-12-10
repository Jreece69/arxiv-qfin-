#!/usr/bin/env python3
"""Collect every quantitative finance (q-fin) paper arXiv publishes.

  python fetch_papers.py daily                         # today's announcement (run once a weekday)
  python fetch_papers.py backfill 2026-12-01 2026-12-09  # fill a date range from the arXiv API

Output:
  data/papers.jsonl        one line per paper, never duplicated (the master list)
  data/daily/YYYY-MM-DD.md that day's papers with full abstracts, for reading

"daily" reads arXiv's own announcement feed, which is the exact list arXiv
publishes each weekday: new q-fin papers, plus papers from other fields
cross-listed to q-fin. Revisions of older papers are recorded separately.
"backfill" uses the arXiv search API by submission date, for days the daily
run missed. No third-party packages.
"""
import json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
MASTER = os.path.join(DATA, "papers.jsonl")
DAILY = os.path.join(DATA, "daily")
RSS_URL = "https://rss.arxiv.org/rss/q-fin"
API_URL = "https://export.arxiv.org/api/query"
UA = {"User-Agent": "qfin-paper-collector/1.0"}
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom",
      "dc": "http://purl.org/dc/elements/1.1/", "os": "http://a9.com/-/spec/opensearch/1.1/"}
SUBCATS = {"q-fin.CP": "Computational Finance", "q-fin.EC": "Economics", "q-fin.GN": "General Finance",
           "q-fin.MF": "Mathematical Finance", "q-fin.PM": "Portfolio Management",
           "q-fin.PR": "Pricing of Securities", "q-fin.RM": "Risk Management",
           "q-fin.ST": "Statistical Finance", "q-fin.TR": "Trading and Market Microstructure"}


def get(url, tries=4):
    for n in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except Exception as e:  # arXiv asks for patience; back off and retry
            if n == tries - 1:
                raise
            print(f"  retry after error: {e}", file=sys.stderr)
            time.sleep(10 * (n + 1))


def clean(s):
    return re.sub(r"\s+", " ", (s or "")).strip()


def load_master():
    papers = {}
    if os.path.exists(MASTER):
        with open(MASTER, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    p = json.loads(line)
                    papers[p["id"]] = p
    return papers


def save_master(papers):
    os.makedirs(DATA, exist_ok=True)
    tmp = MASTER + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        for p in sorted(papers.values(), key=lambda p: (p["announced"], p["id"])):
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    os.replace(tmp, MASTER)


# ---------- daily announcement feed ----------
def parse_rss(xml_bytes):
    root = ET.fromstring(xml_bytes)
    chan = root.find("channel")
    pub = chan.findtext("pubDate")
    announced = parsedate_to_datetime(pub).date().isoformat() if pub else date.today().isoformat()
    out = []
    for it in chan.findall("item"):
        desc = it.findtext("description") or ""
        m = re.match(r"\s*arXiv:(\S+?)(v\d+)?\s+Announce Type:\s*(\S+)\s*Abstract:\s*(.*)", desc, re.S)
        if not m:
            continue
        cats = [c.text for c in it.findall("category") if c.text]
        out.append({
            "id": m.group(1),
            "title": clean(it.findtext("title")),
            "authors": clean(it.findtext("dc:creator", namespaces=NS)),
            "abstract": clean(m.group(4)),
            "categories": cats,
            "primary_category": cats[0] if cats else "",
            "announce_type": it.findtext("arxiv:announce_type", namespaces=NS) or m.group(3),
            "url": f"https://arxiv.org/abs/{m.group(1)}",
            "pdf": f"https://arxiv.org/pdf/{m.group(1)}",
            "announced": announced,
        })
    return announced, out


# ---------- search API, for backfilling missed days ----------
def api_range(day):
    d = day.strftime("%Y%m%d")
    q = f"cat:q-fin.* AND submittedDate:[{d}0000 TO {d}2359]"
    start, out = 0, []
    while True:
        url = API_URL + "?" + urllib.parse.urlencode({"search_query": q, "start": start, "max_results": 200,
                                                      "sortBy": "submittedDate", "sortOrder": "ascending"})
        for attempt in range(5):
            root = ET.fromstring(get(url))
            total = int(root.findtext("os:totalResults", "0", NS))
            entries = root.findall("atom:entry", NS)
            if entries or start >= total:
                break
            print(f"  {day}: empty page at {start}/{total}, retrying", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
        else:
            raise RuntimeError(f"{day}: arXiv kept returning empty pages at {start} of {total}")
        for e in entries:
            aid = re.sub(r"v\d+$", "", e.findtext("atom:id", "", NS).rsplit("/abs/", 1)[-1])
            cats = [c.get("term") for c in e.findall("atom:category", NS)]
            prim = e.find("arxiv:primary_category", NS)
            primary = prim.get("term") if prim is not None else (cats[0] if cats else "")
            out.append({
                "id": aid,
                "title": clean(e.findtext("atom:title", "", NS)),
                "authors": ", ".join(clean(a.findtext("atom:name", "", NS)) for a in e.findall("atom:author", NS)),
                "abstract": clean(e.findtext("atom:summary", "", NS)),
                "categories": cats,
                "primary_category": primary,
                "announce_type": "new" if primary.startswith("q-fin") else "cross",
                "url": f"https://arxiv.org/abs/{aid}",
                "pdf": f"https://arxiv.org/pdf/{aid}",
                "announced": day.isoformat(),  # submission date when backfilled
            })
        start += len(entries)
        time.sleep(3)  # arXiv's requested rate limit
        if not entries or start >= total:
            return out


# ---------- writing ----------
def merge(papers, incoming):
    added = []
    for p in incoming:
        old = papers.get(p["id"])
        if p["announce_type"].startswith("replace"):
            if old:  # a revision of a paper we already hold: note it, keep the original date
                old.setdefault("revised", [])
                if p["announced"] not in old["revised"]:
                    old["revised"].append(p["announced"])
                continue
        if old:
            continue
        papers[p["id"]] = p
        added.append(p)
    return added


def write_day(day, papers, revised=()):
    """Rebuild a day's page from every paper in the master list filed on that day."""
    os.makedirs(DAILY, exist_ok=True)
    fresh = [p for p in papers.values() if p["announced"] == day]
    revised = list(revised)
    lines = [f"# q-fin papers, {day}", "",
             f"{len(fresh)} papers ({sum(p['announce_type'] == 'new' for p in fresh)} new in q-fin, "
             f"{sum(p['announce_type'] != 'new' for p in fresh)} cross-listed from other fields). "
             f"{len(revised)} revisions of older papers listed at the end.", ""]
    for i, p in enumerate(sorted(fresh, key=lambda p: (p["announce_type"] != "new", p["primary_category"])), 1):
        sub = ", ".join(c for c in p["categories"])
        lines += [f"## {i}. {p['title']}", "",
                  f"**arXiv:** [{p['id']}]({p['url']}) | [PDF]({p['pdf']}) | **{p['announce_type']}** | {sub}",
                  f"**Authors:** {p['authors']}", "", p["abstract"], ""]
    if revised:
        lines += ["---", "", "## Revised older papers", ""]
        lines += [f"- [{p['id']}]({p['url']}) {p['title']}" for p in revised]
    with open(os.path.join(DAILY, f"{day}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "daily"
    papers = load_master()
    if cmd == "daily":
        announced, items = parse_rss(get(RSS_URL))
        added = merge(papers, items)
        if items:
            write_day(announced, papers, [p for p in items if p["announce_type"].startswith("replace")])
        print(f"{announced}: feed listed {len(items)}, {len(added)} added to the master list")
    elif cmd == "backfill":
        d0 = date.fromisoformat(sys.argv[2])
        d1 = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else d0
        d = d0
        while d <= d1:
            items = api_range(d)
            added = merge(papers, items)
            if added:
                write_day(d.isoformat(), papers)
            print(f"{d}: API found {len(items)}, {len(added)} not already held", flush=True)
            save_master(papers)
            d += timedelta(days=1)
    else:
        sys.exit(__doc__)
    save_master(papers)
    print(f"master list: {len(papers)} papers")


if __name__ == "__main__":
    main()
