"""ALERO HYLT S.R.L. (CIF 39040710), brand HyltMED: https://hyltmed.ro/cariere/

The careers page (WordPress + WPBakery) shows its postings as tabs (MEDICI, Asistenti
medicali), all on the same URL. Each tab has a real HTML anchor (id="1455600297822-..."), used
as the job's unique URL: https://hyltmed.ro/cariere/#<anchor>. A tab counts only when its panel
exists on the page. The CV form (miniCRM) is never read.

Contract: see scraper/sources.py. No tab at all -> the page changed -> SourceError.
Site ownership is confirmed on hyltmed.ro/finantare-europeana ("Beneficiar: ALERO HYLT SRL").
"""

from __future__ import annotations

import html
import re

from . import fetch
from .sources import SourceError

TAB_RE = re.compile(
    r'<a\s+href="#([0-9a-z-]+)"[^>]*data-vc-tabs[^>]*>.*?'
    r'<span class="vc_tta-title-text">(.*?)</span>',
    re.S | re.I,
)
PANEL_ID_RE = re.compile(r'<div\s+class="vc_tta-panel[^"]*"\s+id="([0-9a-z-]+)"', re.S | re.I)


def clean_text(fragment: str) -> str:
    text = re.sub(r"<[^>]+>", " ", fragment)
    return html.unescape(" ".join(text.split())).strip()


def find_jobs(page_html: str, careers_url: str) -> list[dict]:
    """One job per tab that has a matching panel on the page."""
    panel_ids = set(PANEL_ID_RE.findall(page_html))
    jobs, seen = [], set()
    for anchor, raw_title in TAB_RE.findall(page_html):
        title = clean_text(raw_title)
        if anchor not in panel_ids or not title or anchor in seen:
            continue
        seen.add(anchor)
        jobs.append({"url": f"{careers_url}#{anchor}", "title": title,
                     "location": ["Craiova"], "workmode": "on-site"})
    return jobs


def fetch_jobs(spec: dict) -> list[dict]:
    url = spec["url"]
    resp = fetch.get(url, label="site")
    if resp.status_code != 200:
        raise SourceError(f"site: HTTP {resp.status_code} for {url}")
    jobs = find_jobs(resp.text, url)
    if not jobs:
        raise SourceError("site: no WPBakery job tab found on the careers page -- the page changed")
    return jobs
