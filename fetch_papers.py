#!/usr/bin/env python3
"""Collect every quantitative finance (q-fin) paper arXiv publishes.

  python fetch_papers.py daily                         # today's announcement (run once a weekday)
  python fetch_papers.py backfill 2026-12-01 2026-12-09  # every paper first posted in a date range

Output:
  data/papers.jsonl        one line per paper, never duplicated (the master list)
  data/daily/YYYY-MM-DD.md that day's papers with full abstracts, for reading

"daily" reads arXiv's own announcement feed, which is the exact list arXiv
publishes each weekday: new q-fin papers, plus papers from other fields
cross-listed to q-fin. Revisions of older papers are recorded separately.
"backfill" uses arXiv's bulk-harvest service (OAI-PMH), which lists every
q-fin record including cross-lists. Backfilled papers are filed under the
date their first version was posted. No third-party packages.
"""
import json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import date
from email.utils import parsedate_to_datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
MASTER = os.path.join(DATA, "papers.jsonl")
DAILY = os.path.join(DATA, "daily")
RSS_URL = "https://rss.arxiv.org/rss/q-fin"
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


# ---------- bulk harvest (OAI-PMH), for history and missed days ----------
# arXiv's search API misses q-fin.EC papers (arXiv treats q-fin.EC as an alias of
# econ.GN), so history comes from the bulk-harvest service, which lists every
# record in the q-fin set, cross-lists included.
OAI_URL = "https://oaipmh.arxiv.org/oai"
RAW = "{http://arxiv.org/OAI/arXivRaw/}"
OAI = "{http://www.openarchives.org/OAI/2.0/}"


def oai_get(params):
    url = OAI_URL + "?" + urllib.parse.urlencode(params)
    for n in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return ET.fromstring(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 503 or n == 7:
                raise
            wait = int(e.headers.get("Retry-After") or 30)
            print(f"  harvest busy, waiting {wait}s", file=sys.stderr)
            time.sleep(wait)
        except Exception as e:
            if n == 7:
                raise
            print(f"  retry after error: {e}", file=sys.stderr)
            time.sleep(20 * (n + 1))


def harvest(changed_since, first_version_since):
    """Every q-fin paper whose first version is on or after first_version_since."""
    params = {"verb": "ListRecords", "metadataPrefix": "arXivRaw", "set": "q-fin", "from": changed_since}
    out, pages = [], 0
    while True:
        root = oai_get(params)
        err = root.find(OAI + "error")
        if err is not None:
            if err.get("code") == "noRecordsMatch":
                return out
            raise RuntimeError(f"harvest error: {err.get('code')} {err.text}")
        lst = root.find(OAI + "ListRecords")
        for rec in lst.findall(OAI + "record"):
            m = rec.find(f"{OAI}metadata/{RAW}arXivRaw")
            if m is None:
                continue
            v1 = m.find(f"{RAW}version/{RAW}date")
            created = parsedate_to_datetime(v1.text).date().isoformat() if v1 is not None else ""
            if created < first_version_since:
                continue
            aid = m.findtext(RAW + "id")
            cats = (m.findtext(RAW + "categories") or "").split()
            primary = cats[0] if cats else ""
            out.append({
                "id": aid,
                "title": clean(m.findtext(RAW + "title")),
                "authors": clean(m.findtext(RAW + "authors")),
                "abstract": clean(m.findtext(RAW + "abstract")),
                "categories": cats,
                "primary_category": primary,
                "announce_type": "new" if primary.startswith("q-fin") else "cross",
                "url": f"https://arxiv.org/abs/{aid}",
                "pdf": f"https://arxiv.org/pdf/{aid}",
                "announced": created,  # first-version date when harvested
            })
        pages += 1
        token = lst.find(OAI + "resumptionToken")
        print(f"  page {pages}: {len(out)} papers so far", file=sys.stderr, flush=True)
        if token is None or not (token.text or "").strip():
            return out
        params = {"verb": "ListRecords", "resumptionToken": token.text.strip()}
        time.sleep(3)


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
        # backfill FROM [TO]: every paper first posted between the two dates
        d0 = sys.argv[2]
        d1 = sys.argv[3] if len(sys.argv) > 3 else "9999-12-31"
        items = [p for p in harvest(d0, d0) if p["announced"] <= d1]
        added = merge(papers, items)
        for day in sorted({p["announced"] for p in added}):
            write_day(day, papers)
        print(f"harvest found {len(items)} papers, {len(added)} not already held")
    else:
        sys.exit(__doc__)
    save_master(papers)
    print(f"master list: {len(papers)} papers")


if __name__ == "__main__":
    main()
