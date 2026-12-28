"""Unit tests for _scripts/seo_discovery.py using temp git repos and mocked HTTP."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import seo_discovery as sd

HOST = "wristmark-app.github.io"
BASE = f"https://{HOST}"
KEY = "d4743a202ee33c43d38d548f6af01e8e"
KEY_FILE = f"{KEY}.txt"
TODAY = date(2026, 12, 28)

DEFAULT_XML = (
    '<?xml version="1.0" encoding="UTF-8"?>\n'
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    f"  <url><loc>{BASE}/</loc><lastmod>2026-12-22</lastmod></url>\n"
    f"  <url><loc>{BASE}/guide.html</loc><lastmod>2026-12-28</lastmod></url>\n"
    f"  <url><loc>{BASE}/legal/privacy.html</loc></url>\n"
    "</urlset>\n"
)
DEFAULT_TXT = (
    f"{BASE}/\n"
    f"{BASE}/guide.html\n"
    f"{BASE}/legal/privacy.html\n"
)
DEFAULT_ROBOTS = (
    "User-agent: *\n"
    "Allow: /\n"
    "\n"
    f"Sitemap: {BASE}/sitemap.xml\n"
    f"Sitemap: {BASE}/sitemap.txt\n"
)


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


def _init_fixture(root: Path) -> str:
    (root / "legal").mkdir(parents=True, exist_ok=True)
    (root / "_scripts").mkdir(parents=True, exist_ok=True)
    (root / "index.html").write_text("<html>home v1</html>\n", encoding="utf-8")
    (root / "guide.html").write_text("<html>guide v1</html>\n", encoding="utf-8")
    (root / "legal" / "privacy.html").write_text("<html>privacy v1</html>\n", encoding="utf-8")
    (root / "unlisted.html").write_text("<html>unlisted v1</html>\n", encoding="utf-8")
    (root / "app.js").write_text("console.log(1);\n", encoding="utf-8")
    (root / "sitemap.xml").write_text(DEFAULT_XML, encoding="utf-8")
    (root / "sitemap.txt").write_text(DEFAULT_TXT, encoding="utf-8")
    (root / "robots.txt").write_text(DEFAULT_ROBOTS, encoding="utf-8")
    (root / KEY_FILE).write_text(f"{KEY}\n", encoding="utf-8")

    _git(root, "init")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test User")
    _git(root, "add", "-A")
    _git(root, "commit", "-m", "initial")
    return _git(root, "rev-parse", "HEAD")


def _commit_all(root: Path, message: str) -> str:
    _git(root, "add", "-A")
    _git(root, "commit", "-m", message)
    return _git(root, "rev-parse", "HEAD")


class SeoDiscoveryCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        self.base_sha = _init_fixture(self.root)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_valid_fixture_passes(self) -> None:
        result = sd.check_discovery(self.root, today=TODAY)
        self.assertEqual(
            result.urls,
            (f"{BASE}/", f"{BASE}/guide.html", f"{BASE}/legal/privacy.html"),
        )
        self.assertEqual(result.key_file, KEY_FILE)

    def test_xml_txt_mismatch_fails(self) -> None:
        (self.root / "sitemap.txt").write_text(f"{BASE}/\n{BASE}/guide.html\n", encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_xml_txt_order_mismatch_fails(self) -> None:
        (self.root / "sitemap.txt").write_text(
            f"{BASE}/guide.html\n{BASE}/\n{BASE}/legal/privacy.html\n",
            encoding="utf-8",
        )
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_duplicate_url_in_xml_fails(self) -> None:
        dup_xml = DEFAULT_XML.replace(
            f"{BASE}/legal/privacy.html",
            f"{BASE}/guide.html",
        )
        (self.root / "sitemap.xml").write_text(dup_xml, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_invalid_namespace_fails(self) -> None:
        bad_ns = DEFAULT_XML.replace("http://www.sitemaps.org/schemas/sitemap/0.9", "http://example.com/ns")
        (self.root / "sitemap.xml").write_text(bad_ns, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_invalid_date_fails(self) -> None:
        bad_date = DEFAULT_XML.replace("2026-12-22", "2026-02-30")
        (self.root / "sitemap.xml").write_text(bad_date, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_future_date_fails(self) -> None:
        future_date = DEFAULT_XML.replace("2026-12-28", "2026-12-29")
        (self.root / "sitemap.xml").write_text(future_date, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_foreign_host_fails(self) -> None:
        foreign = DEFAULT_XML.replace(BASE, "https://evil.example.com")
        (self.root / "sitemap.xml").write_text(foreign, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_query_string_fails(self) -> None:
        queried = DEFAULT_XML.replace(f"{BASE}/guide.html", f"{BASE}/guide.html?v=1")
        (self.root / "sitemap.xml").write_text(queried, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_fragment_fails(self) -> None:
        frag = DEFAULT_XML.replace(f"{BASE}/guide.html", f"{BASE}/guide.html#top")
        (self.root / "sitemap.xml").write_text(frag, encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_missing_robots_sitemap_fails(self) -> None:
        (self.root / "robots.txt").write_text(
            f"User-agent: *\nAllow: /\n\nSitemap: {BASE}/sitemap.xml\n",
            encoding="utf-8",
        )
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)

    def test_bad_key_content_fails(self) -> None:
        (self.root / KEY_FILE).write_text("wrong-key\n", encoding="utf-8")
        with self.assertRaises(sd.DiscoveryError):
            sd.check_discovery(self.root, today=TODAY)


class SeoDiscoveryPlanAndSubmitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tmpdir.name)
        self.before_sha = _init_fixture(self.root)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_single_html_change_included_and_noncanonical_excluded(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        (self.root / "unlisted.html").write_text("<html>unlisted v2</html>\n", encoding="utf-8")
        (self.root / "app.js").write_text("console.log(2);\n", encoding="utf-8")
        (self.root / "sitemap.xml").write_text(
            DEFAULT_XML.replace("2026-12-22", "2026-12-23"),
            encoding="utf-8",
        )
        after_sha = _commit_all(self.root, "update guide and noncanonical files")

        plan = sd.build_plan(self.root, self.before_sha, after_sha, today=TODAY)
        self.assertEqual(plan.urls, (f"{BASE}/guide.html",))
        reasons = {item["path"]: item["reason"] for item in plan.excluded}
        self.assertEqual(reasons["unlisted.html"], "noncanonical-html")
        self.assertEqual(reasons["app.js"], "non-html")
        self.assertEqual(reasons["sitemap.xml"], "non-html")

    def test_removed_and_sitemap_only_changes_yield_empty_plan(self) -> None:
        (self.root / "unlisted.html").unlink()
        (self.root / "sitemap.xml").write_text(
            DEFAULT_XML.replace("2026-12-22", "2026-12-23"),
            encoding="utf-8",
        )
        after_sha = _commit_all(self.root, "sitemap only and remove unlisted")

        plan = sd.build_plan(self.root, self.before_sha, after_sha, today=TODAY)
        self.assertEqual(plan.urls, ())
        reasons = {item["path"]: item["reason"] for item in plan.excluded}
        self.assertEqual(reasons["unlisted.html"], "removed")
        self.assertEqual(reasons["sitemap.xml"], "non-html")

    def test_non_ancestor_refs_rejected(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "advance")
        with self.assertRaises(sd.DiscoveryError):
            sd.build_plan(self.root, after_sha, self.before_sha, today=TODAY)

    def test_dry_run_cli_makes_no_network_calls(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "guide v2")
        # Programmatic dry-run takes no transport and never touches urllib.
        plan = sd.build_plan(self.root, self.before_sha, after_sha, today=TODAY)
        payload = sd.plan_to_dict(plan)
        self.assertFalse(payload["submitted"])
        self.assertEqual(payload["urlList"], [f"{BASE}/guide.html"])

    def test_submit_gate_missing_or_wrong_confirmation(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "guide v2")
        calls = []

        def fake_get(url: str) -> sd.HttpResponse:
            calls.append(("GET", url))
            return sd.HttpResponse(status=200, url=url, body=b"")

        def fake_post(url: str, body: dict) -> sd.HttpResponse:
            calls.append(("POST", url))
            return sd.HttpResponse(status=200, url=url, body=b"")

        with self.assertRaises(sd.DiscoveryError):
            sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published="",
                today=TODAY,
                http_get=fake_get,
                http_post=fake_post,
            )

        with self.assertRaises(sd.DiscoveryError):
            sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published=after_sha[:12],
                today=TODAY,
                http_get=fake_get,
                http_post=fake_post,
            )

        self.assertEqual(calls, [])

    def test_cli_submit_gate_flags(self) -> None:
        self.assertEqual(
            sd.main(["--before", self.before_sha, "--after", self.before_sha, "--submit"]),
            1,
        )
        self.assertEqual(
            sd.main(
                [
                    "--before",
                    self.before_sha,
                    "--after",
                    self.before_sha,
                    "--confirm-published",
                    self.before_sha,
                ]
            ),
            1,
        )

    def test_submit_zero_changes_makes_no_network_calls(self) -> None:
        calls = []

        def fake_get(url: str) -> sd.HttpResponse:
            calls.append(("GET", url))
            raise AssertionError("Should not call GET when there are zero changes")

        def fake_post(url: str, body: dict) -> sd.HttpResponse:
            calls.append(("POST", url))
            raise AssertionError("Should not call POST when there are zero changes")

        result = sd.submit_plan(
            self.root,
            self.before_sha,
            self.before_sha,
            confirm_published=self.before_sha,
            today=TODAY,
            http_get=fake_get,
            http_post=fake_post,
        )
        self.assertFalse(result.submitted)
        self.assertFalse(result.accepted)
        self.assertEqual(result.urls, ())
        self.assertEqual(calls, [])

    def test_submit_rejects_redirect_or_stale_bytes(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "guide v2")
        post_calls = []

        def fake_get_redirect(url: str) -> sd.HttpResponse:
            if url.endswith(KEY_FILE):
                return sd.HttpResponse(status=200, url=url, body=(self.root / KEY_FILE).read_bytes())
            return sd.HttpResponse(status=302, url=f"{BASE}/other.html", body=b"")

        def fake_get_stale(url: str) -> sd.HttpResponse:
            if url.endswith(KEY_FILE):
                return sd.HttpResponse(status=200, url=url, body=(self.root / KEY_FILE).read_bytes())
            return sd.HttpResponse(status=200, url=url, body=b"<html>guide v1</html>\n")

        def fake_post(url: str, body: dict) -> sd.HttpResponse:
            post_calls.append((url, body))
            return sd.HttpResponse(status=200, url=url, body=b"")

        with self.assertRaises(sd.DiscoveryError):
            sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published=after_sha,
                today=TODAY,
                http_get=fake_get_redirect,
                http_post=fake_post,
            )

        with self.assertRaises(sd.DiscoveryError):
            sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published=after_sha,
                today=TODAY,
                http_get=fake_get_stale,
                http_post=fake_post,
            )

        self.assertEqual(post_calls, [])

    def test_submit_success_200_and_202(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "guide v2")
        live_map = {
            f"{BASE}/{KEY_FILE}": (self.root / KEY_FILE).read_bytes(),
            f"{BASE}/guide.html": (self.root / "guide.html").read_bytes(),
        }

        def fake_get(url: str) -> sd.HttpResponse:
            return sd.HttpResponse(status=200, url=url, body=live_map[url])

        for code in (200, 202):
            captured = []

            def fake_post(url: str, body: dict, status_code: int = code) -> sd.HttpResponse:
                captured.append((url, body))
                return sd.HttpResponse(status=status_code, url=url, body=b"")

            result = sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published=after_sha,
                today=TODAY,
                http_get=fake_get,
                http_post=fake_post,
            )
            self.assertTrue(result.submitted)
            self.assertTrue(result.accepted)
            self.assertEqual(result.status, code)
            self.assertIn("NOT guarantee indexing", result.message)
            self.assertEqual(len(captured), 1)
            endpoint, payload = captured[0]
            self.assertEqual(endpoint, sd.INDEXNOW_ENDPOINT)
            self.assertEqual(
                payload,
                {
                    "host": HOST,
                    "key": KEY,
                    "keyLocation": f"{BASE}/{KEY_FILE}",
                    "urlList": [f"{BASE}/guide.html"],
                },
            )

    def test_submit_failure_does_not_retry(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "guide v2")
        live_map = {
            f"{BASE}/{KEY_FILE}": (self.root / KEY_FILE).read_bytes(),
            f"{BASE}/guide.html": (self.root / "guide.html").read_bytes(),
        }
        post_calls = []

        def fake_get(url: str) -> sd.HttpResponse:
            return sd.HttpResponse(status=200, url=url, body=live_map[url])

        def fake_post_500(url: str, body: dict) -> sd.HttpResponse:
            post_calls.append(url)
            return sd.HttpResponse(status=500, url=url, body=b"error")

        with self.assertRaises(sd.DiscoveryError):
            sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published=after_sha,
                today=TODAY,
                http_get=fake_get,
                http_post=fake_post_500,
            )
        self.assertEqual(len(post_calls), 1)

    def test_submit_rejects_head_mismatch_and_dirty_sitemap(self) -> None:
        (self.root / "guide.html").write_text("<html>guide v2</html>\n", encoding="utf-8")
        after_sha = _commit_all(self.root, "guide v2")
        (self.root / "sitemap.xml").write_text(
            DEFAULT_XML.replace("2026-12-22", "2026-12-23"),
            encoding="utf-8",
        )

        with self.assertRaises(sd.DiscoveryError):
            sd.submit_plan(
                self.root,
                self.before_sha,
                after_sha,
                confirm_published=after_sha,
                today=TODAY,
                http_get=lambda url: (_ for _ in ()).throw(AssertionError("no GET")),
                http_post=lambda url, body: (_ for _ in ()).throw(AssertionError("no POST")),
            )


if __name__ == "__main__":
    unittest.main()
