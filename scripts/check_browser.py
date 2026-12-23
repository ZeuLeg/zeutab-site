from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from threading import Thread
from playwright.sync_api import sync_playwright
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
server=ThreadingHTTPServer(('127.0.0.1',0), Quiet); Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}'
routes=['/','/tr/','/privacy/','/tr/privacy/','/guide/','/tr/guide/']
out=Path('browser-preview');out.mkdir(exist_ok=True)
with sync_playwright() as p:
 browser=p.chromium.launch()
 for width,height in ((320,720),(390,844),(768,1024),(1440,900)):
  for scheme in ('light','dark'):
   context=browser.new_context(viewport={'width':width,'height':height},color_scheme=scheme)
   page=context.new_page(); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
   for route in routes:
    resp=page.goto(url+route,wait_until='load'); assert resp.status==200,(route,resp.status)
    assert page.locator('h1').count()==1
    for img in page.locator('img').all():
     img.scroll_into_view_if_needed();img.evaluate('(im) => im.decode()');assert img.evaluate('(im) => im.naturalWidth > 0')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(route,width,scheme)
    if route in ('/','/tr/'):
     assert page.locator('.visual-feature').count()==4
     faq=page.locator('details').first; faq.locator('summary').focus();page.keyboard.press('Space'); assert faq.evaluate('(el)=>el.open')
     page.keyboard.press('Space');assert not faq.evaluate('(el)=>el.open')
     target='/guide/' if route=='/' else '/tr/guide/'
     page.locator('.site-nav a').first.click();assert page.url.endswith(target)
     page.goto(url+route,wait_until='load')
    if route in ('/guide/','/tr/guide/'):
     link=page.locator('.language-switch a').nth(1 if route=='/guide/' else 0)
     link.click(); assert page.url.endswith('/tr/guide/' if route=='/guide/' else '/guide/')
     page.goto(url+route,wait_until='load')
    assert not errors, errors
    if width in (390,1440) and scheme=='light' and route in ('/','/tr/','/guide/','/tr/guide/'):
     for img in page.locator('img').all(): img.scroll_into_view_if_needed();img.evaluate('(im) => im.decode()')
     name=route.strip('/').replace('/','-') or 'en'
     page.evaluate('window.scrollTo(0,0)'); page.mouse.move(0,0)
     page.screenshot(path=str(out/f'{name}-{width}.png'),full_page=True)
   context.close()
   print('PASS',width,scheme,'six routes, images, no horizontal overflow, keyboard FAQ and locale links',flush=True)
 browser.close()
server.shutdown()
print('PASS 48 viewport/color/route combinations')
