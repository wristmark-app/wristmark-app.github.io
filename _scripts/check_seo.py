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
    "/watch-to-iphone-workflow.html": "watch-to-iphone-workflow.html",
    "/en/watch-to-iphone-workflow.html": "en/watch-to-iphone-workflow.html",
    "/support.html": "support.html",
    "/legal/accessibility.html": "legal/accessibility.html",
    "/legal/privacy.html": "legal/privacy.html",
    "/legal/terms.html": "legal/terms.html",
}
PAGE_LANGUAGES = {
    "/": "zh-Hans",
    "/watch-to-iphone-workflow.html": "zh-Hans",
    "/en/watch-to-iphone-workflow.html": "en",
    "/support.html": "en",
    "/legal/accessibility.html": "en",
    "/legal/privacy.html": "en",
    "/legal/terms.html": "en",
}
GUIDE_ROUTES = (
    "/watch-to-iphone-workflow.html",
    "/en/watch-to-iphone-workflow.html",
)
SITEMAP_NAMESPACE = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
ENGLISH_COPY_RESTRICTION = re.compile(r"[\u3400-\u9fff\uf900-\ufaff()（）]")
CHINESE_PARENTHETICAL_LATIN = re.compile(r"[（(][^）)]*[A-Za-z][^）)]*[）)]")
CROSS_PROMO_SCRIPT = "https://hddevteam.github.io/assets/js/cross-promo.js"
SUPPORT_ZH_TROUBLESHOOTING_HREF = "watch-to-iphone-workflow.html#faq"
SUPPORT_ZH_SECTIONS = {
    "intelligent-replace-zh": {
        "heading": "用于转录清理的智能替换",
        "child_tags": ["h2", "p", "ul", "p"],
    },
    "portable-backup-zh": {
        "heading": "如何导出便携备份",
        "child_tags": ["h2", "p", "ul"],
    },
}
HTML_VOID_ELEMENTS = frozenset(
    {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }
)


class SEOHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.html_lang = ""
        self.title_parts = []
        self.meta_by_name = {}
        self.meta_by_property = {}
        self.canonicals = []
        self.alternates = {}
        self.ids = set()
        self.script_sources = []
        self.link_hrefs = []
        self.h1_count = 0
        self.h3_count = 0
        self.images_without_alt = 0
        self.image_alts = []
        self.aria_labels = []
        self.data_labels = []
        self.app_icons = []
        self.visible_text_parts = []
        self.zh_hans_paragraphs = []
        self.target_zh_section_ids = {section_id: [] for section_id in SUPPORT_ZH_SECTIONS}
        self.target_zh_sections = {section_id: [] for section_id in SUPPORT_ZH_SECTIONS}
        self.app_links = []
        self.app_languages = []
        self.cross_promo_langs = []
        self.json_ld_parts = []
        self.site_nav_links = []
        self.data_workflow_guide_links = []
        self._in_title = False
        self._in_script = False
        self._in_style = False
        self._in_json_ld = False
        self._current_json_ld = []
        self._in_site_nav = False
        self._in_zh_p = False
        self._current_zh_p_links = []
        self._current_zh_p_text_indices = []
        self._current_zh_section = None
        self._target_tag_stack = []
        self._in_zh_section_h2 = False
        self._current_zh_section_h2_parts = []

    def handle_starttag(self, tag, raw_attrs):
        attrs = dict(raw_attrs)
        id_values = [value for name, value in raw_attrs if name == "id"]
        lang_values = [value for name, value in raw_attrs if name == "lang"]
        matched_target_ids = [value for value in id_values if value in SUPPORT_ZH_SECTIONS]
        element_id = attrs.get("id")
        for target_id in matched_target_ids:
            self.target_zh_section_ids[target_id].append((tag, attrs.get("lang", "")))

        if self._current_zh_section is not None:
            is_direct_child = len(self._target_tag_stack) == 1
            for lang_value in lang_values:
                if lang_value != "zh-Hans":
                    self._current_zh_section["mixed_lang_attrs"].append((tag, lang_value))
            if len(lang_values) > 1 or len(id_values) > 1:
                self._current_zh_section["malformed"] = True
            if tag in ("script", "style"):
                self._current_zh_section["has_script_or_style"] = True
            if matched_target_ids:
                self._current_zh_section["malformed"] = True
            if is_direct_child:
                self._current_zh_section["child_tags"].append(tag)
                if tag == "h2":
                    self._in_zh_section_h2 = True
                    self._current_zh_section_h2_parts = []
            if tag not in HTML_VOID_ELEMENTS:
                self._target_tag_stack.append(tag)
        elif tag == "section" and matched_target_ids:
            self._current_zh_section = {
                "id": matched_target_ids[0],
                "lang": attrs.get("lang", ""),
                "closed": False,
                "malformed": len(id_values) > 1 or len(lang_values) > 1,
                "text_indices": [],
                "child_tags": [],
                "heading_texts": [],
                "mixed_lang_attrs": [],
                "has_script_or_style": False,
            }
            self._target_tag_stack = [tag]
            self._in_zh_section_h2 = False
            self._current_zh_section_h2_parts = []

        if tag == "html":
            self.html_lang = attrs.get("lang", "")
        elif tag == "nav":
            self._in_site_nav = attrs.get("id") == "site-nav"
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
        elif tag == "link":
            rels = attrs.get("rel", "").lower().split()
            if "canonical" in rels:
                self.canonicals.append(attrs.get("href", ""))
            if "alternate" in rels and attrs.get("hreflang"):
                self.alternates.setdefault(attrs["hreflang"], []).append(attrs.get("href", ""))
        elif tag == "p" and self._current_zh_section is None:
            if self._in_zh_p:
                self._in_zh_p = False
                self._current_zh_p_links = []
                self._current_zh_p_text_indices = []
            if attrs.get("lang") == "zh-Hans":
                self._in_zh_p = True
                self._current_zh_p_links = []
                self._current_zh_p_text_indices = []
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

        if tag == "a":
            if self._in_zh_p:
                self._current_zh_p_links.append(attrs.get("href", ""))
            if attrs.get("href"):
                href = attrs["href"]
                self.link_hrefs.append(href)
                if self._in_site_nav:
                    self.site_nav_links.append((href, attrs.get("aria-current", "")))
                if "data-workflow-guide-link" in attrs:
                    self.data_workflow_guide_links.append(href)
        if "data-app-directory-link" in attrs:
            self.app_links.append(
                (
                    attrs.get("href", ""),
                    attrs.get("data-app-url-zh", ""),
                    attrs.get("data-app-url-en", ""),
                )
            )

        if attrs.get("aria-label"):
            self.aria_labels.append(attrs["aria-label"])
        if attrs.get("data-label"):
            self.data_labels.append(attrs["data-label"])
        if element_id:
            self.ids.add(element_id)
            if element_id == "hddevteam-cross-promo":
                self.cross_promo_langs.append(attrs.get("data-lang", ""))
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self._in_json_ld = True
            self._current_json_ld = []

    def handle_data(self, data):
        if self._in_title:
            self.title_parts.append(data)
        if self._in_json_ld:
            self._current_json_ld.append(data)
        if not self._in_script and not self._in_style:
            text_index = len(self.visible_text_parts)
            if self._in_zh_p:
                self._current_zh_p_text_indices.append(text_index)
            if self._current_zh_section is not None:
                self._current_zh_section["text_indices"].append(text_index)
                if self._in_zh_section_h2:
                    self._current_zh_section_h2_parts.append(data)
            self.visible_text_parts.append(data)

    def handle_startendtag(self, tag, raw_attrs):
        id_values = [value for name, value in raw_attrs if name == "id"]
        is_target_section = tag == "section" and any(
            value in SUPPORT_ZH_SECTIONS for value in id_values
        )
        self.handle_starttag(tag, raw_attrs)
        if is_target_section or (
            self._current_zh_section is not None and tag not in HTML_VOID_ELEMENTS
        ):
            if self._current_zh_section is not None:
                self._current_zh_section["malformed"] = True
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if self._current_zh_section is not None:
            if tag == "h2" and self._in_zh_section_h2:
                self._current_zh_section["heading_texts"].append(
                    "".join(self._current_zh_section_h2_parts).strip()
                )
                self._in_zh_section_h2 = False
                self._current_zh_section_h2_parts = []
            if self._target_tag_stack and self._target_tag_stack[-1] == tag:
                self._target_tag_stack.pop()
                if not self._target_tag_stack:
                    self._current_zh_section["closed"] = True
                    self.target_zh_sections[self._current_zh_section["id"]].append(
                        self._current_zh_section
                    )
                    self._current_zh_section = None
            elif tag not in HTML_VOID_ELEMENTS:
                self._current_zh_section["malformed"] = True
                if tag == "section" and "section" in self._target_tag_stack:
                    while self._target_tag_stack:
                        if self._target_tag_stack.pop() == "section":
                            break
                    if not self._target_tag_stack:
                        self.target_zh_sections[self._current_zh_section["id"]].append(
                            self._current_zh_section
                        )
                        self._current_zh_section = None

        if tag == "p" and self._in_zh_p:
            self.zh_hans_paragraphs.append(
                {
                    "links": self._current_zh_p_links,
                    "text_indices": self._current_zh_p_text_indices,
                }
            )
            self._in_zh_p = False
            self._current_zh_p_links = []
            self._current_zh_p_text_indices = []
        elif tag == "title":
            self._in_title = False
        elif tag == "style":
            self._in_style = False
        elif tag == "script":
            self._in_script = False
            if self._in_json_ld:
                self.json_ld_parts.append("".join(self._current_json_ld))
                self._in_json_ld = False
                self._current_json_ld = []
        elif tag == "nav" and self._in_site_nav:
            self._in_site_nav = False

    def close(self):
        super().close()
        if self._current_zh_section is not None:
            self._current_zh_section["malformed"] = True
            self.target_zh_sections[self._current_zh_section["id"]].append(
                self._current_zh_section
            )
            self._current_zh_section = None
            self._target_tag_stack = []
            self._in_zh_section_h2 = False
            self._current_zh_section_h2_parts = []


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


