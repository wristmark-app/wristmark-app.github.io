#!/usr/bin/env python3
"""Check static SEO metadata, app-directory output, and crawl discovery."""

import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://wristmark-app.github.io"
PAGES = {
    "/": "index.html",
    "/support.html": "support.html",
    "/legal/accessibility.html": "legal/accessibility.html",
    "/legal/privacy.html": "legal/privacy.html",
    "/legal/terms.html": "legal/terms.html",
}
PAGE_LANGUAGES = {
    "/": "zh-Hans",
    "/support.html": "en",
    "/legal/accessibility.html": "en",
    "/legal/privacy.html": "en",
    "/legal/terms.html": "en",
}
SITEMAP_NAMESPACE = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ENGLISH_COPY_RESTRICTION = re.compile(r"[\u3400-\u9fff\uf900-\ufaff()（）]")
CROSS_PROMO_SCRIPT = "https://hddevteam.github.io/assets/js/cross-promo.js"


class SEOHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.html_lang = ""
        self.title_parts = []
        self.meta_by_name = {}
        self.meta_by_property = {}
        self.canonicals = []
        self.ids = set()
        self.script_sources = []
        self.h1_count = 0
        self.h3_count = 0
        self.images_without_alt = 0
        self.image_alts = []
        self.app_icons = []
        self.visible_text_parts = []
        self.app_links = []
        self.app_languages = []
        self.json_ld_parts = []
        self._in_title = False
        self._in_script = False
        self._in_style = False
        self._in_json_ld = False
        self._current_json_ld = []

    def handle_starttag(self, tag, raw_attrs):
        attrs = dict(raw_attrs)
        if tag == "html":
            self.html_lang = attrs.get("lang", "")
        elif tag == "title":
            self._in_title = True
        elif tag == "style":
            self._in_style = True
        elif tag == "script":
            self._in_script = True
            if attrs.get("src"):
                self.script_sources.append(attrs["src"])
        elif tag == "meta":
            name = attrs.get("name")
            prop = attrs.get("property")
            if name:
                self.meta_by_name[name.lower()] = attrs.get("content", "")
            if prop:
                self.meta_by_property[prop.lower()] = attrs.get("content", "")
        elif tag == "link" and "canonical" in attrs.get("rel", "").lower().split():
            self.canonicals.append(attrs.get("href", ""))
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "h3":
            self.h3_count += 1
        elif tag == "img":
            alt = attrs.get("alt", "")
            self.image_alts.append(alt)
            if "data-app-icon" in attrs:
                self.app_icons.append(
                    (
                        attrs.get("src", ""),
                        alt,
                        attrs.get("width", ""),
                        attrs.get("height", ""),
                        attrs.get("loading", ""),
                        attrs.get("decoding", ""),
                    )
                )
            elif not alt.strip():
                self.images_without_alt += 1
        elif "data-app-language" in attrs:
            self.app_languages.append(attrs["data-app-language"])
        elif "data-app-directory-link" in attrs:
            self.app_links.append(
                (
                    attrs.get("href", ""),
                    attrs.get("data-app-url-zh", ""),
                    attrs.get("data-app-url-en", ""),
                )
            )

        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self._in_json_ld = True
            self._current_json_ld = []

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        if self._in_json_ld:
            self._current_json_ld.append(data)
        if not self._in_script and not self._in_style:
            self.visible_text_parts.append(data)

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "style":
            self._in_style = False
        elif tag == "script":
            self._in_script = False
            if self._in_json_ld:
                self.json_ld_parts.append("".join(self._current_json_ld))
                self._in_json_ld = False
                self._current_json_ld = []


def require(condition, message):
    if not condition:
        raise SystemExit(f"SEO check failed: {message}")


def parse_page(path):
    parser = SEOHTMLParser()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    return parser


def expected_canonical(route):
    return f"{BASE_URL}{route}" if route != "/" else f"{BASE_URL}/"


def check_page(route, filename):
    path = ROOT / filename
    require(path.is_file(), f"missing page {filename}")
    page = parse_page(path)
    canonical = expected_canonical(route)

    require(page.html_lang == PAGE_LANGUAGES[route], f"{filename} has the wrong language tag")
    title = "".join(page.title_parts).strip()
    description = page.meta_by_name.get("description", "").strip()
    require(title, f"{filename} has no title")
    require(description, f"{filename} has no description")
    require(page.canonicals == [canonical], f"{filename} canonical should be {canonical}")
    require(page.h1_count == 1, f"{filename} should have exactly one H1")
    require(page.images_without_alt == 0, f"{filename} has an image without alt text")

    expected_properties = (
        "og:type",
        "og:site_name",
        "og:title",
        "og:description",
        "og:url",
        "og:image",
        "og:image:alt",
        "og:locale",
    )
    for prop in expected_properties:
        require(page.meta_by_property.get(prop, "").strip(), f"{filename} is missing {prop}")
    require(page.meta_by_property["og:url"] == canonical, f"{filename} og:url does not match canonical")
    require(page.meta_by_property["og:title"] == title, f"{filename} og:title does not match its title")

    expected_twitter = (
        "twitter:card",
        "twitter:title",
        "twitter:description",
        "twitter:image",
        "twitter:image:alt",
    )
    for name in expected_twitter:
        require(page.meta_by_name.get(name, "").strip(), f"{filename} is missing {name}")
    require(page.meta_by_name["twitter:title"] == title, f"{filename} Twitter title does not match its title")

    og_image = page.meta_by_property["og:image"]
    image_path = urlparse(og_image)
    require(image_path.scheme == "https" and image_path.netloc, f"{filename} og:image must be absolute HTTPS")
    require(page.meta_by_name["twitter:image"] == og_image, f"{filename} Twitter and Open Graph images differ")
    require((ROOT / image_path.path.lstrip("/")).is_file(), f"{filename} social image does not exist locally")

    if filename != "index.html":
        english_copy = "\n".join(
            [
                title,
                description,
                *page.meta_by_name.values(),
                *page.meta_by_property.values(),
                *page.visible_text_parts,
                *page.image_alts,
            ]
        )
        require(
            not ENGLISH_COPY_RESTRICTION.search(english_copy),
            f"{filename} English content contains CJK text or parentheses",
        )
    return page


