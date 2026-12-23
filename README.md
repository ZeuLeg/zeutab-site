# ZeuTab Site

Static, dependency-free website and privacy policy for ZeuTab, hosted with GitHub Pages at https://zeutab.zeuleg.dev/.

| Route | Language |
| --- | --- |
| `/` | English |
| `/privacy/` | English privacy policy (Chrome Web Store URL; keep stable) |
| `/tr/` | Turkish |
| `/tr/privacy/` | Turkish privacy policy |
| `/guide/` | English usage guide |
| `/tr/guide/` | Turkish usage guide |

Each page has a canonical URL, reciprocal language alternatives, and a plain HTML language switch. Keep both policy translations aligned whenever data practices change. The policy covers the [public ZeuTab extension](https://chromewebstore.google.com/detail/zeutab/ledajppmmfoidadoeiemakaahiecabdc) (1.2.0 and later), distinct from earlier private test versions. The static source includes only a small first-party demonstration script on the homepages. The demo uses simulated tabs in memory and does not access browser tabs, persist state, or make network requests. The source does not insert cookies, analytics, remote fonts or remotely loaded assets. The deployed website is delivered through Cloudflare with Web Analytics and email-address protection, independently of the extension. Both privacy-policy locales describe these website features. Keep the source free of any manually inserted duplicate analytics beacon.

## Preview and check

Run from the repository root:

```sh
python3 scripts/check_site.py
python3 -m http.server 8000
```

Visit http://localhost:8000/ and check all six routes, both color schemes, and narrow/mobile viewports.

When changing `styles.css`, update the `?v=` parameter in all six HTML files to the first 12 hexadecimal characters of its SHA-256 digest. The site check rejects stale versions.

## Deploy

GitHub Pages publishes from `main` (root). Preserve CNAME and HTTPS configuration.
