# wristmark-app.github.io

## Other apps directory

The bilingual app catalog and official icon sources are maintained in
`_data/other-apps.json`. The local, optimized PNG icons live in `assets/apps/`.
Regenerate the crawlable static app cards after editing the catalog:

```sh
python3 _scripts/generate_app_directory.py
```

Verify SEO metadata, sitemap coverage, and the generated cards with:

```sh
python3 _scripts/check_seo.py
python3 _scripts/generate_app_directory.py --check
```

Generated cards remain in `index.html` so crawlers can see the links without
running JavaScript.

## Local preview and responsive testing

This is a static site with no existing development-server command. Preview it
locally with:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```

Open `http://127.0.0.1:8000/` in the local browser. Use browser or simulator
device emulation for responsive checks; do not expose the server for a phone to
reach it over Wi-Fi. Bind preview servers only to loopback (`127.0.0.1` or
`::1`). Never bind to `0.0.0.0`, `::`, or a LAN interface, and do not use
tunnels or port forwarding. Stop the local server with Ctrl+C as soon as
testing is finished.

## Sitemap parity and IndexNow discovery

`sitemap.xml` and `sitemap.txt` list the same canonical HTTPS URLs in the same
order, and `robots.txt` references both sitemaps. `d4743a202ee33c43d38d548f6af01e8e.txt`
is the existing public IndexNow ownership verification file (not a credential);
keep it unchanged.

Validate local discovery files (no network):

```sh
python3 _scripts/seo_discovery.py --check
python3 -m unittest _scripts/test_seo_discovery.py
```

Compute a dry-run URL plan from git history (no network):

```sh
python3 _scripts/seo_discovery.py --before <BEFORE_SHA> --after <AFTER_SHA>
```

Only changed or newly added canonical `.html` files are planned; unchanged,
removed, noncanonical, and non-HTML changes (such as sitemap, key, or script
updates) are excluded. JS-only page updates are deliberately not guessed and
require a manual, separately approved review.

Manual post-deploy IndexNow submission (not an automated workflow or cron)
requires explicit approval, both flags, and the exact full 40-character
`after` commit SHA matching local `HEAD` and the live published bytes:

```sh
python3 _scripts/seo_discovery.py \
  --before <BEFORE_SHA> \
  --after <EXACT_FULL_AFTER_SHA> \
  --submit \
  --confirm-published <EXACT_FULL_AFTER_SHA>
```

Before posting to `https://api.indexnow.org/indexnow`, the script verifies the
live key file and each planned canonical page return HTTP 200 with no redirect,
same HTTPS host, and bytes identical to the `after` commit. HTTP `200`/`202`
means notification accepted, not guaranteed indexing. There is no automatic
retry on failure or uncertain outcome.