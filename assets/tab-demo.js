/* An illustrative, in-memory tab model; no browser extension APIs, network or storage. */
(() => {
  const root = document.querySelector('[data-demo]');
  if (!root) return;
  const tr = document.documentElement.lang === 'tr';
  const words = tr ? {
    notes: 'Notlar', reading: 'Okuma listesi', fresh: 'Yeni Sekme', active: 'Etkin', ready: 'Hazır', modeOn: 'ZeuTab açık', modeOff: 'ZeuTab kapalı',
    init: 'Bir eylem seçin. En sağdaki Yeni Sekme hazır.',
    enabled: 'ZeuTab etkin. Demo başlangıç durumuna döndü.',
    disabled: 'ZeuTab kapalı. Demo başlangıç durumuna döndü.',
    openedOn: 'Site açıldı. ZeuTab en sağda yeni bir Yeni Sekme hazırladı.',
    openedOff: 'Site açıldı. ZeuTab kapalıyken yeni boş sekme otomatik hazırlanmadı.',
    closedOn: 'Etkin sekme kapandı. Örnekte ZeuTab odağı hazır Yeni Sekme’ye döndürdü.',
    closedOff: 'Etkin sekme kapandı. Bu örnekte Chrome komşu sekmeye geçti.',
    movedOn: 'Yeni Sekme sola taşındı; ZeuTab onu en sağa geri getirdi.',
    movedOff: 'Yeni Sekme sola taşındı ve orada kaldı.',
    addedOn: 'Yeni bir boş sekme açıldı. ZeuTab doğrulanmış taze kopyaları bir sekmeye indirdi.',
    addedOff: 'Yeni Sekme açıldı. Öncekiler yerinde kaldı.',
    selected: 'Etkin sekme:', reset: 'Demo başlangıç durumuna döndü.',
  } : {
    notes: 'Notes', reading: 'Reading list', fresh: 'New Tab', active: 'Active', ready: 'Ready', modeOn: 'ZeuTab enabled', modeOff: 'ZeuTab disabled',
    init: 'Choose an action. The rightmost New Tab is ready.',
    enabled: 'ZeuTab enabled. The example has reset.',
    disabled: 'ZeuTab disabled. The example has reset.',
    openedOn: 'Site opened. ZeuTab prepared another New Tab at the far right.',
    openedOff: 'Site opened. With ZeuTab disabled, another blank tab was not prepared automatically.',
    closedOn: 'Active tab closed. In this example ZeuTab returned focus to the ready New Tab.',
    closedOff: 'Active tab closed. In this example Chrome selected a neighboring tab.',
    movedOn: 'New Tab moved left; ZeuTab restored it to the far right.',
    movedOff: 'New Tab moved left and stayed there.',
    addedOn: 'A new blank tab opened. ZeuTab reduced verified fresh duplicates to one.',
    addedOff: 'New Tab opened. The previous tabs remained.',
    selected: 'Active tab:', reset: 'The example has reset.',
  };
  const by = (q) => root.querySelector(q);
  const mode = by('[data-mode]');
  const strip = by('[data-tabs]');
  const status = by('[data-status]');
  let tabs, current, nextId;
  const newTab = (type, name) => ({ id: nextId++, type, title: name });
  const active = () => tabs.find((t) => t.id === current);
  const readyTab = () => [...tabs].reverse().find((t) => t.type === 'new');
  const enabled = () => mode.checked;

  function reset(message) {
    nextId = 1;
    tabs = [newTab('site', words.notes), newTab('site', words.reading), newTab('new', words.fresh)];
    current = tabs[2].id;
    render(message);
  }

  // Only the demo's known-fresh New Tabs are modeled. The real extension also protects
  // potentially history-bearing / pinned / grouped / Split View tabs.
  function reconcile() {
    if (!enabled()) return;
    let anchor = active()?.type === 'new' ? active() : readyTab();
    if (!anchor) anchor = newTab('new', words.fresh);
    tabs = tabs.filter((t) => t.type !== 'new');
    tabs.push(anchor);
    if (!active()) current = anchor.id;
  }

  function render(message, focusId = null) {
    strip.replaceChildren();
    const anchor = enabled() ? readyTab() : null;
    for (const tab of tabs) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'demo-tab';
      btn.dataset.tab = String(tab.id);
      btn.dataset.kind = tab.type;
      btn.setAttribute('aria-pressed', String(tab.id === current));
      const title = document.createElement('span');
      title.textContent = tab.title;
      btn.append(title);
      if (anchor?.id === tab.id) {
        const badge = document.createElement('span');
        badge.className = 'demo-ready';
        badge.textContent = words.ready;
        btn.append(badge);
      }
      btn.addEventListener('click', () => {
        current = tab.id;
        render(`${words.selected} ${tab.title}.`, tab.id);
      });
      strip.append(btn);
    }
    by('[data-mode-label]').textContent = enabled() ? words.modeOn : words.modeOff;
    if (focusId !== null) {
      strip.querySelector(`[data-tab="${focusId}"]`)?.focus({ preventScroll: true });
      const btn = strip.querySelector(`[data-tab="${focusId}"]`);
      if (btn) {
        const box = btn.getBoundingClientRect();
        const region = strip.getBoundingClientRect();
        if (box.left < region.left) strip.scrollLeft -= region.left - box.left;
        if (box.right > region.right) strip.scrollLeft += box.right - region.right;
      }
    } else if (enabled()) {
      strip.scrollLeft = strip.scrollWidth;
    }
    // These addresses are literal strings, never loaded or sent.
    by('[data-address]').textContent = active()?.type === 'new' ? 'chrome://newtab' : active()?.title === 'example.com' ? 'example.com' : active()?.title || '';
    by('[data-active-title]').textContent = active()?.title || '';
    by('[data-action="open"]').disabled = active()?.type !== 'new' || tabs.length >= 5;
    by('[data-action="close"]').disabled = tabs.length < 2;
    by('[data-action="move"]').disabled = !readyTab() || tabs.length < 2;
    by('[data-action="add"]').disabled = !enabled() && tabs.length >= 5;
    status.textContent = message;
  }

  mode.addEventListener('change', () => reset(enabled() ? words.enabled : words.disabled));
  root.addEventListener('click', (e) => {
    const action = e.target.closest('button[data-action]')?.dataset.action;
    if (!action) return;
    if (action === 'reset') { reset(words.reset); return; }
    if (action === 'open' && active()?.type === 'new' && tabs.length < 5) {
      active().type = 'site'; active().title = 'example.com';
      reconcile();
      render(enabled() ? words.openedOn : words.openedOff);
    } else if (action === 'close' && tabs.length > 1) {
      const at = tabs.findIndex((t) => t.id === current);
      tabs.splice(at, 1);
      if (enabled()) {
        reconcile();
        current = readyTab().id;
      } else {
        current = tabs[Math.max(0, at - 1)].id;
      }
      render(enabled() ? words.closedOn : words.closedOff);
    } else if (action === 'move' && readyTab() && tabs.length > 1) {
      const tab = readyTab();
      tabs = [tab, ...tabs.filter((t) => t.id !== tab.id)];
      reconcile();
      render(enabled() ? words.movedOn : words.movedOff);
    } else if (action === 'add' && (enabled() || tabs.length < 5)) {
      const tab = newTab('new', words.fresh);
      tabs.push(tab);
      current = tab.id;
      reconcile();
      render(enabled() ? words.addedOn : words.addedOff);
    }
  });
  root.hidden = false;
  reset(words.init);
})();
