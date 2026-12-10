#!/usr/bin/env python3
"""Generate crawlable app-directory markup from the shared JSON catalog."""

import argparse
import html
import json
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "_data" / "other-apps.json"
INDEX_PATH = ROOT / "index.html"
START_MARKER = "<!-- APP DIRECTORY GENERATED START -->"
END_MARKER = "<!-- APP DIRECTORY GENERATED END -->"
LANGUAGES = ("zh", "en")


def escape(value):
    return html.escape(value, quote=True)


def load_apps():
    apps = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    if not isinstance(apps, list) or len(apps) != 6:
        raise ValueError("The app catalog must contain exactly six products.")

    ids = set()
    for app in apps:
        app_id = app["id"]
        if app_id in ids or app_id == "wristmark":
            raise ValueError(f"Invalid or duplicate app id: {app_id}")
        ids.add(app_id)

        for field in ("name", "description", "url"):
            for language in LANGUAGES:
                value = app[field][language]
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Missing {language} {field} for {app_id}.")

        source = urlparse(app["iconSource"])
        if source.scheme != "https" or not source.netloc:
            raise ValueError(f"Invalid official icon source for {app_id}.")

        icon = app["icon"]
        icon_path = urlparse(icon)
        if (
            icon_path.scheme
            or icon_path.netloc
            or not icon_path.path.startswith("/assets/apps/")
            or ".." in Path(icon_path.path).parts
        ):
            raise ValueError(f"App icon must be a local assets/apps path for {app_id}.")
        if not (ROOT / icon_path.path.lstrip("/")).is_file():
            raise ValueError(f"Missing local app icon for {app_id}: {icon}")

        for url in app["url"].values():
            parsed = urlparse(url)
            if parsed.scheme != "https" or not parsed.netloc:
                raise ValueError(f"Invalid app URL for {app_id}: {url}")

    return apps


def render_language_text(language, value):
    hidden = " hidden" if language != "zh" else ""
    language_tag = "zh-Hans" if language == "zh" else "en"
    return (
        f'<span lang="{language_tag}" data-app-language="{language}"{hidden}>'
        f"{escape(value)}</span>"
    )


def render_app(app):
    name_zh = app["name"]["zh"]
    name_en = app["name"]["en"]
    icon = escape(app["icon"])
    url_zh = app["url"]["zh"]
    url_en = app["url"]["en"]

    return "\n".join(
        [
            '      <li class="app-directory-item">',
            '        <div class="app-directory-identity">',
            (
                f'          <img class="app-directory-icon" src="{icon}" alt="" '
                'width="56" height="56" loading="lazy" decoding="async" data-app-icon>'
            ),
            "          <div>",
            "            <h3>",
            f"              {render_language_text('zh', name_zh)}",
            f"              {render_language_text('en', name_en)}",
            "            </h3>",
            "            <p>",
            f"              {render_language_text('zh', app['description']['zh'])}",
            f"              {render_language_text('en', app['description']['en'])}",
            "            </p>",
            "          </div>",
            "        </div>",
            (
                f'        <a class="app-directory-link" href="{escape(url_zh)}" '
                f'data-app-directory-link data-app-url-zh="{escape(url_zh)}" '
                f'data-app-url-en="{escape(url_en)}">'
            ),
            "          "
            + render_language_text("zh", f"访问{name_zh}官网"),
            "          "
            + render_language_text("en", f"Visit {name_en}"),
            "        </a>",
            "      </li>",
        ]
    )


def render_directory(apps):
    return "\n".join(render_app(app) for app in apps)


def update_index(apps, check_only):
    source = INDEX_PATH.read_text(encoding="utf-8")
    if source.count(START_MARKER) != 1 or source.count(END_MARKER) != 1:
        raise ValueError("Expected exactly one app-directory marker pair in index.html.")

    start = source.index(START_MARKER) + len(START_MARKER)
    end = source.index(END_MARKER)
    if start >= end:
        raise ValueError("App-directory markers are out of order.")

    replacement = "\n" + render_directory(apps) + "\n      "
    generated = source[:start] + replacement + source[end:]
    if check_only:
        if generated != source:
            raise SystemExit("Generated app directory is stale; run the generator.")
        return

    if generated != source:
        INDEX_PATH.write_text(generated, encoding="utf-8")
        print("Updated the static app directory in index.html.")
    else:
        print("The static app directory is already up to date.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Fail if index.html does not match the app catalog.",
    )
    args = parser.parse_args()
    update_index(load_apps(), args.check)


if __name__ == "__main__":
    main()
