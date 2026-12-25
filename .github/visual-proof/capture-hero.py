"""One-time screenshot of a clean, signed-out, actual Chrome window."""
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import time
import zipfile

from playwright.sync_api import sync_playwright

EXPECTED_SHA = "c46110f01316590c9b23faa6b9e0ac0fb56f651db21eca68a606498f75da2da3"
NTP = {"chrome://newtab/", "chrome://new-tab-page/"}
SITES = ("https://example.com/", "https://www.wikipedia.org/", "https://github.com/")


def eventually(fn, label, timeout=15):
    until = time.monotonic() + timeout
    last = None
    while time.monotonic() < until:
        try:
            value = fn()
            if value:
                return value
        except Exception as exc:
            last = exc
        time.sleep(0.15)
    raise RuntimeError(f"Timed out: {label}; last error: {last}")


def main(crx, output):
    assert hashlib.sha256(crx.read_bytes()).hexdigest() == EXPECTED_SHA
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="zeutab-real-tr-") as temp:
        root = Path(temp)
        extension = root / "extension"
        extension.mkdir()
        with zipfile.ZipFile(crx) as z:
            manifest = json.loads(z.read("manifest.json"))
            assert manifest["version"] == "1.2.2"
            for item in z.infolist():
                if item.filename.startswith("_metadata/") or item.is_dir():
                    continue
                dest = (extension / item.filename).resolve()
                assert dest.is_relative_to(extension)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(item))
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(root / "profile"),
                executable_path=os.environ["CHROME_PATH"],
                channel="chromium",
                headless=False,
                no_viewport=True,
                locale="tr-TR",
                args=[
                    f"--disable-extensions-except={extension}",
                    f"--load-extension={extension}",
                    "--lang=tr",
                    "--accept-lang=tr-TR,tr,en-US,en",
                    "--start-maximized",
                    "--window-position=0,0",
                    "--window-size=1280,800",
                    "--no-first-run",
                    "--disable-infobars",  # Official CfT flag; only non-interactive test banners.
                    "--no-default-browser-check",
                    "--disable-sync",
                    "--disable-search-engine-choice-screen",
                ],
                ignore_default_args=["--disable-extensions"],
            )
            try:
                def worker():
                    def ready_worker():
                        w = next((w for w in context.service_workers
                                  if w.url.endswith("/src/background.js")), None)
                        if w and w.evaluate("() => typeof chrome !== 'undefined' && Boolean(chrome.runtime?.id)"):
                            return w
                        return None
                    return eventually(ready_worker, "ZeuTab extension service worker API")

                extension_worker = worker()
                language = extension_worker.evaluate("() => chrome.i18n.getUILanguage()")
                assert language.lower().startswith("tr"), f"Not Turkish Chrome UI: {language}"
                extension_url = extension_worker.url.rsplit("/src/background.js", 1)[0]
                # Only this isolated profile receives consent through the actual UI.
                consent_url = extension_url + "/ui/consent.html"
                consent = next((p for p in context.pages if p.url == consent_url), None)
                if consent is None:
                    consent = context.new_page()
                    consent.goto(consent_url)
                consent.locator("#enable").wait_for(state="visible")
                consent.locator("#enable").click()
                eventually(
                    lambda: worker().evaluate(
                        "async () => (await chrome.storage.local.get('consentVersion')).consentVersion === 1"
                    ),
                    "actual consent",
                )
                consent.close()

                for url in SITES:
                    page = context.new_page()
                    response = page.goto(url, wait_until="domcontentloaded", timeout=30000)
                    assert response and response.status < 400, f"Public sample unavailable: {url}"

                def ready_tabs():
                    tabs = worker().evaluate("() => chrome.tabs.query({currentWindow:true})")
                    tabs.sort(key=lambda tab: tab["index"])
                    hosts = ("example.com", "wikipedia.org", "github.com")
                    if not all(any(host in t.get("url", "") for t in tabs) for host in hosts):
                        return None
                    anchors = [t for t in tabs if t.get("url") in NTP and not t.get("pinned") and t.get("groupId", -1) == -1]
                    if len(anchors) != 1 or tabs[-1]["id"] != anchors[0]["id"]:
                        return None
                    return tabs

                tabs = eventually(ready_tabs, "one real rightmost native New Tab", timeout=30)
                anchor_id = tabs[-1]["id"]
                # Remove only non-content test-startup tabs; leave all three public
                # sample tabs and the genuine native rightmost anchor intact.
                disposable = [
                    t["id"] for t in tabs[:-1]
                    if t.get("url", "").startswith(("about:blank", "chrome://welcome", extension_url))
                ]
                if disposable:
                    worker().evaluate("(ids) => chrome.tabs.remove(ids)", disposable)
                worker().evaluate(
                    "async (id) => { const t = await chrome.tabs.get(id); await chrome.windows.update(t.windowId, {focused:true}); await chrome.tabs.update(id, {active:true}); }",
                    anchor_id,
                )
                tabs = eventually(
                    lambda: (
                        t if (t := ready_tabs()) and t[-1].get("active")
                        and "yeni sekme" in t[-1].get("title", "").casefold() else None
                    ),
                    "active native Chrome tab with Turkish title",
                    timeout=30,
                )
                subprocess.run(["wmctrl", "-r", ":ACTIVE:", "-b", "add,maximized_vert,maximized_horz"], check=True)
                subprocess.run(["xdotool", "mousemove", "1279", "799"], check=True)
                time.sleep(1)
                screenshot = output / "store-screenshot-tr-candidate.png"
                subprocess.run(["import", "-window", "root", "-depth", "8", f"PNG24:{screenshot}"], check=True)
                data = screenshot.read_bytes()
                assert data[:8] == b"\x89PNG\r\n\x1a\n"
                assert struct.unpack(">IIBB", data[16:26]) == (1280, 800, 8, 2)
                evidence = {
                    "source": "Xvfb root-window capture of actual Chrome, no compositing",
                    "published_crx_sha256": EXPECTED_SHA,
                    "extension_version": manifest["version"],
                    "chrome_version": subprocess.check_output([os.environ["CHROME_PATH"], "--version"], text=True).strip(),
                    "chrome_ui_language": language,
                    "tab_order": [{"title": t.get("title"), "url": t.get("url"), "active": t.get("active")} for t in tabs],
                    "screenshot": screenshot.name,
                    "dimensions": [1280, 800],
                    "sha256": hashlib.sha256(data).hexdigest(),
                    "review_required": True,
                }
                (output / "evidence.json").write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n")
                print(json.dumps(evidence, ensure_ascii=False, indent=2))
            finally:
                context.close()


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
