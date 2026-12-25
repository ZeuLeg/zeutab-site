from pathlib import Path
import os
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
 browser=p.chromium.launch(executable_path=os.environ.get("ZEUTAB_BROWSER_EXECUTABLE"))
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
     def focused(): return demo.locator('[data-tab][data-active=true]').get_attribute('data-kind')
     def active_id(): return demo.locator('[data-tab][data-active=true]').get_attribute('data-tab')
     def drag_tab(source,target):
      source.scroll_into_view_if_needed()
      a=source.bounding_box(); b=target.bounding_box()
      page.mouse.move(a['x']+a['width']/2,a['y']+a['height']/2)
      page.mouse.down();page.mouse.move(b['x']+1,b['y']+b['height']/2,steps=12);page.mouse.up()
     assert kinds()==['site','site','new'] and focused()=='site'
     # Opening a known sample site converts the active New Tab in place and
     # creates a genuinely different rightmost New Tab in the model.
     control=demo.locator('[data-open-example]')
     assert not control.is_visible()
     original_ids=demo.locator('[data-tab]').evaluate_all("(els)=>els.map(e=>e.dataset.tab)")
     demo.locator('[data-kind=new] .demo-tab-select').click()
     assert control.is_visible() and focused()=='new'
     before_requests=len(requests)
     control.focus(); page.keyboard.press('Enter')
     assert kinds()==['site','site','site','new'] and focused()=='site'
     assert active_id()==original_ids[-1]
     assert demo.locator('[data-tab]').evaluate_all("(els)=>els.map(e=>e.dataset.tab)")[:3]==original_ids
     assert demo.locator('[data-tab]').last.get_attribute('data-tab')!=original_ids[-1]
     assert demo.locator('[data-address]').inner_text()=='https://example.org'
     assert not control.is_visible()
     assert page.url==url+route and len(requests)==before_requests
     assert demo.locator('[data-kind=new]').evaluate("el => { const r=el.getBoundingClientRect(), s=el.parentElement.getBoundingClientRect(); return r.left >= s.left - 1 && r.right <= s.right + 1; }")
     assert demo.locator('[data-tab][data-active=true] .demo-tab-select').evaluate("(el)=>el===document.activeElement")
     # Repeat via mouse to ensure every navigation leaves one rightmost anchor,
     # including on a small tab strip where earlier tabs may need scrolling.
     for _ in range(3):
      demo.locator('[data-kind=new] .demo-tab-select').click()
      assert control.is_visible()
      selected=active_id()
      control.click()
      assert focused()=='site' and active_id()==selected
      assert kinds()[-1]=='new' and kinds().count('new')==1
      assert demo.locator('[data-kind=new]').evaluate("el => { const r=el.getBoundingClientRect(), s=el.parentElement.getBoundingClientRect(); return r.left >= s.left - 1 && r.right <= s.right + 1; }")
     assert page.url==url+route and len(requests)==before_requests
     assert page.evaluate('localStorage.length === 0 && sessionStorage.length === 0')
     page.reload(wait_until='load')
     assert demo.locator('[data-tab][data-kind=new]').evaluate("el => { const r=el.getBoundingClientRect(), s=el.parentElement.getBoundingClientRect(); return r.left >= s.left - 1 && r.right <= s.right + 1; }")
     drag_tab(demo.locator('[data-kind=new] .demo-tab-select'),demo.locator('[data-kind=site] .demo-tab-select').first)
     assert kinds()[0]=='new', kinds()
     page.wait_for_function("document.querySelector('[data-tabs] [data-tab]:nth-last-child(2)').dataset.kind==='new'")
     assert kinds()==['site','site','new']
     demo.locator('[data-add]').click()
     assert kinds().count('new')==2
     page.wait_for_function("document.querySelectorAll('[data-kind=new]').length===1")
     assert kinds()==['site','site','new'] and focused()=='new'
     demo.locator('[data-kind=site] .demo-tab-select').first.click()
     selected=active_id()
     demo.locator('[data-kind=site] .demo-tab-close').nth(1).click()
     assert active_id()==selected and kinds()==['site','new']
     demo.locator('[data-kind=site] .demo-tab-close').click()
     assert kinds()==['new'] and focused()=='new'
     demo.locator('[data-kind=new] .demo-tab-close').click()
     assert kinds()==['new']
     page.reload()
     demo.locator('[data-kind=new] .demo-tab-select').focus()
     page.keyboard.press('Alt+ArrowLeft')
     assert kinds()==['site','new','site']
     page.wait_for_function("document.querySelector('[data-tabs] [data-tab]:nth-last-child(2)').dataset.kind==='new'")
     assert kinds()==['site','site','new']
     assert demo.locator('[data-action]').count()==0
     assert demo.locator('[data-kind=new] .demo-tab-title').evaluate("(el)=>el.scrollWidth <= el.clientWidth"), (route,width,scheme,"New Tab title")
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
 for route in ('/','/tr/'):
  context=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,device_scale_factor=2)
  page=context.new_page();page.goto(url+route,wait_until='load')
  demo=page.locator('[data-demo]')
  a=demo.locator('[data-kind=new] .demo-tab-select')
  a.scroll_into_view_if_needed()
  start=a.bounding_box(); end=demo.locator('[data-kind=site] .demo-tab-select').first.bounding_box()
  session=context.new_cdp_session(page)
  x=start['x']+start['width']/2; y=start['y']+start['height']/2
  dest=end['x']+2
  session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
  for i in range(1,13):
   session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+(dest-x)*i/12,'y':y}]})
  session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
  assert demo.locator('[data-tab]').first.get_attribute('data-kind')=='new',route
  page.wait_for_function("document.querySelector('[data-tabs] [data-tab]:nth-last-child(2)').dataset.kind==='new'")
  demo.locator('[data-kind=site] .demo-tab-close').nth(0).tap()
  assert demo.locator('[data-kind=new][data-active=true]').count()==1,route
  demo.locator('[data-add]').tap()
  page.wait_for_function("document.querySelectorAll('[data-kind=new]').length===1")
  assert demo.locator('[data-kind=new]').count()==1,route
  # Touchscreen sequence also opens the selected New Tab without leaving the demo.
  active=demo.locator('[data-kind=new][data-active=true]').get_attribute('data-tab')
  demo.locator('[data-open-example]').tap()
  assert demo.locator('[data-kind=site][data-active=true]').get_attribute('data-tab')==active
  assert demo.locator('[data-address]').inner_text()=='https://example.org'
  assert demo.locator('[data-kind=new]').count()==1 and page.url==url+route
  context.close()
  print('PASS',route,'real mobile touchscreen drag and tap',flush=True)
 browser.close()
server.shutdown()
print('PASS 48 viewport/color/route combinations')
