{
const root = document.documentElement, body = document.body, $ = (s) => document.querySelector(s), $$ = (s) => [...document.querySelectorAll(s)];
const KEY = 'tamilnool';
let mem = {};
const load = () => { try { return JSON.parse(localStorage[KEY] || '{}'); } catch { return mem; } };
const put = (o) => { mem = { ...load(), ...o }; try { localStorage[KEY] = JSON.stringify(mem); } catch {} };
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => '&#' + c.charCodeAt() + ';');
const en = () => root.dataset.lang === 'en';

/* Tamil / English menus */
function lang(l) {
  root.dataset.lang = l;
  for (const e of $$('[data-en]')) { e.dataset.ta ??= e.textContent; e.textContent = l === 'en' ? e.dataset.en : e.dataset.ta; }
  const q = $('#q'); if (q) { q.dataset.ta ??= q.placeholder; q.placeholder = l === 'en' ? q.dataset.ph : q.dataset.ta; }
  const b = $('#lang'); if (b) b.textContent = l === 'en' ? 'தமிழ்' : 'English';
}
const onLang = [];
$('#lang')?.addEventListener('click', () => { const l = en() ? 'ta' : 'en'; put({ lang: l }); lang(l); onLang.forEach((f) => f()); });
lang(load().lang || 'ta');

if (body.classList.contains('lib')) library(); else book();

