import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import scraper  # noqa: E402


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


class TestCleanText(unittest.TestCase):
    def test_strips_tags_and_entities(self):
        self.assertEqual(scraper.clean_text("Asistenti <strong>medicali</strong> &#8221; x"),
                         "Asistenti medicali ” x")

    def test_collapses_whitespace(self):
        self.assertEqual(scraper.clean_text("  a \n  b\t c "), "a b c")


class TestFindPanelIds(unittest.TestCase):
    def test_real_panels(self):
        self.assertEqual(scraper.find_panel_ids(PAGE),
                         {"11111111-aaaa", "22222222-bbbb"})

    def test_no_panels(self):
        self.assertEqual(scraper.find_panel_ids("<html></html>"), set())


class TestFindJobs(unittest.TestCase):
    def test_only_tabs_with_a_matching_panel(self):
        jobs = scraper.find_jobs(PAGE)
        self.assertEqual([j["title"] for j in jobs], ["MEDICI", "Asistenti medicali"])
        self.assertEqual([j["url"] for j in jobs], [
            "https://hyltmed.ro/cariere/#11111111-aaaa",
            "https://hyltmed.ro/cariere/#22222222-bbbb",
        ])

    def test_no_tabs(self):
        self.assertEqual(scraper.find_jobs("<html></html>"), [])


class TestPageModified(unittest.TestCase):
    def test_reads_wordpress_api(self):
        with patch.object(scraper, "fetch_html",
                          return_value='[{"id":4321,"modified":"2024-02-27T17:02:29"}]'):
            self.assertEqual(scraper.page_modified(), "2024-02-27T17:02:29")

    def test_bad_api_answer(self):
        with patch.object(scraper, "fetch_html", return_value="nu e json"):
            self.assertIsNone(scraper.page_modified())


class TestBuildJob(unittest.TestCase):
    def test_fields(self):
        job = scraper.build_job(
            {"title": "MEDICI", "url": "https://hyltmed.ro/cariere/#x"},
            "2026-11-28T12:00:00Z",
        )
        self.assertEqual(job["title"], "MEDICI")
        self.assertEqual(job["company"], "ALERO HYLT S.R.L.")
        self.assertEqual(job["cif"], "39040710")
        self.assertEqual(job["location"], ["Craiova"])
        self.assertEqual(job["workmode"], "on-site")
        self.assertEqual(job["status"], "scraped")
        self.assertEqual(job["date"], "2026-11-28T12:00:00Z")

    def test_no_personal_data(self):
        job = scraper.build_job({"title": "MEDICI", "url": "u"}, "d")
        for key in ("email", "phone", "cv", "person", "name"):
            self.assertNotIn(key, job)


class TestMain(unittest.TestCase):
    def run_main(self, argv):
        out = io.StringIO()
        with patch.object(scraper, "fetch_html", return_value=PAGE), \
             patch.object(scraper, "page_modified", return_value="2024-02-27T17:02:29"), \
             patch.object(scraper, "upload", return_value='{"count":2}') as upload_mock, \
             patch.object(sys, "argv", ["scraper.py"] + argv), \
             redirect_stdout(out):
            scraper.main()
        return out.getvalue(), upload_mock

    def test_dry_run_does_not_upload(self):
        output, upload_mock = self.run_main([])
        self.assertIn("DRY RUN", output)
        self.assertIn("Joburi gasite: 2", output)
        upload_mock.assert_not_called()
        payload = json.loads(output.split("JSON pentru peviitor:\n", 1)[1].split("\nDRY RUN", 1)[0])
        self.assertEqual(len(payload), 2)
        self.assertTrue(all(j["cif"] == "39040710" for j in payload))

    def test_upload_sends_jobs(self):
        output, upload_mock = self.run_main(["--upload"])
        self.assertIn("Uploading...", output)
        upload_mock.assert_called_once()
        self.assertEqual(len(upload_mock.call_args[0][0]), 2)


if __name__ == "__main__":
    unittest.main()
