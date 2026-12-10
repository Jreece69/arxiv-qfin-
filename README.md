# q-fin paper collector

Every quantitative finance paper arXiv publishes, collected each weekday.

- `data/daily/YYYY-MM-DD.md`: that day's papers with full abstracts
- `data/papers.jsonl`: the master list, one paper per line, never duplicated

Covers all nine q-fin subcategories (CP, EC, GN, MF, PM, PR, RM, ST, TR), plus papers
from other fields cross-listed into q-fin. Revisions of older papers are noted, not re-listed.

Run by hand: `python fetch_papers.py daily` or `python fetch_papers.py backfill 2026-01-01 2026-12-09`.

Later: score each abstract for usefulness to intraday NQ trading.