/* ---------- library ---------- */
function library() {
  /* one key for many spellings: thirukkural, tirukkuRaL, tirukural */
  const key = (s) => s.toLowerCase().replace(/[^a-z\u0B80-\u0BFF0-9]/g, '').replace(/auv/g, 'av').replace(/zh/g, 'l').replace(/([tdksbg])h/g, '$1').replace(/ch/g, 's').replace(/c/g, 's')
    .replace(/oo/g, 'u').replace(/ee/g, 'i').replace(/w/g, 'v').replace(/d/g, 't').replace(/g/g, 'k').replace(/b/g, 'p').replace(/(.)\1+/g, '$1');
  const T = BOOKS.map((b) => key(b[1]) + ' ' + key(b[2]) + ' ' + key(b[3]) + ' ' + key(b[4]) + ' ' + key(b[9] || '') + ' ' + key(b[10] || ''));
  const byId = new Map(BOOKS.map((b) => [b[0], b]));
  const pic = (b, w) => `<svg aria-hidden="true" viewBox="0 0 100 100" width="${w}" height="${w}" fill="none" stroke="${COLORS[b[6]][2]}" stroke-width="3"><path d="${MOTIFS[b[7]]}"/></svg>`;
  const cover = (b) => `<a class="cover" href="book/${esc(b[0])}.html" style="background:${COLORS[b[6]][0]};color:${COLORS[b[6]][1]}"><b class="s${b[8]}">${esc(en() ? b[2] || b[1] : b[1])}</b>${pic(b, 76)}<small>${esc(en() ? b[4] || b[3] : b[3])}</small></a>`;
  let rows = [], shown = 0;
  const more = () => { $('#grid').insertAdjacentHTML('beforeend', rows.slice(shown, shown += 60).map(cover).join('')); $('#more').hidden = shown >= rows.length; };
  const show = (title, list, empty) => {
    rows = list; shown = 0; $('#lt').textContent = title; $('#grid').textContent = ''; more();
    $('#none').textContent = empty; $('#none').hidden = list.length > 0;
  };
  /* a big shelf can be narrowed by kind of work */
  function chips(list, title) {
    const n = {}; list.forEach((b) => { if (b[9]) n[b[9]] = (n[b[9]] || 0) + 1; });
    const kinds = Object.entries(n).filter((x) => x[1] > 3).sort((x, y) => y[1] - x[1]);
    const box = $('#chips'); box.textContent = ''; box.hidden = list.length < 40 || kinds.length < 2; if (box.hidden) return;
    [[en() ? 'All' : 'அனைத்தும்', list.length, 1], ...kinds].forEach(([k, c, all], i) => {
      const e = document.createElement('button'); e.textContent = `${k} ${c}`; e.setAttribute('aria-pressed', !i);
      e.onclick = () => { [...box.children].forEach((o) => o.setAttribute('aria-pressed', o === e)); show(title, all ? list : list.filter((b) => b[9] === k), ''); };
      box.append(e);
    });
  }
  function resume() {
    const { pos = {} } = load(), c = $('#cont');
    const last = Object.entries(pos).filter(([id]) => byId.has(id)).sort((a, b) => b[1].t - a[1].t)[0];
    c.hidden = !last; if (!last) return;
    const b = byId.get(last[0]);
    c.href = `book/${b[0]}.html#c${last[1].c}`; c.style.cssText = `background:${COLORS[b[6]][0]};color:${COLORS[b[6]][1]}`;
    c.innerHTML = `${pic(b, 84)}<span><small>${en() ? 'Continue reading' : 'தொடர்ந்து படிக்க'}</small><b>${esc(en() ? b[2] || b[1] : b[1])}</b><small>${esc(last[1].c + '. ' + last[1].n)}</small></span><span class="btn">${en() ? 'Continue' : 'தொடர்க'}</span>`;
  }
  function route() {
    const h = location.hash.slice(1), q = $('#q').value.trim(), cat = /^cat-(\d+)$/.exec(h);
    const view = h === 'mine' ? 'mine' : cat && CATS[cat[1]] ? 'cat' : h === 'search' || q ? 'search' : 'home';
    body.dataset.v = view; $('#shelves').hidden = view !== 'home'; $('#list').hidden = view === 'home';
    $$('.tabs a').forEach((a, i) => { const on = i === { home: 0, cat: 0, search: 1, mine: 2 }[view]; a.classList.toggle('on', on); on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); });
    if (view === 'home') resume();
    $('#chips').hidden = true;
    if (view === 'cat') { const l = BOOKS.filter((b) => b[5] === +cat[1]), t = CATS[cat[1]][+en()]; show(t, l, ''); chips(l, t); }
    if (view === 'mine') {
      const { saved = [], pos = {} } = load();
      const ids = [...new Set([...saved, ...Object.keys(pos).sort((a, b) => pos[b].t - pos[a].t)])];
      show(en() ? 'My books' : 'என் நூல்கள்', ids.map((i) => byId.get(i)).filter(Boolean), en() ? 'Books you open or save appear here.' : 'நீங்கள் படிக்கும், சேமிக்கும் நூல்கள் இங்கே தோன்றும்.');
    }
    if (view === 'search') {
      const words = q.split(/\s+/).map(key).filter(Boolean);
      show(q ? (en() ? 'Search results' : 'தேடல் முடிவுகள்') : (en() ? 'All books' : 'அனைத்து நூல்கள்'), BOOKS.filter((b, i) => words.every((w) => T[i].includes(w))), en() ? 'No book matches. Try another spelling.' : 'பொருந்தும் நூல் இல்லை. வேறு சொல்லால் தேடவும்.');
    }
  }
  $('#more').onclick = more;
  $('#q').addEventListener('input', () => { if (location.hash && location.hash !== '#search') history.replaceState(null, '', '#search'); route(); });
  addEventListener('hashchange', () => { if (location.hash !== '#search') $('#q').value = ''; route(); scrollTo(0, 0); if (location.hash === '#search') $('#q').focus(); });
  addEventListener('pageshow', route); onLang.push(route); route();
}