def extract_json_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from extract_json_strings(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if not key.startswith("@"):
                yield from extract_json_strings(item)


def exempt_zh_section_text_indices(filename, page, section_id, schema):
    matching_ids = page.target_zh_section_ids[section_id]
    matching_sections = page.target_zh_sections[section_id]
    if not matching_ids:
        return set()
    require(
        len(matching_ids) == 1,
        f"{filename} may contain at most one element with id {section_id}",
    )
    require(
        len(matching_sections) == 1,
        f"{filename} #{section_id} must be a single <section> element",
    )
    section = matching_sections[0]
    require(
        section["closed"] and not section["malformed"],
        f"{filename} #{section_id} section is malformed or unclosed",
    )
    require(
        section["lang"] == "zh-Hans",
        f'{filename} #{section_id} section must declare lang="zh-Hans"',
    )
    require(
        not section["mixed_lang_attrs"],
        f"{filename} #{section_id} must not contain mixed lang attributes",
    )
    require(
        not section["has_script_or_style"],
        f"{filename} #{section_id} must not contain script or style tags",
    )
    require(
        section["heading_texts"] == [schema["heading"]],
        f"{filename} #{section_id} must contain the expected Chinese heading",
    )
    require(
        section["child_tags"] == schema["child_tags"],
        f"{filename} #{section_id} must contain only the scoped heading, paragraphs, and list",
    )
    return set(section["text_indices"])


def exempt_zh_hans_text_indices(filename, page):
    if filename != "support.html":
        return set()
    matching = [
        paragraph
        for paragraph in page.zh_hans_paragraphs
        if paragraph["links"] == [SUPPORT_ZH_TROUBLESHOOTING_HREF]
    ]
    require(
        len(matching) <= 1,
        f"{filename} may contain at most one zh-Hans troubleshooting paragraph",
    )
    exempt_indices = set(matching[0]["text_indices"]) if matching else set()
    for section_id, schema in SUPPORT_ZH_SECTIONS.items():
        exempt_indices.update(
            exempt_zh_section_text_indices(filename, page, section_id, schema)
        )
    return exempt_indices


def check_page(route, filename):
    path = ROOT / filename
    require(path.is_file(), f"missing page {filename}")
    page = parse_page(path)
    canonical = expected_canonical(route)
    expected_lang = PAGE_LANGUAGES[route]

    require(page.html_lang == expected_lang, f"{filename} has the wrong language tag")
    viewport = page.meta_by_name.get("viewport", "").lower()
    require("user-scalable=no" not in viewport, f"{filename} viewport must allow user zoom")
    require("maximum-scale=1.0" not in viewport, f"{filename} viewport must not cap zoom")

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
    expected_locale = "zh_CN" if expected_lang == "zh-Hans" else "en_US"
    require(page.meta_by_property["og:locale"] == expected_locale, f"{filename} og:locale should be {expected_locale}")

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

    json_ld_docs = [json.loads(part) for part in page.json_ld_parts]

    if expected_lang == "en":
        exempt_indices = exempt_zh_hans_text_indices(filename, page)
        checked_visible_text = [
            text
            for index, text in enumerate(page.visible_text_parts)
            if index not in exempt_indices
        ]
        json_ld_strings = [
            text
            for doc in json_ld_docs
            for text in extract_json_strings(doc)
        ]
        english_copy = "\n".join(
            [
                title,
                description,
                *page.meta_by_name.values(),
                *page.meta_by_property.values(),
                *checked_visible_text,
                *page.image_alts,
                *page.aria_labels,
                *page.data_labels,
                *json_ld_strings,
            ]
        )
        require(
            not ENGLISH_COPY_RESTRICTION.search(english_copy),
            f"{filename} English content contains CJK text or parentheses",
        )
    elif filename == "watch-to-iphone-workflow.html":
        zh_json_ld_strings = [
            text
            for doc in json_ld_docs
            for text in extract_json_strings(doc)
        ]
        zh_copy = "\n".join(
            [
                title,
                description,
                *page.meta_by_name.values(),
                *page.meta_by_property.values(),
                *page.visible_text_parts,
                *page.image_alts,
                *page.aria_labels,
                *zh_json_ld_strings,
            ]
        )
        require(
            not CHINESE_PARENTHETICAL_LATIN.search(zh_copy),
            f"{filename} Chinese content must not wrap English brand names or terms in parentheses",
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


def check_bilingual_workflow_guides(pages):
    expected_alternates = {
        "zh-Hans": [expected_canonical("/watch-to-iphone-workflow.html")],
        "en": [expected_canonical("/en/watch-to-iphone-workflow.html")],
        "x-default": [expected_canonical("/watch-to-iphone-workflow.html")],
    }
    expected_switch_hrefs = {
        "/watch-to-iphone-workflow.html": "en/watch-to-iphone-workflow.html",
        "/en/watch-to-iphone-workflow.html": "../watch-to-iphone-workflow.html",
    }

    for route in GUIDE_ROUTES:
        page = pages[route]
        filename = PAGES[route]
        expected_lang = PAGE_LANGUAGES[route]
        canonical = expected_canonical(route)
        expected_nav_route = (
            "/watch-to-iphone-workflow.html"
            if route == "/watch-to-iphone-workflow.html"
            else "/en/watch-to-iphone-workflow.html"
        )

        require(page.alternates == expected_alternates, f"{filename} hreflang alternates are incomplete or mismatched")
        require(
            expected_switch_hrefs[route] in page.link_hrefs,
            f"{filename} is missing in-page language switch link to {expected_switch_hrefs[route]}",
        )
        require(
            any(href == expected_nav_route and aria_current == "page" for href, aria_current in page.site_nav_links),
            f"{filename} site navigation is missing the current-page User Guide link",
        )
        require("hddevteam-cross-promo" in page.ids, f"{filename} is missing HDDevTeam cross-promo nav")
        require(page.cross_promo_langs == [expected_lang], f"{filename} cross-promo data-lang should be {expected_lang}")
        require(CROSS_PROMO_SCRIPT in page.script_sources, f"{filename} is missing cross-promo script")

        visible_text = " ".join(page.visible_text_parts)
        if expected_lang == "zh-Hans":
            require(
                "主 App 支持 iOS 18.0" in visible_text,
                f"{filename} must state that the main app supports iOS 18.0",
            )
            require(
                "iOS 26.0 及以上额外启用" in visible_text and "录后转写" in visible_text,
                f"{filename} must distinguish iOS 26 live recording from iOS 18 post-recording transcription",
            )
            require(
                "云端配置" in visible_text and "数据共享" in visible_text and "至少两场" in visible_text,
                f"{filename} must state cross-meeting review's meeting, consent, and cloud configuration requirements",
            )
            require(
                "需 iOS 26.0" not in visible_text and "全流程必须 iOS 26" not in visible_text,
                f"{filename} must not imply that the full app workflow requires iOS 26",
            )
        else:
            visible_text_lower = visible_text.lower()
            require(
                "main app supports ios 18.0" in visible_text_lower,
                f"{filename} must state that the main app supports iOS 18.0",
            )
            require(
                "ios 26.0 and later additionally enable" in visible_text_lower and "post-recording" in visible_text_lower,
                f"{filename} must distinguish iOS 26 live recording from iOS 18 post-recording transcription",
            )
            require(
                "at least two" in visible_text_lower
                and "data-sharing" in visible_text_lower
                and "cloud configuration" in visible_text_lower,
                f"{filename} must state cross-meeting review's meeting, consent, and cloud configuration requirements",
            )
            require(
                "requires ios 26.0" not in visible_text_lower
                and "full workflow requires ios 26" not in visible_text_lower,
                f"{filename} must not imply that the full app workflow requires iOS 26",
            )
        require("cloudModelRequired" in visible_text,
                f"{filename} must state that Local AI routes cannot satisfy cross-meeting review")

        documents = [json.loads(part) for part in page.json_ld_parts]
        graph = [item for document in documents for item in document.get("@graph", [])]
        types = {item.get("@type") for item in graph}
        require(
            {"Article", "HowTo", "FAQPage"}.issubset(types),
            f"{filename} JSON-LD must include Article, HowTo, and FAQPage",
        )
        for item in graph:
            require(
                not {"offers", "aggregateRating", "price"} & item.keys(),
                f"{filename} JSON-LD must not add unverified price or rating data",
            )
            if "inLanguage" in item:
                require(item["inLanguage"] == expected_lang, f"{filename} JSON-LD inLanguage mismatch")
        article = next(item for item in graph if item.get("@type") == "Article")
        require(article.get("url") == canonical, f"{filename} Article JSON-LD url mismatch")
        howto = next(item for item in graph if item.get("@type") == "HowTo")
        require(len(howto.get("step", [])) >= 4, f"{filename} HowTo JSON-LD should include complete steps")
        faq = next(item for item in graph if item.get("@type") == "FAQPage")
        require(len(faq.get("mainEntity", [])) >= 4, f"{filename} FAQPage JSON-LD should include verified questions")

    index_page = pages["/"]
    require(
        "watch-to-iphone-workflow.html" in [href for href, _ in index_page.site_nav_links],
        "index.html site navigation must link to watch-to-iphone-workflow.html",
    )
    require(
        "watch-to-iphone-workflow.html" in index_page.data_workflow_guide_links,
        "index.html User Guide link must use the workflow guide language-switch mechanism",
    )
    main_js = (ROOT / "js" / "main.js").read_text(encoding="utf-8")
    require(
        'zh: "watch-to-iphone-workflow.html"' in main_js
        and 'en: "en/watch-to-iphone-workflow.html"' in main_js,
        "workflowGuideLinks must contain the correct Chinese and English guide URLs",
    )
    require(
        "en/watch-to-iphone-workflow.html" in pages["/support.html"].link_hrefs,
        "support.html must link to en/watch-to-iphone-workflow.html",
    )


def main():
    pages = {route: check_page(route, filename) for route, filename in PAGES.items()}
    home = pages["/"]
    require(
        home.meta_by_name.get("google-site-verification"),
        "Google verification meta tag is missing",
    )
    require(home.meta_by_name.get("msvalidate.01"), "Bing verification meta tag is missing")

    check_app_directory()
    check_sitemap()
    check_structured_data(home)
    check_bilingual_workflow_guides(pages)
    print(f"SEO checks passed for {len(PAGES)} pages, six static app links, bilingual guide links, and cross-promo coexistence.")


if __name__ == "__main__":
    main()