def check_app_directory():
    apps = json.loads((ROOT / "_data" / "other-apps.json").read_text(encoding="utf-8"))
    page = parse_page(ROOT / "index.html")
    for app in apps:
        require(
            not re.search(r"[()（）]", app["name"]["zh"]),
            f"{app['id']} Chinese name should not append its English name in parentheses",
        )
        for field in ("name", "description"):
            value = app[field]["en"]
            require(
                not ENGLISH_COPY_RESTRICTION.search(value),
                f"{app['id']} English {field} contains CJK text or parentheses",
            )

    require(len(apps) == 6, "app catalog should contain six other products")
    expected_links = [
        (app["url"]["zh"], app["url"]["zh"], app["url"]["en"])
        for app in apps
    ]
    require(page.app_links == expected_links, "static homepage app links do not match the catalog")

    expected_icons = [
        (app["icon"], "", "56", "56", "lazy", "async")
        for app in apps
    ]
    require(page.app_icons == expected_icons, "static app icons do not match the local icon catalog")
    for app in apps:
        icon_path = ROOT / app["icon"].lstrip("/")
        require(icon_path.is_file(), f"missing local icon for {app['id']}")
        data = icon_path.read_bytes()
        require(data.startswith(b"\x89PNG\r\n\x1a\n"), f"{app['id']} icon is not PNG")
        require(len(data) <= 50_000, f"{app['id']} icon is not optimized")
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        require(width == 128 and height == 128, f"{app['id']} icon should be 128 by 128 pixels")

        source = urlparse(app["iconSource"])
        require(source.scheme == "https" and source.netloc, f"invalid official icon source for {app['id']}")

    require(page.h3_count >= len(apps), "each app directory entry needs an H3 name")
    require(page.app_languages.count("zh") == len(apps) * 3, "Chinese app names, descriptions, or link labels are missing")
    require(page.app_languages.count("en") == len(apps) * 3, "English app names, descriptions, or link labels are missing")
    require("hddevteam-cross-promo" in page.ids, "homepage HDDevTeam cross-promo nav was removed")
    require(CROSS_PROMO_SCRIPT in page.script_sources, "homepage cross-promo script was removed")

    subprocess.run(
        [sys.executable, str(ROOT / "_scripts" / "generate_app_directory.py"), "--check"],
        cwd=ROOT,
        check=True,
    )
    return page


def check_sitemap():
    sitemap_path = ROOT / "sitemap.xml"
    require(sitemap_path.is_file(), "sitemap.xml is missing")
    root = ET.parse(sitemap_path).getroot()
    sitemap_urls = [
        element.text
        for element in root.findall(f".//{SITEMAP_NAMESPACE}loc")
    ]
    expected_urls = [expected_canonical(route) for route in PAGES]
    require(sitemap_urls == expected_urls, "sitemap URLs do not match the canonical site pages")

    html_files = {
        path.relative_to(ROOT).as_posix()
        for path in ROOT.rglob("*.html")
        if not any(part.startswith(".") for part in path.relative_to(ROOT).parts)
    }
    require(html_files == set(PAGES.values()), "sitemap does not cover every static HTML page")

    robots_path = ROOT / "robots.txt"
    require(robots_path.is_file(), "robots.txt is missing")
    robots = robots_path.read_text(encoding="utf-8")
    require("User-agent: *" in robots and "Allow: /" in robots, "robots.txt should allow public pages")
    require(f"Sitemap: {BASE_URL}/sitemap.xml" in robots, "robots.txt does not reference the sitemap")


def check_structured_data(index_page):
    documents = [json.loads(part) for part in index_page.json_ld_parts]
    graph = [item for document in documents for item in document.get("@graph", [])]
    types = {item.get("@type") for item in graph}
    require("WebSite" in types and "SoftwareApplication" in types, "homepage JSON-LD must describe WebSite and SoftwareApplication")

    app = next(item for item in graph if item.get("@type") == "SoftwareApplication")
    require(app.get("url") == f"{BASE_URL}/", "SoftwareApplication URL is incorrect")
    require(not {"offers", "aggregateRating", "price"} & app.keys(), "do not add unverified price or rating data")


def main():
    pages = {route: check_page(route, filename) for route, filename in PAGES.items()}
    home = pages["/"]
    require(
        "user-scalable=no" not in home.meta_by_name.get("viewport", "").lower(),
        "homepage viewport must allow user zoom",
    )
    require(
        "maximum-scale=1.0" not in home.meta_by_name.get("viewport", "").lower(),
        "homepage viewport must not cap zoom",
    )
    require(
        home.meta_by_name.get("google-site-verification"),
        "Google verification meta tag is missing",
    )
    require(home.meta_by_name.get("msvalidate.01"), "Bing verification meta tag is missing")

    check_app_directory()
    check_sitemap()
    check_structured_data(home)
    print(f"SEO checks passed for {len(PAGES)} pages, six static app links, and cross-promo coexistence.")


if __name__ == "__main__":
    main()
