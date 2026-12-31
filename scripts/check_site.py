"""Validate the static site's routes, locale links and privacy-policy structure."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import re
import xml.etree.ElementTree as ET
import struct

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://zeutab.zeuleg.dev"
STORE_URL = "https://chromewebstore.google.com/detail/zeutab/ledajppmmfoidadoeiemakaahiecabdc"
ROUTES = {
    "/": ("en", "/", "/tr/"),
    "/tr/": ("tr", "/", "/tr/"),
    "/privacy/": ("en", "/privacy/", "/tr/privacy/"),
    "/tr/privacy/": ("tr", "/privacy/", "/tr/privacy/"),
    "/guide/": ("en", "/guide/", "/tr/guide/"),
    "/tr/guide/": ("tr", "/guide/", "/tr/guide/"),
}
SECTIONS = {
    "overview", "data-accessed", "consent", "session-storage", "sharing",
    "remote-code", "limited-use", "website-support", "changes", "contact",
}


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.feed(text)
        self.ids = [attrs["id"] for _, attrs in self.tags if "id" in attrs]

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def find(self, tag):
        return [attrs for name, attrs in self.tags if name == tag]


def path_for(route):
    p = ROOT / route.lstrip("/")
    return p / "index.html" if route.endswith("/") else p


def check_robots():
    robots = RobotFileParser()
    robots.parse((ROOT / "robots.txt").read_text(encoding="utf-8").splitlines())
    for agent in ("*", "Googlebot"):
        for route in ROUTES:
            assert robots.can_fetch(agent, ORIGIN + route), (agent, route, "Public route blocked")
        for path in ("/cdn-cgi/l/email-protection", "/cdn-cgi/trace"):
            assert not robots.can_fetch(agent, ORIGIN + path), (agent, path, "Cloudflare internal path exposed to crawling")
    assert ORIGIN + "/sitemap.xml" in (robots.site_maps() or []), "Missing sitemap in robots.txt"
    print("PASS robots.txt: public routes crawlable, Cloudflare internals disallowed, sitemap declared")


def check_site():
    pages = {route: Page(path_for(route).read_text(encoding="utf-8"))
             for route in ROUTES}
    css_version = sha256((ROOT / "styles.css").read_bytes()).hexdigest()[:12]
    seen_titles = set()
    seen_descriptions = set()
    for route, (lang, en, tr) in ROUTES.items():
        page = pages[route]
        assert page.find("html")[0]["lang"] == lang, route
        assert len(page.find("h1")) == 1, route
        assert len(page.ids) == len(set(page.ids)), route
        canonical = [a["href"] for a in page.find("link")
                     if a.get("rel") == "canonical"]
        assert canonical == [ORIGIN + route], route
        alternatives = {a["hreflang"]: a["href"] for a in page.find("link")
                        if a.get("rel") == "alternate"}
        assert alternatives == {"en": ORIGIN + en, "tr": ORIGIN + tr,
                                "x-default": ORIGIN + en}, route
        switches = {a["hreflang"]: a for a in page.find("a") if "hreflang" in a}
        assert set(switches) == {"en", "tr"}, route
        assert switches["en"]["href"] == en and switches["tr"]["href"] == tr
        assert switches[lang]["aria-current"] == "page", route
        stylesheets = [a["href"] for a in page.find("link") if a.get("rel") == "stylesheet"]
        assert stylesheets == [f"/styles.css?v={css_version}"], (route, "Stale stylesheet version")
        if route in {"/", "/tr/"}:
            assert page.find("script") == [{"src": "/assets/tab-demo.js", "defer": None}], route
            assert "demo-title" in page.ids
            assert any(a.get("role") == "status" for a in page.find("p")), route
            open_example = [a for a in page.find("button") if "data-open-example" in a]
            assert len(open_example) == 1 and open_example[0].get("type") == "button", (route, "Missing simulated address control")
            assert "hidden" in open_example[0] and open_example[0].get("aria-label"), route
        else:
            assert not page.find("script"), f"Unexpected script: {route}"
        text = path_for(route).read_text(encoding="utf-8")
        title = re.search(r"<title>(.*?)</title>", text, re.DOTALL).group(1)
        from html import unescape
        title = unescape(title)
        metas = {a.get("name"): a.get("content") for a in page.find("meta") if "name" in a}
        desc = metas["description"]
        assert title and title not in seen_titles, route
        assert desc and desc not in seen_descriptions, route
        seen_titles.add(title)
        seen_descriptions.add(desc)
        og = {a.get("property"): a.get("content") for a in page.find("meta") if "property" in a}
        expected_og = {
            "og:type": "website", "og:site_name": "ZeuTab", "og:title": title,
            "og:description": desc, "og:url": ORIGIN + route,
            "og:locale": "en_US" if lang == "en" else "tr_TR",
            "og:locale:alternate": "tr_TR" if lang == "en" else "en_US",
            "og:image": ORIGIN + f"/assets/social-card-{lang}.png",
            "og:image:type": "image/png", "og:image:width": "1200",
            "og:image:height": "630",
        }
        assert all(og.get(k) == v for k, v in expected_og.items()), (route, "social metadata")
        assert og.get("og:image:alt") and metas["twitter:card"] == "summary_large_image", route
        if route == "/":
            assert page.find("head")[0].get("itemtype") == "https://schema.org/WebSite", route
            assert any(a.get("itemprop") == "name" and a.get("content") == "ZeuTab" for a in page.find("meta"))
            assert any(a.get("itemprop") == "url" and a.get("href") == ORIGIN + "/" for a in page.find("link"))
        else:
            assert page.find("head")[0].get("itemtype") is None, route
        if route in {"/", "/tr/"}:
            assert "start-title" in page.ids, (route, "quick start")
            assert "faq-title" in page.ids and len(page.find("details")) == 5, (route, "FAQ")
            assert "guide-title" in page.ids
            guide = "/guide/" if lang == "en" else "/tr/guide/"
            assert any(a.get("href") == guide for a in page.find("a"))
            for slug in ("ready-new-tab", "restore-right", "duplicate-cleanup", "focus-return"):
                filename = f"/assets/{slug}-{lang}.png"
                matches = [a for a in page.find("img") if a.get("src") == filename]
                assert len(matches) == 1 and matches[0].get("alt") and matches[0].get("loading") == "lazy", (route, filename)
                assert matches[0].get("width") == "1280" and matches[0].get("height") == "800"
                data = path_for(filename).read_bytes()
                assert data[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">IIBB", data[16:26]) == (1280, 800, 8, 2)
        for tag, attrs in page.tags:
            for attr in ("href", "src"):
                value = attrs.get(attr)
                if not value:
                    continue
                url = urlsplit(value)
                if url.scheme or url.netloc:
                    # External navigation is allowed; external assets are not.
                    assert attr == "href" and (tag == "a" or (tag == "link" and attrs.get("rel") in {"canonical", "alternate"})), (route, value)
                    continue
                target = url.path or route
                assert target.startswith("/"), (route, value)
                assert path_for(target).is_file(), (route, value)
                if url.fragment:
                    assert target in pages and url.fragment in pages[target].ids, (route, value)
        if route.endswith("privacy/"):
            articles = page.find("article")
            assert len(articles) == 1 and articles[0]["lang"] == lang, route
            headings = {a.get("id") for a in page.find("h2")}
            assert SECTIONS <= headings, route
            assert SECTIONS <= {a.get("href", "")[1:] for a in page.find("a")
                                if a.get("href", "").startswith("#")}, route
            # Both public policies must disclose the separately hosted website's
            # edge-managed analytics and security infrastructure.
            hrefs = {a.get("href") for a in page.find("a")}
            assert {
                "https://www.cloudflare.com/web-analytics/",
                "https://developers.cloudflare.com/speed/observatory/rum-beacon/",
                "https://www.cloudflare.com/privacypolicy/",
                "https://developers.cloudflare.com/fundamentals/reference/policies-compliances/cloudflare-cookies/",
            } <= hrefs, (route, "Missing Cloudflare privacy disclosure")
            text = path_for(route).read_text(encoding="utf-8")
            disclosure = {
                "en": "This website uses Cloudflare Web Analytics separately",
                "tr": "uzantıdan bağımsız olarak Cloudflare Web Analytics",
            }
            assert disclosure[lang] in text, route
            privacy_invariants = {
                "en": (
                    "chrome.storage.local",
                    "chrome.storage.session",
                    "does not transmit browser tab data",
                    "last known active tab ID",
                    "three consecutive automated creation attempts",
                    "without foreground interaction",
                    "does not persist visited URLs",
                ),
                "tr": (
                    "chrome.storage.local",
                    "chrome.storage.session",
                    "herhangi bir harici sunucuya aktarmaz",
                    "son bilinen aktif sekme kimliği",
                    "üç ardışık otomatik Yeni Sekme oluşturma girişiminden",
                    "ön planda kullanıcı etkileşimi olmadan",
                    "ziyaret edilen URL’leri",
                ),
            }
            for phrase in privacy_invariants[lang]:
                assert phrase in text, (route, f"Missing privacy invariant: {phrase}")
        elif route in {"/", "/tr/"}:
            hero = f"/assets/store-screenshot-{lang}.png"
            matches = [a for a in page.find("img") if a.get("src") == hero]
            assert len(matches) == 1 and matches[0].get("alt"), (route, hero)
            assert matches[0].get("width") == "1280" and matches[0].get("height") == "800"
            data = path_for(hero).read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">IIBB", data[16:26]) == (1280, 800, 8, 2)
        elif route.endswith("guide/"):
            assert len(page.find("article")) == 1 and page.find("article")[0]["lang"] == lang
            assert len(page.find("h2")) == 5, route
            assert any(a.get("src") == f"/assets/ready-new-tab-{lang}.png" and a.get("alt") for a in page.find("img"))
            assert any(a.get("href") == ("/" if lang == "en" else "/tr/") for a in page.find("a"))
        assert any(a.get("href") == f"{STORE_URL}?hl={lang}" for a in page.find("a")), route
        assert any(a.get("href") == "https://github.com/ZeuLeg/ZeuTab"
                   for a in page.find("a")), route
        print(f"PASS {route}: links, language, metadata, structure")
    png = (ROOT / "assets/store-screenshot-en.png").read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">IIBB", png[16:26]) == (1280, 800, 8, 2)
    assert (ROOT / "CNAME").read_text().strip() == "zeutab.zeuleg.dev"
    for lang in ("en", "tr"):
        social = (ROOT / "assets" / f"social-card-{lang}.png").read_bytes()
        assert social[:8] == b"\x89PNG\r\n\x1a\n"
        assert struct.unpack(">IIBB", social[16:26]) == (1200, 630, 8, 2)
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    sitemap = ET.parse(ROOT / "sitemap.xml").getroot()
    locs = [e.text for e in sitemap.findall(f"{ns}url/{ns}loc")]
    assert len(locs) == len(set(locs)) == len(ROUTES)
    assert set(locs) == {ORIGIN + route for route in ROUTES}
    print("PASS localized social cards, site name, sitemap, screenshots, FAQ, quick start and usage guides")
    print("PASS screenshot format and custom domain")


if __name__ == "__main__":
    check_robots()
    check_site()
