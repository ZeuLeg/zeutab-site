# ZeuTab Site

Static, dependency-free website and privacy policy for ZeuTab, hosted with GitHub Pages at https://zeutab.zeuleg.dev/.

| Route | Language |
| --- | --- |
| `/` | English |
| `/privacy/` | English privacy policy (Chrome Web Store URL; keep stable) |
| `/tr/` | Turkish |
| `/tr/privacy/` | Turkish privacy policy |

Each page has a canonical URL, reciprocal language alternatives, and a plain HTML language switch. Keep both policy translations aligned whenever data practices change. The policy distinguishes [ZeuTab 1.2.0 on the Chrome Web Store](https://chromewebstore.google.com/detail/zeutab/ledajppmmfoidadoeiemakaahiecabdc) from earlier trusted-tester versions. There are no scripts, cookies, analytics, remote fonts, or remotely loaded assets.

## Preview and check

Run from the repository root:

```sh
python3 scripts/check_site.py
python3 -m http.server 8000
```

Visit http://localhost:8000/ and check the four routes, both color schemes, and narrow/mobile viewports.

When changing `styles.css`, update the `?v=` parameter in all four HTML files to the first 12 hexadecimal characters of its SHA-256 digest. The site check rejects stale versions.

## Deploy

GitHub Pages publishes from `main` (root). Preserve CNAME and HTTPS configuration.
