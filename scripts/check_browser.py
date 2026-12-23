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
   page=context.new_page(); errors=[]; requests=[]; page.on('pageerror',lambda e:errors.append(str(e))); page.on('request',lambda req:requests.append(req.url))
   for route in routes:
    resp=page.goto(url+route,wait_until='load'); assert resp.status==200,(route,resp.status)
    assert page.locator('h1').count()==1
    for img in page.locator('img:visible').all():
     img.scroll_into_view_if_needed();img.evaluate('(im) => im.decode()');assert img.evaluate('(im) => im.naturalWidth > 0')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(route,width,scheme)
    if route in ('/','/tr/'):
     demo=page.locator('[data-demo]'); assert demo.is_visible()
     def kinds(): return demo.locator('[data-tab]').evaluate_all("(els)=>els.map(e=>e.dataset.kind)")
     def focused(): return demo.locator('[data-tab][aria-pressed=true]').get_attribute('data-kind')
     assert kinds()==['site','site','new'] and focused()=='new'
     assert demo.locator('[data-tab][data-kind=new]').evaluate("el => { const r=el.getBoundingClientRect(), s=el.parentElement.getBoundingClientRect(); return r.left >= s.left - 1 && r.right <= s.right + 1; }")
     demo.locator('[data-action=open]').click()
     assert kinds()==['site','site','site','new'] and focused()=='site'
     demo.locator('[data-action=close]').click()
     assert kinds()==['site','site','new'] and focused()=='new'
     demo.locator('[data-action=move]').click()
     assert kinds()==['site','site','new']
     demo.locator('[data-action=add]').click()
     assert kinds()==['site','site','new'] and focused()=='new'
     demo.locator('[data-mode]').uncheck()
     demo.locator('[data-action=open]').click()
     assert kinds()==['site','site','site'] and focused()=='site'
     demo.locator('[data-action=close]').click()
     assert kinds()==['site','site'] and focused()=='site'
     demo.locator('[data-action=add]').click()
     demo.locator('[data-action=move]').click()
     assert kinds()==['new','site','site'] and focused()=='new'
     demo.locator('[data-action=add]').click()
     assert kinds().count('new')==2
     demo.locator('[data-mode]').check()
     demo.locator('[data-action=open]').focus(); page.keyboard.press('Enter')
     assert kinds()==['site','site','site','new']
     demo.locator('[data-action=reset]').click()
     assert kinds()==['site','site','new'] and focused()=='new'
     assert page.evaluate('localStorage.length === 0 && sessionStorage.length === 0')
     assert all(u.startswith(url) for u in requests), requests
     assert page.locator('.visual-feature').count()==4
     for i in range(1,5):
      page.locator(f'label[for="feature-{i}"]').click()
      assert page.locator(f'#feature-{i}').is_checked()
      assert page.locator('.feature-panel:visible').count()==1
      assert page.locator(f'.panel-{i}').is_visible()
      im=page.locator(f'.panel-{i} img'); im.scroll_into_view_if_needed(); im.evaluate('(im)=>im.decode()')
     page.locator('label[for="feature-1"]').click()
     page.locator('#feature-1').focus(); page.keyboard.press('ArrowRight')
     assert page.locator('#feature-2').is_checked() and page.locator('.panel-2').is_visible()
     page.locator('label[for="feature-1"]').click()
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
    if width in (390,1440) and ((scheme=='light' and route in ('/','/tr/','/guide/','/tr/guide/')) or (scheme=='dark' and route in ('/','/tr/'))):
     for img in page.locator('img:visible').all(): img.scroll_into_view_if_needed();img.evaluate('(im) => im.decode()')
     name=route.strip('/').replace('/','-') or 'en'
     page.evaluate('window.scrollTo(0,0)'); page.mouse.move(0,0)
     suffix = '-dark' if scheme=='dark' else ''
     page.screenshot(path=str(out/f'{name}-{width}{suffix}.png'),full_page=True)
   context.close()
   print('PASS',width,scheme,'six routes, images, no horizontal overflow, keyboard FAQ, feature selection, locale links and interactive tab model',flush=True)
 browser.close()
server.shutdown()
print('PASS 48 viewport/color/route combinations')
