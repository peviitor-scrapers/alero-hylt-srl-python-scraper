"""ALERO HYLT / HyltMED careers tabs (ported from the previous scraper's tests)."""

import pytest

from scraper import site
from scraper.sources import SourceError

CAREERS = "https://hyltmed.ro/cariere/"

PAGE = """<!doctype html><html><body>
<ul class="vc_tta-tabs-list">
  <li class="vc_tta-tab vc_active" data-vc-tab>
    <a href="#11111111-aaaa" data-vc-tabs data-vc-container=".vc_tta">
      <i class="vc_tta-icon fas fa-user-md"></i>
      <span class="vc_tta-title-text">MEDICI</span>
    </a>
  </li>
  <li class="vc_tta-tab" data-vc-tab>
    <a href="#22222222-bbbb" data-vc-tabs data-vc-container=".vc_tta">
      <span class="vc_tta-title-text">Asistenti <strong>medicali</strong></span>
    </a>
  </li>
  <li class="vc_tta-tab" data-vc-tab>
    <a href="#33333333-cccc" data-vc-tabs><span class="vc_tta-title-text">Fara panou</span></a>
  </li>
</ul>
<div class="vc_tta-panels">
  <div class="vc_tta-panel vc_active" id="11111111-aaaa" data-vc-content=".vc_tta-panel-body">
    <div class="vc_tta-panel-body"><p>Cautam medici.</p></div>
  </div>
  <div class="vc_tta-panel" id="22222222-bbbb" data-vc-content=".vc_tta-panel-body">
    <div class="vc_tta-panel-body"><p>Cautam asistenti.</p></div>
  </div>
</div>
</body></html>"""


class Resp:
    def __init__(self, text, status=200):
        self.text, self.status_code = text, status


def test_clean_text():
    assert site.clean_text("Asistenti <strong>medicali</strong> &#8221; x") == "Asistenti medicali \u201d x"
    assert site.clean_text("  a \n  b\t c ") == "a b c"


def test_one_job_per_tab_with_a_panel_same_urls_as_before():
    jobs = site.find_jobs(PAGE, CAREERS)
    assert [(j["title"], j["url"]) for j in jobs] == [
        ("MEDICI", f"{CAREERS}#11111111-aaaa"),
        ("Asistenti medicali", f"{CAREERS}#22222222-bbbb"),
    ]
    assert all(j["location"] == ["Craiova"] and j["workmode"] == "on-site" for j in jobs)


def test_duplicate_tabs_count_once():
    page = PAGE.replace("</ul>", '<li><a href="#11111111-aaaa" data-vc-tabs>'
                                 '<span class="vc_tta-title-text">MEDICI</span></a></li></ul>')
    assert len(site.find_jobs(page, CAREERS)) == 2


def test_fetch_jobs_reads_the_live_page(monkeypatch):
    monkeypatch.setattr(site.fetch, "get", lambda url, label="": Resp(PAGE))
    assert len(site.fetch_jobs({"url": CAREERS})) == 2


def test_changed_page_is_an_error_not_zero_jobs(monkeypatch):
    monkeypatch.setattr(site.fetch, "get", lambda url, label="": Resp("<html>redesign</html>"))
    with pytest.raises(SourceError):
        site.fetch_jobs({"url": CAREERS})


def test_http_error_is_an_error(monkeypatch):
    monkeypatch.setattr(site.fetch, "get", lambda url, label="": Resp("", 503))
    with pytest.raises(SourceError):
        site.fetch_jobs({"url": CAREERS})
