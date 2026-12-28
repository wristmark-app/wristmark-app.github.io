#!/usr/bin/env python3
"""Validate sitemap/robots/IndexNow files, plan HTML URL updates, and submit manually."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
from typing import Callable, Dict, List, Optional, Sequence, Tuple
import urllib.error
from urllib.parse import urlsplit
import urllib.request
import xml.etree.ElementTree as ET

SITE_HOST = "wristmark-app.github.io"
BASE_URL = f"https://{SITE_HOST}"
SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
INDEXNOW_KEY = "d4743a202ee33c43d38d548f6af01e8e"
INDEXNOW_KEY_FILE = f"{INDEXNOW_KEY}.txt"
REPO_ROOT = Path(__file__).resolve().parent.parent

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
FULL_SHA_RE = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")
KEY_RE = re.compile(r"^[A-Za-z0-9-]{8,128}$")
ALLOWED_URL_CHILDREN = {
    f"{{{SITEMAP_NS}}}loc",
    f"{{{SITEMAP_NS}}}lastmod",
    f"{{{SITEMAP_NS}}}changefreq",
    f"{{{SITEMAP_NS}}}priority",
}

JS_REVIEW_NOTE = (
    "JS-only page updates are deliberately not guessed and require manual, "
    "separately approved review."
)


class DiscoveryError(Exception):
    """Raised when validation, planning, or submission fails closed."""


@dataclass(frozen=True)
class SitemapEntry:
    loc: str
    relpath: str
    lastmod: Optional[str]


@dataclass(frozen=True)
class CheckResult:
    entries: Tuple[SitemapEntry, ...]
    urls: Tuple[str, ...]
    relpath_to_url: Dict[str, str]
    url_to_relpath: Dict[str, str]
    key_file: str
    key_url: str


@dataclass(frozen=True)
class PlanResult:
    before_sha: str
    after_sha: str
    urls: Tuple[str, ...]
    relpaths: Tuple[str, ...]
    excluded: Tuple[Dict[str, str], ...]
    note: str
    check: CheckResult


@dataclass(frozen=True)
class HttpResponse:
    status: int
    url: str
    body: bytes


@dataclass(frozen=True)
class SubmitResult:
    submitted: bool
    accepted: bool
    status: Optional[int]
    urls: Tuple[str, ...]
    message: str


HttpGetFn = Callable[[str], HttpResponse]
HttpPostFn = Callable[[str, Dict[str, object]], HttpResponse]


def _validate_host_url(url: str, host: str) -> str:
    if not url or url != url.strip():
        raise DiscoveryError(f"Invalid canonical URL (empty or surrounding whitespace): {url!r}")
    if "?" in url or "#" in url:
        raise DiscoveryError(f"Canonical URL must not contain query or fragment: {url}")
    if "\\" in url:
        raise DiscoveryError(f"Canonical URL must not contain backslashes: {url}")

    parsed = urlsplit(url)
    if parsed.scheme != "https":
        raise DiscoveryError(f"Canonical URL must use HTTPS: {url}")
    if parsed.netloc != host:
        raise DiscoveryError(f"Canonical URL must match host {host}: {url}")
    if not parsed.path.startswith("/"):
        raise DiscoveryError(f"Canonical URL path must start with '/': {url}")
    return parsed.path


def canonical_url_to_relpath(url: str, host: str = SITE_HOST) -> str:
    path = _validate_host_url(url, host)
    raw = path[1:]
    if raw == "":
        relpath = "index.html"
    elif raw.endswith("/"):
        relpath = f"{raw}index.html"
    else:
        relpath = raw

    pure = PurePosixPath(relpath)
    if pure.is_absolute() or any(part in ("", ".", "..") for part in pure.parts):
        raise DiscoveryError(f"Unsafe or malformed canonical URL path: {url}")
    return pure.as_posix()


def validate_lastmod(value: str, today: date) -> str:
    if not value or value != value.strip() or not ISO_DATE_RE.match(value):
        raise DiscoveryError(f"Invalid lastmod date format (expected YYYY-MM-DD): {value!r}")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise DiscoveryError(f"Invalid calendar date in lastmod: {value!r}") from exc
    if parsed > today:
        raise DiscoveryError(f"lastmod date cannot be in the future ({today.isoformat()}): {value}")
    return value


def _ensure_file_within_root(root_resolved: Path, relpath: str, label: str) -> Path:
    target = (root_resolved / relpath).resolve()
    try:
        target.relative_to(root_resolved)
    except ValueError as exc:
        raise DiscoveryError(f"{label} escapes repository root: {relpath}") from exc
    if not target.is_file():
        raise DiscoveryError(f"{label} does not exist or is not a file: {relpath}")
    return target


def check_discovery(
    root: Path = REPO_ROOT,
    host: str = SITE_HOST,
    key: str = INDEXNOW_KEY,
    today: Optional[date] = None,
) -> CheckResult:
    if not KEY_RE.match(key):
        raise DiscoveryError(f"Invalid IndexNow key format: {key!r}")

    root_resolved = Path(root).resolve()
    current_date = today if today is not None else date.today()

    sitemap_xml_path = _ensure_file_within_root(root_resolved, "sitemap.xml", "sitemap.xml")
    sitemap_txt_path = _ensure_file_within_root(root_resolved, "sitemap.txt", "sitemap.txt")
    robots_path = _ensure_file_within_root(root_resolved, "robots.txt", "robots.txt")
    key_filename = f"{key}.txt"
    key_path = _ensure_file_within_root(root_resolved, key_filename, "IndexNow key file")

    try:
        xml_root = ET.fromstring(sitemap_xml_path.read_bytes())
    except ET.ParseError as exc:
        raise DiscoveryError(f"Invalid sitemap.xml: {exc}") from exc

    expected_root_tag = f"{{{SITEMAP_NS}}}urlset"
    if xml_root.tag != expected_root_tag:
        raise DiscoveryError(
            f"sitemap.xml root must be {expected_root_tag}, got {xml_root.tag}"
        )

    expected_url_tag = f"{{{SITEMAP_NS}}}url"
    loc_tag = f"{{{SITEMAP_NS}}}loc"
    lastmod_tag = f"{{{SITEMAP_NS}}}lastmod"

    entries: List[SitemapEntry] = []
    seen_urls = set()
    relpath_to_url: Dict[str, str] = {}
    url_to_relpath: Dict[str, str] = {}

    for child in xml_root:
        if child.tag != expected_url_tag:
            raise DiscoveryError(f"Unexpected element in sitemap.xml urlset: {child.tag}")
        for sub in child:
            if sub.tag not in ALLOWED_URL_CHILDREN:
                raise DiscoveryError(f"Unexpected element in sitemap.xml <url>: {sub.tag}")

        locs = child.findall(loc_tag)
        if len(locs) != 1:
            raise DiscoveryError("Each sitemap.xml <url> must contain exactly one <loc>")
        loc_text = locs[0].text or ""
        relpath = canonical_url_to_relpath(loc_text, host=host)

        if loc_text in seen_urls:
            raise DiscoveryError(f"Duplicate canonical URL in sitemap.xml: {loc_text}")
        seen_urls.add(loc_text)

        if relpath in relpath_to_url:
            raise DiscoveryError(
                f"Duplicate target file {relpath} mapped from {relpath_to_url[relpath]} and {loc_text}"
            )
        _ensure_file_within_root(root_resolved, relpath, f"Canonical page for {loc_text}")

        lastmods = child.findall(lastmod_tag)
        if len(lastmods) > 1:
            raise DiscoveryError(f"Multiple <lastmod> elements for {loc_text}")
        lastmod_val: Optional[str] = None
        if len(lastmods) == 1:
            lastmod_val = validate_lastmod(lastmods[0].text or "", current_date)

        entries.append(SitemapEntry(loc=loc_text, relpath=relpath, lastmod=lastmod_val))
        relpath_to_url[relpath] = loc_text
        url_to_relpath[loc_text] = relpath

    if not entries:
        raise DiscoveryError("sitemap.xml contains no URLs")

    xml_urls = [entry.loc for entry in entries]

    try:
        txt_content = sitemap_txt_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DiscoveryError(f"sitemap.txt must be valid UTF-8: {exc}") from exc
    txt_urls = txt_content.splitlines()
    if txt_urls != xml_urls:
        raise DiscoveryError("sitemap.txt does not match sitemap.xml URL list and order exactly")

    try:
        robots_content = robots_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DiscoveryError(f"robots.txt must be valid UTF-8: {exc}") from exc
    robots_lines = [line.strip() for line in robots_content.splitlines()]
    expected_xml_ref = f"Sitemap: https://{host}/sitemap.xml"
    expected_txt_ref = f"Sitemap: https://{host}/sitemap.txt"
    if expected_xml_ref not in robots_lines:
        raise DiscoveryError(f"robots.txt is missing required line: {expected_xml_ref}")
    if expected_txt_ref not in robots_lines:
        raise DiscoveryError(f"robots.txt is missing required line: {expected_txt_ref}")

    try:
        key_content = key_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise DiscoveryError(f"IndexNow key file must be valid UTF-8: {exc}") from exc
    if key_content not in (key, f"{key}\n", f"{key}\r\n"):
        raise DiscoveryError(
            f"IndexNow key file {key_filename} content does not exactly match key {key}"
        )

    return CheckResult(
        entries=tuple(entries),
        urls=tuple(xml_urls),
        relpath_to_url=relpath_to_url,
        url_to_relpath=url_to_relpath,
        key_file=key_filename,
        key_url=f"https://{host}/{key_filename}",
    )


def _run_git(root: Path, args: Sequence[str], binary: bool = False) -> subprocess.CompletedProcess:
    cmd = ["git", "-C", str(root), *args]
    return subprocess.run(cmd, capture_output=True, text=not binary, check=False)


def resolve_commit(root: Path, ref: str) -> str:
    if not ref or ref.startswith("-") or any(ch.isspace() for ch in ref):
        raise DiscoveryError(f"Invalid git ref: {ref!r}")
    proc = _run_git(root, ["rev-parse", "--verify", f"{ref}^{{commit}}"])
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise DiscoveryError(f"Cannot resolve git commit {ref!r}: {detail}")
    sha = proc.stdout.strip()
    if not FULL_SHA_RE.match(sha):
        raise DiscoveryError(f"Resolved commit SHA is not valid hex: {sha!r}")
    return sha


def _git_show_bytes(root: Path, sha: str, relpath: str) -> bytes:
    proc = _run_git(root, ["show", f"{sha}:{relpath}"], binary=True)
    if proc.returncode != 0:
        raise DiscoveryError(f"Cannot read {relpath} from git commit {sha}")
    return proc.stdout


def build_plan(
    root: Path = REPO_ROOT,
    before_ref: str = "",
    after_ref: str = "",
    host: str = SITE_HOST,
    key: str = INDEXNOW_KEY,
    today: Optional[date] = None,
) -> PlanResult:
    check = check_discovery(root=root, host=host, key=key, today=today)
    root_resolved = Path(root).resolve()

    before_sha = resolve_commit(root_resolved, before_ref)
    after_sha = resolve_commit(root_resolved, after_ref)

    ancestry = _run_git(root_resolved, ["merge-base", "--is-ancestor", before_sha, after_sha])
    if ancestry.returncode == 1:
        raise DiscoveryError(
            f"Refusing non-ancestor commit range: {before_sha} is not an ancestor of {after_sha}"
        )
    if ancestry.returncode != 0:
        detail = (ancestry.stderr or ancestry.stdout).strip()
        raise DiscoveryError(f"Failed to verify git ancestry: {detail}")

    diff_proc = _run_git(
        root_resolved,
        ["diff", "--name-status", "-z", "--no-renames", before_sha, after_sha],
        binary=True,
    )
    if diff_proc.returncode != 0:
        detail = diff_proc.stderr.decode("utf-8", errors="replace").strip()
        raise DiscoveryError(f"Failed to compute git diff: {detail}")

    raw_tokens = diff_proc.stdout.split(b"\0")
    if raw_tokens and raw_tokens[-1] == b"":
        raw_tokens.pop()
    if len(raw_tokens) % 2 != 0:
        raise DiscoveryError("Malformed git diff --name-status -z output")

    planned_urls_set = set()
    excluded: List[Dict[str, str]] = []

    for idx in range(0, len(raw_tokens), 2):
        status = raw_tokens[idx].decode("utf-8", errors="strict")
        relpath = raw_tokens[idx + 1].decode("utf-8", errors="strict")
        if status in ("A", "M"):
            if not relpath.endswith(".html"):
                excluded.append({"path": relpath, "status": status, "reason": "non-html"})
            elif relpath not in check.relpath_to_url:
                excluded.append({"path": relpath, "status": status, "reason": "noncanonical-html"})
            else:
                planned_urls_set.add(check.relpath_to_url[relpath])
        elif status == "D":
            excluded.append({"path": relpath, "status": status, "reason": "removed"})
        else:
            excluded.append({"path": relpath, "status": status, "reason": f"status-{status}"})

    ordered_urls = tuple(url for url in check.urls if url in planned_urls_set)
    ordered_relpaths = tuple(check.url_to_relpath[url] for url in ordered_urls)

    return PlanResult(
        before_sha=before_sha,
        after_sha=after_sha,
        urls=ordered_urls,
        relpaths=ordered_relpaths,
        excluded=tuple(excluded),
        note=JS_REVIEW_NOTE,
        check=check,
    )


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        return None


def default_http_get(url: str, timeout: int = 15) -> HttpResponse:
    opener = urllib.request.build_opener(_NoRedirectHandler())
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"User-Agent": "wristmark-seo-discovery/1.0"},
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            return HttpResponse(status=resp.getcode(), url=resp.geturl(), body=resp.read())
    except urllib.error.HTTPError as exc:
        return HttpResponse(status=exc.code, url=exc.geturl() or url, body=exc.read())


def default_http_post(url: str, payload: Dict[str, object], timeout: int = 15) -> HttpResponse:
    opener = urllib.request.build_opener(_NoRedirectHandler())
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "wristmark-seo-discovery/1.0",
        },
    )
    try:
        with opener.open(req, timeout=timeout) as resp:
            return HttpResponse(status=resp.getcode(), url=resp.geturl(), body=resp.read())
    except urllib.error.HTTPError as exc:
        return HttpResponse(status=exc.code, url=exc.geturl() or url, body=exc.read())


def _verify_live_response(
    url: str,
    expected_bytes: bytes,
    host: str,
    http_get: HttpGetFn,
    label: str,
) -> None:
    resp = http_get(url)
    if resp.status != 200:
        raise DiscoveryError(
            f"Live check failed for {label} ({url}): expected HTTP 200 with no redirect, got {resp.status}"
        )
    if resp.url != url:
        raise DiscoveryError(
            f"Live check failed for {label} ({url}): unexpected URL/redirect to {resp.url}"
        )
    parsed = urlsplit(resp.url)
    if parsed.scheme != "https" or parsed.netloc != host:
        raise DiscoveryError(
            f"Live check failed for {label} ({url}): host/scheme mismatch {resp.url}"
        )
    if resp.body != expected_bytes:
        raise DiscoveryError(
            f"Live check failed for {label} ({url}): body bytes do not exactly match git after commit"
        )


def submit_plan(
    root: Path = REPO_ROOT,
    before_ref: str = "",
    after_ref: str = "",
    confirm_published: str = "",
    host: str = SITE_HOST,
    key: str = INDEXNOW_KEY,
    endpoint: str = INDEXNOW_ENDPOINT,
    today: Optional[date] = None,
    http_get: Optional[HttpGetFn] = None,
    http_post: Optional[HttpPostFn] = None,
) -> SubmitResult:
    if not confirm_published:
        raise DiscoveryError(
            "--submit requires --confirm-published <EXACT_FULL_AFTER_SHA>"
        )

    plan = build_plan(
        root=root,
        before_ref=before_ref,
        after_ref=after_ref,
        host=host,
        key=key,
        today=today,
    )

    if confirm_published != plan.after_sha:
        raise DiscoveryError(
            f"--confirm-published must exactly match full after SHA {plan.after_sha}, got {confirm_published!r}"
        )

    root_resolved = Path(root).resolve()
    head_sha = resolve_commit(root_resolved, "HEAD")
    if plan.after_sha != head_sha:
        raise DiscoveryError(
            f"Refusing submit: after commit {plan.after_sha} does not match local HEAD {head_sha}"
        )

    for relpath in ("sitemap.xml", "sitemap.txt", plan.check.key_file):
        disk_bytes = _ensure_file_within_root(root_resolved, relpath, relpath).read_bytes()
        git_bytes = _git_show_bytes(root_resolved, plan.after_sha, relpath)
        if disk_bytes != git_bytes:
            raise DiscoveryError(
                f"Refusing submit: working tree {relpath} does not exactly match git commit {plan.after_sha}"
            )

    if not plan.urls:
        return SubmitResult(
            submitted=False,
            accepted=False,
            status=None,
            urls=(),
            message="No changed or newly added canonical HTML URLs; no IndexNow request sent.",
        )

    getter = http_get if http_get is not None else default_http_get
    poster = http_post if http_post is not None else default_http_post

    expected_key_bytes = _git_show_bytes(root_resolved, plan.after_sha, plan.check.key_file)
    _verify_live_response(
        plan.check.key_url,
        expected_key_bytes,
        host,
        getter,
        "IndexNow key file",
    )

    for url, relpath in zip(plan.urls, plan.relpaths):
        expected_page_bytes = _git_show_bytes(root_resolved, plan.after_sha, relpath)
        _verify_live_response(url, expected_page_bytes, host, getter, f"canonical page {relpath}")

    payload: Dict[str, object] = {
        "host": host,
        "key": key,
        "keyLocation": plan.check.key_url,
        "urlList": list(plan.urls),
    }

    try:
        resp = poster(endpoint, payload)
    except Exception as exc:
        raise DiscoveryError(
            f"IndexNow submission failed or outcome uncertain ({exc}); no retry attempted."
        ) from exc

    if resp.status not in (200, 202):
        raise DiscoveryError(
            f"IndexNow submission rejected or uncertain (HTTP {resp.status}); no retry attempted."
        )

    return SubmitResult(
        submitted=True,
        accepted=True,
        status=resp.status,
        urls=plan.urls,
        message=(
            f"IndexNow notification accepted (HTTP {resp.status}) for {len(plan.urls)} URL(s); "
            "this does NOT guarantee indexing."
        ),
    )


def plan_to_dict(plan: PlanResult) -> Dict[str, object]:
    return {
        "mode": "dry-run",
        "before": plan.before_sha,
        "after": plan.after_sha,
        "urlList": list(plan.urls),
        "excluded": list(plan.excluded),
        "submitted": False,
        "note": plan.note,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Validate sitemap/robots/IndexNow files, compute dry-run HTML URL plans, "
            "and optionally submit approved IndexNow notifications."
        )
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Validate sitemap.xml, sitemap.txt, robots.txt, and IndexNow key file (default).",
    )
    parser.add_argument("--before", metavar="SHA", help="Base commit ref for git diff plan.")
    parser.add_argument("--after", metavar="SHA", help="Target commit ref for git diff plan.")
    parser.add_argument(
        "--submit",
        action="store_true",
        help="POST approved plan to IndexNow (requires --confirm-published EXACT FULL after SHA).",
    )
    parser.add_argument(
        "--confirm-published",
        metavar="FULL_SHA",
        help="Exact full after commit SHA confirming live deployment before submission.",
    )
    parser.add_argument(
        "--format",
        choices=("json", "text"),
        default="json",
        help="Output format for dry-run plans (default: json).",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    has_before = args.before is not None
    has_after = args.after is not None

    try:
        if args.confirm_published and not args.submit:
            raise DiscoveryError("--confirm-published requires --submit")
        if args.submit and not args.confirm_published:
            raise DiscoveryError("--submit requires --confirm-published <EXACT_FULL_AFTER_SHA>")
        if has_before != has_after:
            raise DiscoveryError("Both --before and --after are required together")
        if args.submit and not (has_before and has_after):
            raise DiscoveryError("--submit requires --before and --after")

        if args.submit:
            result = submit_plan(
                root=REPO_ROOT,
                before_ref=args.before,
                after_ref=args.after,
                confirm_published=args.confirm_published,
            )
            print(
                json.dumps(
                    {
                        "mode": "submit",
                        "submitted": result.submitted,
                        "accepted": result.accepted,
                        "status": result.status,
                        "urlList": list(result.urls),
                        "message": result.message,
                        "note": JS_REVIEW_NOTE,
                    },
                    indent=2,
                )
            )
            return 0

        if has_before and has_after:
            plan = build_plan(root=REPO_ROOT, before_ref=args.before, after_ref=args.after)
            if args.format == "text":
                print(f"Dry-run plan: {plan.before_sha}..{plan.after_sha} (no network, not submitted)")
                if plan.urls:
                    for url in plan.urls:
                        print(f"  {url}")
                else:
                    print("  (no eligible HTML URLs; no submission needed)")
                print(f"Note: {plan.note}")
            else:
                print(json.dumps(plan_to_dict(plan), indent=2))
            return 0

        check = check_discovery(root=REPO_ROOT)
        print(
            f"OK: validated {len(check.urls)} canonical URL(s) in sitemap.xml/sitemap.txt, "
            f"robots.txt, and {check.key_file} (no network)."
        )
        return 0
    except DiscoveryError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
