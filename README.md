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