/* Local simulation of ordinary, known-fresh tabs. No real browser access, storage or network. */
(() => {
  const root = document.querySelector('[data-demo]');
  if (!root) return;
  const tr = document.documentElement.lang === 'tr';
  const t = tr ? {
    fresh: 'Yeni Sekme', close: 'Kapat', add: 'Yeni sekme aç',
    hint: 'Yeni Sekme’yi seçin, sürükleyin veya × ile kapatın.',
    navigated: 'Örnek site açıldı. Sağda yeni bir Yeni Sekme hazırlandı.',
    ready: 'ZeuTab yeni sekmeyi en sağda hazır tutuyor.',
    returned: 'Yeni Sekme kendiliğinden en sağa döndü.',
    duplicate: 'İki yeni sekme otomatik olarak teke indi.',
    focused: 'Odak hazır Yeni Sekme’ye döndü.',
    preserved: 'Arka plan sekmesi kapandı; odak değişmedi.',
    restored: 'Yeni Sekme tekrar hazırlandı.',
    moved: 'Sekmeler yeniden sıralandı.',
    opened: 'Yeni Sekme hazır.',
    last: 'Bu örnekte son sekme pencereyi kapatmaz.'
  } : {
    fresh: 'New Tab', close: 'Close', add: 'Open new tab',
    hint: 'Select New Tab, drag the tabs or close them with ×.',
    navigated: 'Example site opened. Another New Tab is ready on the right.',
    ready: 'ZeuTab keeps a New Tab ready at the far right.',
    returned: 'New Tab returned to the far right automatically.',
    duplicate: 'Two fresh New Tabs automatically became one.',
    focused: 'Focus returned to the ready New Tab.',
    preserved: 'Background tab closed; focus stayed the same.',
    restored: 'A New Tab is ready again.',
    moved: 'Tabs reordered.',
    opened: 'New Tab ready.',
    last: 'Closing the last tab does not close this simulated window.'
  };
  const strip = root.querySelector('[data-tabs]');
  const status = root.querySelector('[data-status]');
  const address = root.querySelector('[data-address]');
  const example = root.querySelector('[data-open-example]');
  let next = 0, pending, drag;
  const fresh = () => ({id: ++next, kind: 'new', title: t.fresh, icon: '＋', url: 'chrome://newtab'});
  const site = (title, icon) => ({id: ++next, kind: 'site', title, icon, url: 'https://' + title});
  let tabs = [site('example.com', '◉'), site('Wikipedia', 'W'), fresh()];
  tabs[1].url = 'https://wikipedia.org';
  let current = tabs[0].id;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const positions = () => new Map([...strip.children].filter(e => e.dataset.tab).map(e => [Number(e.dataset.tab), e.getBoundingClientRect().left]));
  const currentTab = () => tabs.find(x => x.id === current);
  const anchor = () => tabs.filter(x => x.kind === 'new').at(-1);
  function settle(message) {
    clearTimeout(pending); pending = null;
    const before = positions();
    const keyboardFocus = strip.contains(document.activeElement) && document.activeElement.matches(':focus-visible');
    const a = anchor() || fresh();
    tabs = tabs.filter(x => x.kind !== 'new').concat(a);
    if (!currentTab()) current = a.id;
    render(message, before, keyboardFocus ? current : null);
  }
  function flush() { if (pending) settle(t.ready); }
  function later(message) {
    clearTimeout(pending);
    pending = setTimeout(() => settle(message), reduced.matches ? 0 : 420);
  }
  function render(message, before = null, focus = null) {
    strip.replaceChildren();
    for (const tab of tabs) {
      const el = document.createElement('div');
      el.className = 'demo-tab';
      el.dataset.tab = tab.id;
      el.dataset.kind = tab.kind;
      el.dataset.active = String(tab.id === current);
      const select = document.createElement('button');
      select.type = 'button'; select.className = 'demo-tab-select';
      select.setAttribute('aria-pressed', String(tab.id === current));
      select.setAttribute('aria-label', tab.title);
      const icon = document.createElement('span');
      icon.className = 'demo-favicon'; icon.textContent = tab.icon; icon.setAttribute('aria-hidden', 'true');
      const label = document.createElement('span');
      label.className = 'demo-tab-title'; label.textContent = tab.title;
      select.append(icon, label);
      const close = document.createElement('button');
      close.type = 'button'; close.className = 'demo-tab-close';
      close.setAttribute('aria-label', t.close + ': ' + tab.title);
      close.textContent = '×';
      close.addEventListener('click', () => closeTab(tab.id));
      select.addEventListener('click', () => {
        if (drag) return;
        current = tab.id;
        render(t.ready, null, tab.id);
      });
      select.addEventListener('keydown', e => {
        if (e.altKey && ['ArrowLeft','ArrowRight'].includes(e.key)) {
          e.preventDefault(); flush();
          const index = tabs.findIndex(x => x.id === tab.id);
          if (index < 0) return;
          moveTab(tab.id, Math.max(0, Math.min(tabs.length - 1, index + (e.key === 'ArrowLeft' ? -1 : 1))));
          strip.querySelector('[data-tab="' + tab.id + '"] .demo-tab-select')?.focus({preventScroll:true});
        } else if (e.key === 'Delete') {
          e.preventDefault(); closeTab(tab.id, true);
        }
      });
      select.addEventListener('pointerdown', e => beginDrag(e, el, tab.id));
      el.append(select, close); strip.append(el);
    }
    const add = document.createElement('button');
    add.type = 'button'; add.className = 'demo-add'; add.dataset.add = '';
    add.setAttribute('aria-label', t.add); add.textContent = '+';
    add.addEventListener('click', () => {
      flush(); const tab = fresh();
      tabs.push(tab); current = tab.id; render(t.opened);
      later(t.duplicate);
    });
    strip.append(add);
    if (before && !reduced.matches) {
      for (const el of strip.querySelectorAll('[data-tab]')) {
        const dx = (before.get(Number(el.dataset.tab)) ?? el.getBoundingClientRect().left) - el.getBoundingClientRect().left;
        if (Math.abs(dx) > 1) el.animate([{transform:'translateX(' + dx + 'px)'},{transform:'translateX(0)'}], {duration: 260,easing:'cubic-bezier(.2,.75,.2,1)'});
      }
    }
    address.textContent = currentTab()?.url || '';
    const newTabSelected = currentTab()?.kind === 'new';
    address.hidden = newTabSelected;
    example.hidden = !newTabSelected;
    status.textContent = message;
    if (focus != null) strip.querySelector('[data-tab="' + focus + '"] .demo-tab-select')?.focus({preventScroll:true});
  }
  function openExample() {
    flush();
    const tab = currentTab();
    if (tab?.kind !== 'new') return;
    const before = positions();
    // Simulate navigating this tab, never navigate the actual page or fetch
    // content. Preserve its identity and focus while preparing a new anchor.
    Object.assign(tab, {kind: 'site', title: 'example.org', icon: '◉', url: 'https://example.org'});
    tabs.push(fresh());
    render(t.navigated, before, current);
    strip.scrollLeft = strip.scrollWidth;
  }
  example.addEventListener('click', openExample);
  function closeTab(id, keyboard = false) {
    flush();
    const old = tabs.find(x => x.id === id);
    if (!old) return;
    if (tabs.length === 1) { status.textContent = t.last; return; }
    const wasActive = current === id;
    const before = positions();
    tabs = tabs.filter(x => x.id !== id);
    let a = anchor();
    if (!a) { a = fresh(); tabs.push(a); }
    if (wasActive) current = a.id;
    render(old.kind === 'new' ? t.restored : wasActive ? t.focused : t.preserved, before, keyboard ? current : null);
  }
  function moveTab(id, index) {
    const from = tabs.findIndex(x => x.id === id);
    if (from < 0 || from === index) return;
    const before = positions();
    const [tab] = tabs.splice(from, 1); tabs.splice(index, 0, tab);
    render(t.moved, before);
    if (tabs.at(-1)?.kind !== 'new') later(t.returned);
  }
  function beginDrag(e, el, id) {
    if (e.button !== 0 || !e.isPrimary || drag || pending) return;
    const target = e.currentTarget;
    const rect = el.getBoundingClientRect();
    drag = {id, start: e.clientX, rect, el, active:false, pointer:e.pointerId};
    target.setPointerCapture(e.pointerId);
    const onMove = ev => {
      if (!drag || ev.pointerId !== drag.pointer) return;
      const dx = ev.clientX - drag.start;
      if (Math.abs(dx) < 5 && !drag.active) return;
      drag.active = true; el.classList.add('is-dragging');
      const bounds = strip.getBoundingClientRect();
      const offset = Math.min(bounds.right - rect.right - 25, Math.max(bounds.left - rect.left, dx));
      el.style.transform = 'translateX(' + offset + 'px)';
    };
    const finish = ev => {
      if (!drag || ev.pointerId !== drag.pointer) return;
      const d = drag; drag = null;
      target.removeEventListener('pointermove', onMove);
      target.removeEventListener('pointerup', finish);
      target.removeEventListener('pointercancel', finish);
      el.classList.remove('is-dragging'); el.style.transform = '';
      if (ev.type === 'pointercancel' || !d.active) return;
      const center = d.rect.left + d.rect.width/2 + ev.clientX - d.start;
      const others = [...strip.querySelectorAll('[data-tab]')].filter(x => Number(x.dataset.tab) !== id);
      const index = others.filter(x => { const r=x.getBoundingClientRect(); return center > r.left + r.width/2; }).length;
      if (tabs.findIndex(x => x.id === id) === index) render(t.ready);
      else moveTab(id,index);
    };
    target.addEventListener('pointermove',onMove);
    target.addEventListener('pointerup',finish);
    target.addEventListener('pointercancel',finish);
  }
  root.hidden = false;
  render(t.hint);
})();
