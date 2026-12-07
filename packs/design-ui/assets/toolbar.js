// 시안 비교 툴바(컬러 팔레트, 폰트). scripts/toolbar.py 가 window.DESIGN_TOOLBAR 와 함께 주입한다.
// ?shot 쿼리가 있으면 그리지 않는다(스크린샷용).
(() => {
  const C = window.DESIGN_TOOLBAR;
  if (!C || new URLSearchParams(location.search).has('shot')) return;
  const CDN = 'https://cdn.jsdelivr.net/npm/@fontsource/';
  const KEY = 'design-toolbar:' + location.pathname;
  const saved = JSON.parse(localStorage.getItem(KEY) || '{}');
  const rows = [...C.fonts, ...(C.extra || [])];
  const find = (f, ko) => rows.find(x => x.f === f && x.k === ko) || rows.find(x => x.f === f);
  const root = document.documentElement;
  const loaded = new Set();
  const q = s => `'${s.replace(/'/g, "\\'")}'`;
  const fam = f => find(f)?.sys ? f : q(f);  // system-ui 같은 시스템 키워드는 따옴표 없이 쓴다

  const link = href => { const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = href; document.head.appendChild(l); };
  // 로드 경로: 카탈로그의 css(배포처 CSS), faces(굵기별 파일), 시스템 폰트는 로드하지 않음, 그 밖에는 jsDelivr 의 @fontsource 패키지
  const load = family => {
    const f = find(family);
    if (!f || f.sys || loaded.has(family)) return;
    loaded.add(family);
    if (f.css) return link(f.css);
    if (f.faces) {
      const st = document.createElement('style');
      st.textContent = Object.entries(f.faces).map(([w, u]) => `@font-face{font-family:${q(f.f)};font-weight:${w};font-display:swap;src:url(${JSON.stringify(u)})}`).join('');
      return document.head.appendChild(st);
    }
    const ws = f.w.filter(w => w >= 300 && w <= 700);
    (ws.length ? ws : f.w.slice(0, 1)).forEach(w => link(`${CDN}${f.id}@latest/${w}.css`));
  };

  // 폰트 상태
  const value = (r, s) => [s.en, s.ko].filter(Boolean).filter((v, i, a) => a.indexOf(v) === i).map(fam).concat(r.generic).join(', ');
  const state = Object.assign(Object.fromEntries(C.roles.map(r => [r.var, { en: r.en, ko: r.ko }])), saved.roles || {});
  const apply = r => {
    const s = state[r.var];
    load(s.en); load(s.ko);
    if (s.en === r.en && s.ko === r.ko) root.style.removeProperty(r.var);
    else root.style.setProperty(r.var, value(r, s));
  };

  // 팔레트 상태. 0 번은 시안의 :root 원본 값이다.
  const P = C.palettes || [];
  let pal = Math.min(saved.pal || 0, Math.max(P.length - 1, 0));
  const applyPal = () => {
    Object.keys(C.base).forEach(k => root.style.removeProperty(k));
    Object.entries(P[pal]?.vars || {}).forEach(([k, v]) => root.style.setProperty(k, v));
  };
  const palVals = i => ({ ...C.base, ...(P[i]?.vars || {}) });

  const save = open => localStorage.setItem(KEY, JSON.stringify({ roles: state, pal, open }));

  const esc = s => String(s).replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
  const label = (f, ko) => { const r = find(f, ko)?.r; return r ? `${f} (${r})` : f; };
  const opts = (list, cur, ko) => list.map(f => `<option value="${esc(f)}"${f === cur ? ' selected' : ''}>${esc(label(f, ko))}</option>`).join('');
  const uniq = a => [...new Set(a)];
  const pool = (src, test) => uniq(src.filter(test).map(f => f.f));
  const group = (name, list, cur, ko) => list.length ? `<optgroup label="${esc(name)}">${opts(list, cur, ko)}</optgroup>` : '';
  // 선택 상자 구성: 원본 → 추천 5개 → 같은 계열의 나머지 레퍼런스 폰트 → (--all 인 경우) Fontsource 전체
  const enList = r => {
    const cur = state[r.var].en, skip = f => f === r.en || r.picks.en.includes(f);
    return group('원본', r.en && !r.picks.en.includes(r.en) ? [r.en] : [], cur, false) + group('추천', r.picks.en, cur, false)
      + group(`레퍼런스 ${r.cat}`, pool(C.fonts, f => f.c === r.cat && !f.k && !skip(f.f)), cur, false)
      + group(`Fontsource ${r.cat}`, pool(C.extra || [], f => f.c === r.cat && !f.k && !skip(f.f)).sort(), cur, false);
  };
  const koList = r => {
    const cur = state[r.var].ko, skip = f => f === r.ko || r.picks.ko.includes(f);
    const cats = uniq(C.fonts.filter(f => f.k).map(f => f.c)).sort((a, b) => (b === r.cat) - (a === r.cat));
    const seen = new Set();
    return `<option value=""${cur ? '' : ' selected'}>(없음)</option>` + group('원본', r.ko && !r.picks.ko.includes(r.ko) ? [r.ko] : [], cur, true) + group('추천', r.picks.ko, cur, true)
      + cats.map(c => group(`레퍼런스 한글 ${c}`, pool(C.fonts, f => f.k && f.c === c && !skip(f.f)).filter(f => !seen.has(f) && seen.add(f)), cur, true)).join('')
      + group('Fontsource 한글', pool(C.extra || [], f => f.k && !skip(f.f)).sort(), cur, true);
  };
  const swatches = i => Object.entries(palVals(i)).map(([k, v]) => `<i title="${esc(k)}: ${esc(v)}" style="background:${esc(v)}"></i>`).join('');
  const palNote = i => P[i] ? `${P[i].why}${P[i].low?.length ? ` [대비 미달: ${P[i].low.join(', ')}]` : ''}` : '';

  const host = document.createElement('div');
  host.setAttribute('data-design-toolbar', '');
  document.body.appendChild(host);
  const sh = host.attachShadow({ mode: 'open' });
  sh.innerHTML = `<style>
    :host { all: initial; }
    .bar { position: fixed; left: 12px; right: 12px; bottom: 12px; z-index: 2147483647; display: flex; flex-direction: column; gap: 6px;
      padding: 8px 12px; background: #111; color: #eee; font: 12px/1.4 system-ui, sans-serif; border-radius: 6px; box-shadow: 0 4px 16px rgba(0,0,0,.35); }
    .row { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px; }
    .bar.closed { left: auto; padding: 6px 10px; }
    .bar.closed .row > :not(.tg), .bar.closed .row + .row { display: none; }
    .grp { display: flex; align-items: center; gap: 6px; min-width: 0; }
    .grp b { font: 600 11px ui-monospace, monospace; color: #9cf; }
    .grp small { color: #888; }
    .sw { display: flex; gap: 2px; }
    .sw i { width: 12px; height: 12px; border-radius: 2px; box-shadow: inset 0 0 0 1px rgba(255,255,255,.15); }
    .why { color: #bbb; flex: 1; min-width: 200px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .why.low { color: #f99; }
    select { max-width: 260px; font: 12px system-ui, sans-serif; background: #222; color: #eee; border: 1px solid #444; border-radius: 4px; padding: 3px 4px; }
    button { font: 12px system-ui, sans-serif; background: #222; color: #eee; border: 1px solid #444; border-radius: 4px; padding: 3px 8px; cursor: pointer; }
    button:hover, select:hover { border-color: #888; }
    button:focus-visible, select:focus-visible { outline: 2px solid #9cf; outline-offset: 1px; }
  </style>
  <div class="bar ${saved.open === false ? 'closed' : ''}">
    <div class="row">
      <button class="tg" title="툴바 접기/펼치기">Aa</button>
      ${P.length ? `<span class="grp pal"><b>팔레트</b><button data-pstep="-1">‹</button><select class="ps">${P.map((p, i) => `<option value="${i}"${i === pal ? ' selected' : ''}>${esc(p.name)}${p.low?.length ? ' (대비 미달)' : ''}</option>`).join('')}</select><button data-pstep="1">›</button><span class="sw"></span></span><span class="why"></span>` : '<span class="why">팔레트 파일 없음</span>'}
      <button class="cp" title="현재 팔레트와 폰트를 CSS 변수로 복사">CSS 복사</button>
      <button class="rs">원래대로</button>
    </div>
    <div class="row">
    ${C.roles.map((r, i) => `<span class="grp role" data-i="${i}"><b>${esc(r.var)}</b>
      <small>EN</small><button data-step="en" data-d="-1">‹</button><select data-lang="en">${enList(r)}</select><button data-step="en" data-d="1">›</button>
      <small>KO</small><button data-step="ko" data-d="-1">‹</button><select data-lang="ko">${koList(r)}</select><button data-step="ko" data-d="1">›</button></span>`).join('')}
    </div>
  </div>`;

  const bar = sh.querySelector('.bar');
  const ps = sh.querySelector('.ps'), why = sh.querySelector('.why');
  const showPal = () => {
    if (!ps) return;
    ps.value = pal;
    sh.querySelector('.sw').innerHTML = swatches(pal);
    why.textContent = palNote(pal);
    why.title = palNote(pal);
    why.classList.toggle('low', !!P[pal]?.low?.length);
  };
  C.roles.forEach(apply);
  applyPal(); showPal();
  sh.querySelector('.tg').onclick = () => { bar.classList.toggle('closed'); save(!bar.classList.contains('closed')); };
  if (ps) {
    ps.onchange = () => { pal = +ps.value; applyPal(); showPal(); save(true); };
    sh.querySelectorAll('[data-pstep]').forEach(b => b.onclick = () => { ps.value = (pal + +b.dataset.pstep + P.length) % P.length; ps.onchange(); });
  }
  sh.querySelectorAll('.role').forEach(el => {
    const r = C.roles[el.dataset.i];
    el.querySelectorAll('select').forEach(s => s.onchange = () => { state[r.var][s.dataset.lang] = s.value; apply(r); save(true); });
    el.querySelectorAll('[data-step]').forEach(b => b.onclick = () => {
      const s = el.querySelector(`select[data-lang="${b.dataset.step}"]`);
      s.selectedIndex = (s.selectedIndex + +b.dataset.d + s.options.length) % s.options.length;
      s.onchange();
    });
  });
  sh.querySelector('.rs').onclick = () => {
    C.roles.forEach(r => { state[r.var] = { en: r.en, ko: r.ko }; apply(r); });
    sh.querySelectorAll('.role').forEach(el => { const r = C.roles[el.dataset.i]; el.querySelector('[data-lang=en]').value = r.en; el.querySelector('[data-lang=ko]').value = r.ko; });
    pal = 0; applyPal(); showPal();
    save(true);
  };
  sh.querySelector('.cp').onclick = e => {
    const vals = palVals(pal);
    const lines = [...(P.length ? Object.keys(C.base).map(k => `  ${k}: ${vals[k]};`) : []), ...C.roles.map(r => `  ${r.var}: ${value(r, state[r.var])};`)];
    const head = P.length ? `/* 팔레트: ${P[pal].name} */\n` : '';
    navigator.clipboard.writeText(`${head}:root {\n${lines.join('\n')}\n}`).then(() => { e.target.textContent = '복사됨'; setTimeout(() => e.target.textContent = 'CSS 복사', 1200); });
  };
})();