/* ---------- book ---------- */
function book() {
  const id = body.dataset.id, chs = $$('.ch'), links = $$('#toc li a');
  let cur = 0, ready = false;
  const name = (i) => chs[i - 1].querySelector('h2').firstChild.textContent.trim();
  const save = () => {
    if (!cur || !ready) return;
    const kids = [...chs[cur - 1].children], k = scrollY < 40 ? 0 : kids.findIndex((e) => e.getBoundingClientRect().bottom > 80);
    put({ pos: { ...load().pos, [id]: { c: cur, k: Math.max(0, k), n: name(cur), t: Date.now() } } });
  };
  function start() {
    const p = load().pos?.[id], s = $('#start'), ok = p && chs[p.c - 1];
    s.href = '#c' + (ok ? p.c : 1); s.dataset.en = ok ? 'Continue reading' : 'Start reading'; s.dataset.ta = ok ? 'தொடர்ந்து படிக்க' : 'படிக்கத் தொடங்கு';
    s.textContent = en() ? s.dataset.en : s.dataset.ta;
    const on = (load().saved || []).includes(id); $('#save').setAttribute('aria-pressed', on);
  }
  function route() {
    const h = location.hash.slice(1); ready = false;
    let c = /^c(\d+)$/.exec(h), verse = /^n\d+$/.test(h) && document.getElementById(h);
    const n = verse ? +verse.closest('.ch').id.slice(1) : c && chs[c[1] - 1] ? +c[1] : 0;
    body.dataset.view = n ? 'read' : 'info'; cur = n;
    if (!n) { start(); scrollTo(0, 0); return; }
    chs.forEach((s, i) => s.classList.toggle('on', i === n - 1));
    links.forEach((a, i) => { a.classList.toggle('on', i === n - 1); i === n - 1 ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'); });
    $('#where').textContent = `${n} / ${chs.length}`; $('#prev').disabled = n === 1; $('#next').disabled = n === chs.length;
    const p = load().pos?.[id], at = verse || (p && p.c === n && p.k ? chs[n - 1].children[p.k] : null);
    const place = () => at ? scrollTo(0, at.getBoundingClientRect().top + scrollY - 76) : scrollTo(0, 0);
    place(); const side = $('#toc'), on = links[n - 1];
    if (side.scrollHeight > side.clientHeight) side.scrollTop = Math.max(0, on.offsetTop - side.clientHeight / 2);
    document.fonts.ready.then(() => { place(); ready = true; save(); });
  }
  const go = (d) => { const n = cur + d; if (cur && chs[n - 1]) { put({ pos: { ...load().pos, [id]: { c: n, k: 0, n: name(n), t: Date.now() } } }); location.hash = 'c' + n; } };
  $('#prev').onclick = () => go(-1); $('#next').onclick = () => go(1);
  addEventListener('keydown', (e) => { if (e.target.matches('input') || $('#set').open || e.altKey || e.ctrlKey || e.metaKey) return; if (e.key === 'ArrowRight') go(1); if (e.key === 'ArrowLeft') go(-1); });
  addEventListener('hashchange', route);
  let t; addEventListener('scroll', () => { clearTimeout(t); t = setTimeout(save, 300); }, { passive: true });
  $('#save').onclick = () => { const s = load().saved || []; put({ saved: s.includes(id) ? s.filter((x) => x !== id) : [id, ...s] }); start(); };
  $('#go')?.addEventListener('submit', (e) => { e.preventDefault(); const n = +$('#num').value; if (document.getElementById('n' + n)) { location.hash === '#n' + n ? route() : location.hash = 'n' + n; $('#num').blur(); } else $('#num').select(); });
  /* settings */
  const paint = () => { const s = load(); const z = s.size || 19; root.style.setProperty('--fs', z + 'px'); root.dataset.theme = s.theme || 'day'; $('#px').textContent = z; $$('.tm button').forEach((b) => { const on = b.dataset.t === root.dataset.theme; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); }); };
  $('#aa').onclick = () => { paint(); $('#set').showModal(); }; $('#close').onclick = () => $('#set').close();
  $('#set').addEventListener('click', (e) => { if (e.target === e.currentTarget) e.currentTarget.close(); });
  $$('.sz button').forEach((b) => b.onclick = () => { put({ size: Math.min(34, Math.max(15, (load().size || 19) + +b.dataset.d)) }); paint(); });
  $$('.tm button').forEach((b) => b.onclick = () => { put({ theme: b.dataset.t }); paint(); });
  onLang.push(start); paint(); route();
}
}
