"""Capture and optionally compare a local site's static visual baseline.

Run in a clean worktree on each side of a CSS-only refactor, with the same
Playwright browser version, viewport and operating system. No output is
uploaded. Ordinary CI does not run this optional additional check.
"""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROUTES = ("/", "/tr/", "/guide/", "/tr/guide/", "/privacy/", "/tr/privacy/")
VIEWPORTS = ((390, 844), (1440, 900))


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def capture(root, output):
    output.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(
        ("127.0.0.1", 0), partial(QuietHandler, directory=str(root))
    )
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    base = f"http://{server.server_address[0]}:{server.server_port}"
    paths = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(
                executable_path=os.environ.get("ZEUTAB_BROWSER_EXECUTABLE")
            )
            for width, height in VIEWPORTS:
                for scheme in ("light", "dark"):
                    context = browser.new_context(
                        viewport={"width": width, "height": height},
                        color_scheme=scheme,
                        reduced_motion="reduce",
                    )
                    page = context.new_page()
                    for route in ROUTES:
                        assert page.goto(base + route, wait_until="load").ok
                        for img in page.locator("img:visible").all():
                            img.scroll_into_view_if_needed()
                            img.evaluate("(img) => img.decode()")
                        page.evaluate("window.scrollTo(0, 0)")
                        page.mouse.move(0, 0)
                        slug = route.strip("/").replace("/", "-") or "en"
                        path = output / f"{slug}-{width}-{scheme}.png"
                        page.screenshot(path=path, full_page=True, animations="disabled")
                        paths.append(path)
                    context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join()
    return paths


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare", type=Path, help="Earlier capture directory")
    args = parser.parse_args()
    paths = capture(args.root.resolve(), args.output.resolve())
    print(f"Captured {len(paths)} full-page screenshots")
    if args.compare:
        mismatches = [
            path.name for path in paths
            if not (args.compare / path.name).is_file()
            or path.read_bytes() != (args.compare / path.name).read_bytes()
        ]
        if mismatches:
            raise SystemExit("PNG outputs differ (review): " + ", ".join(mismatches))
        print(f"PASS {len(paths)} screenshot files byte-identical")


if __name__ == "__main__":
    main()
