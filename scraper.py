#!/usr/bin/env python3
"""Scraper pentru ALERO HYLT S.R.L. (CIF 39040710) - brand HyltMED - peviitor.ro.

Sursa: https://hyltmed.ro/cariere/ - pagina de cariere a firmei (WordPress).
Proprietatea site-ului e confirmata pe hyltmed.ro/finantare-europeana:
"Beneficiar: ALERO HYLT SRL ... www.hyltmed.ro".

Pagina publica anunturile de angajare in doua tab-uri WPBakery (MEDICI,
Asistenti medicali), toate pe acelasi URL. Tab-urile au ancore HTML reale
(id="1455600297822-..."), pe care le folosim ca URL unic per job, dupa modelul
repo-ului spiact-craiova-sa-python-scraper.

Exceptie aprobata de coordonator (2026-11-28):
  - pagina nu are URL separat per job si nici datePosted/validThrough;
  - anunturile sunt permanente (fise de post generice, refolosite la fiecare
    angajare), deci regula celor 180 de zile nu se aplica;
  - vechimea paginii se raporteaza in continuare, dar nu blocheaza incarcarea.

Reguli respectate:
  - numai GET catre sursa;
  - nu folosim ANOFM / agregatoare;
  - nu colectam date personale (formularul miniCRM si CV-urile nu sunt citite).

Rulare:
    python scraper.py            # dry run, nimic nu se trimite
    python scraper.py --upload   # trimite joburile catre peviitor
"""

import argparse
import html
import json
import re
import urllib.error
import urllib.request
from datetime import date, datetime, timezone

CIF = "39040710"
COMPANY = "ALERO HYLT S.R.L."
CAREERS_URL = "https://hyltmed.ro/cariere/"
API_URL = "https://hyltmed.ro/wp-json/wp/v2/pages?slug=cariere"
UPLOAD_URL = "https://api.peviitor.ro/v1/scraper/jobs/upload/"
USER_AGENT = "alero-hylt-srl-python-scraper"

# Sediul ANAF / locatia clinicilor: Craiova. Toate joburile sunt on-site.
LOCATION = "Craiova"
WORKMODE = "on-site"

# <li class="vc_tta-tab ..."><a href="#ANCHOR" data-vc-tabs ...>
#     <span class="vc_tta-title-text">TITLU</span></a></li>
TAB_RE = re.compile(
    r'<a\s+href="#([0-9a-z-]+)"[^>]*data-vc-tabs[^>]*>.*?'
    r'<span class="vc_tta-title-text">(.*?)</span>',
    re.S | re.I,
)
# <div class="vc_tta-panel ..." id="ANCHOR" ...>
PANEL_ID_RE = re.compile(
    r'<div\s+class="vc_tta-panel[^"]*"\s+id="([0-9a-z-]+)"',
    re.S | re.I,
)


def fetch_html(url):
    """Download a page with a plain GET and return its text."""
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8", "replace")


def clean_text(fragment):
    """Strip tags, decode entities and collapse whitespace."""
    text = re.sub(r"<[^>]+>", " ", fragment)
    return html.unescape(" ".join(text.split())).strip()


def page_modified():
    """Return the WordPress 'modified' date of the careers page (GET only)."""
    try:
        pages = json.loads(fetch_html(API_URL))
        if isinstance(pages, list) and pages:
            return pages[0].get("modified")
    except (ValueError, TypeError, IndexError, urllib.error.URLError):
        return None
    return None


def find_panel_ids(page_html):
    """IDs of the WPBakery panels - only real anchors are accepted as job URLs."""
    return set(PANEL_ID_RE.findall(page_html))


def find_jobs(page_html):
    """Return one job per WPBakery tab that has a matching panel on the page."""
    panel_ids = find_panel_ids(page_html)
    jobs = []
    seen = set()
    for anchor, raw_title in TAB_RE.findall(page_html):
        title = clean_text(raw_title)
        if anchor not in panel_ids or not title or anchor in seen:
            continue
        seen.add(anchor)
        jobs.append({
            "title": title,
            "url": f"{CAREERS_URL}#{anchor}",
        })
    return jobs


def build_job(job, scraped_at):
    """Convert one tab into the peviitor JSON format."""
    return {
        "url": job["url"],
        "title": job["title"],
        "company": COMPANY,
        "cif": CIF,
        "location": [LOCATION],
        "workmode": WORKMODE,
        "date": scraped_at,
        "status": "scraped",
    }


def upload(jobs):
    """Send the jobs to peviitor and return the API's answer."""
    body = json.dumps(jobs, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(
        UPLOAD_URL,
        data=body,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--upload", action="store_true", help="trimite joburile catre peviitor")
    args = parser.parse_args()

    scraped_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    page = fetch_html(CAREERS_URL)
    jobs = find_jobs(page)
    peviitor_jobs = [build_job(job, scraped_at) for job in jobs]

    modified = page_modified()
    if modified:
        try:
            age = (date.today() - date.fromisoformat(modified[:10])).days
            print(f"Pagina modificata: {modified[:10]} ({age} zile in urma)")
        except ValueError:
            print(f"Pagina modificata: {modified}")
    else:
        print("Pagina modificata: data necunoscuta")
    print("Anunturi permanente (fise de post generice) - vechimea nu blocheaza incarcarea.")
    print(f"Sursa: {CAREERS_URL}")
    print(f"Joburi gasite: {len(jobs)}")
    for job in jobs:
        print(f"  - {job['title']} | {job['url']}")

    print("\nJSON pentru peviitor:")
    print(json.dumps(peviitor_jobs, indent=2, ensure_ascii=False))

    if args.upload:
        if peviitor_jobs:
            print("Uploading...")
            print(upload(peviitor_jobs))
        else:
            print("No jobs found - nothing to upload.")
    else:
        print("DRY RUN - nothing was sent. Run with --upload to send the jobs.")


if __name__ == "__main__":
    main()
