/* Brawl Stars Analytics - CSE 111 Checkpoint 3 frontend */
'use strict';

const state = { queries: [], sections: {}, meta: null, values: {}, current: null };
const $ = (s, el = document) => el.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = n => n == null ? '–' : Number(n).toLocaleString(undefined, { maximumFractionDigits: 2 });
const pct = n => n == null ? '–' : `${Number(n).toFixed(1)}%`;
const enc = s => encodeURIComponent(s);
const cleanName = s => String(s ?? '').replace(/<\/?c\d*>/g, '');  // strip in-game colour codes

// ------------------------------------------------------------------ lookups
// validated light-mode categorical steps (surface #fffaf0); always paired with a text label
const CLASS_COLOR = {
  'Assassin': '#257de0', 'Tank': '#f47230', 'Support': '#00b894', 'Controller': '#f2a600',
  'Marksman': '#ee7fac', 'Damage Dealer': '#008a17', 'Artillery': '#6a4ce2',
};
const classColor = a => CLASS_COLOR[a] || '#b9b0c6';

const MODES = {
  gemGrab:     { label: 'Gem Grab',     c: '#a35cff', icon: '<path d="M12 2 21 9 12 22 3 9Z"/><path d="M3 9h18M8 9l4 13 4-13M8 9l4-7 4 7" fill="none" stroke="#0005" stroke-width="1.2"/>' },
  brawlBall:   { label: 'Brawl Ball',   c: '#3b82f6', icon: '<circle cx="12" cy="12" r="10"/><path d="M12 7l4 3-1.5 5h-5L8 10Z" fill="#0006"/>' },
  bounty:      { label: 'Bounty',       c: '#22c3e6', icon: '<path d="M12 2l3 6.5 7 .8-5.2 4.8 1.5 7L12 17.6 5.7 21l1.5-7L2 9.3l7-.8Z"/>' },
  heist:       { label: 'Heist',        c: '#e05297', icon: '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="12" cy="12" r="4" fill="#0006"/><path d="M12 8v8M8 12h8" stroke="#0006" stroke-width="1.2"/>' },
  hotZone:     { label: 'Hot Zone',     c: '#ef4444', icon: '<circle cx="12" cy="12" r="10" opacity=".35"/><circle cx="12" cy="12" r="6.5" opacity=".65"/><circle cx="12" cy="12" r="3"/>' },
  knockout:    { label: 'Knockout',     c: '#f59e0b', icon: '<path d="M12 2a9 9 0 0 0-9 9c0 3 1.5 5 3.5 6.3V21h11v-3.7C19.5 16 21 14 21 11a9 9 0 0 0-9-9Z"/><circle cx="8.5" cy="11" r="2.2" fill="#0007"/><circle cx="15.5" cy="11" r="2.2" fill="#0007"/>' },
  airHockey:   { label: 'Air Hockey',   c: '#14b8a6', icon: '<ellipse cx="12" cy="14" rx="10" ry="5"/><ellipse cx="12" cy="11" rx="10" ry="5" opacity=".7"/>' },
  basketBrawl: { label: 'Basket Brawl', c: '#f97316', icon: '<circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2v20M5 5c4 4 4 10 0 14M19 5c-4 4-4 10 0 14" fill="none" stroke="#0006" stroke-width="1.3"/>' },
  brawlArena:  { label: 'Brawl Arena',  c: '#8b5cf6', icon: '<path d="M12 2l8 3v6c0 5-3.5 9-8 11-4.5-2-8-6-8-11V5Z"/>' },
  deathmatch:  { label: 'Deathmatch',   c: '#94a3b8', icon: '<circle cx="12" cy="12" r="8" fill="none" stroke="currentColor" stroke-width="2.4"/><path d="M12 1v6M12 17v6M1 12h6M17 12h6" stroke="currentColor" stroke-width="2.4"/>' },
};
// modes added later by Live Import get a readable label ("searchAndDestroy" -> "Search And Destroy") and a generic bolt icon
const prettyMode = m => String(m || '').replace(/([a-z])([A-Z])/g, '$1 $2').replace(/^./, c => c.toUpperCase());
const modeInfo = m => MODES[m] || { label: prettyMode(m), c: '#8d849f', icon: '<path d="M13 2 4 14h6l-1 8 9-12h-6Z"/>' };
const modeSvg = m => `<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">${modeInfo(m).icon}</svg>`;
const modeTag = m => `<span class="mode" style="--c:${modeInfo(m).c}">${modeSvg(m)}<span>${esc(modeInfo(m).label)}</span></span>`;

let BRAWLER_BY_ID = new Map(), BRAWLER_BY_NAME = new Map(), MAP_BY_NAME = new Map(), MAP_BY_ID = new Map();

const PORTRAIT = id => `https://cdn.brawlify.com/brawlers/borderless/${id}.png`;
function portrait(id, size = 32) {
  const b = BRAWLER_BY_ID.get(Number(id));
  const name = b ? b.name : '?';
  const initials = name.split(/[\s.-]+/).filter(Boolean).map(w => w[0]).join('').slice(0, 2);
  return `<span class="pf" style="--size:${size}px;--c:${classColor(b && b.archetype)}"><i>${esc(initials)}</i>` +
         `<img src="${PORTRAIT(id)}" alt="${esc(name)}" loading="lazy" onerror="this.remove()"></span>`;
}
const classBadge = a => a ? `<span class="badge" style="--c:${classColor(a)}">${esc(a)}</span>` : '<span class="badge" style="--c:#b9b0c6">Unclassified</span>';
const brawlerLink = (id, name, size = 26) => `<a class="ent" href="#/brawler/${id}">${portrait(id, size)}<span>${esc(name)}</span></a>`;
const mapLink = (name, id) => {
  const m = id != null ? MAP_BY_ID.get(Number(id)) : MAP_BY_NAME.get(name);
  return m ? `<a class="ent" href="#/map/${m.id}" style="--c:${modeInfo(m.mode).c}"><span class="mode" style="--c:${modeInfo(m.mode).c}">${modeSvg(m.mode)}</span><span>${esc(m.name)}</span></a>` : esc(name);
};
const playerLink = (tag, name) => `<a class="link" href="#/player/${enc(tag)}">${esc(name ? cleanName(name) : tag)}</a>`;
const clubLink = (tag, name) => tag ? `<a class="link" href="#/club/${enc(tag)}">${esc(name ? cleanName(name) : tag)}</a>` : '<span class="hint">No club</span>';
function when(s) {
  if (!s || s.length < 15) return esc(s);
  const d = new Date(`${s.slice(0, 4)}-${s.slice(4, 6)}-${s.slice(6, 8)}T${s.slice(9, 11)}:${s.slice(11, 13)}:${s.slice(13, 15)}Z`);
  return isNaN(d) ? esc(s) : d.toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' });
}
const dur = s => s == null ? '–' : `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, '0')}`;

// ------------------------------------------------------------------ API
const sqlLog = [];  // SQL shown by the "SQL" chips on explore panels
async function post(url, body) {
  const res = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }).then(r => r.json());
  if (res.error) throw new Error(res.error);
  if (res.columns) res.objects = res.rows.map(r => Object.fromEntries(res.columns.map((c, i) => [c, r[i]])));
  return res;
}
const X = (key, params = {}) => post('/api/explore', { key, params });          // supplementary read-only query
const S = (id, params = {}) => post('/api/run', { id, params, commit: false });  // one of the 31 statements

// "source" chips: link to a statement, or open the SQL of a supplementary query
const srcStmt = (...ids) => ids.map(id => `<a class="src" href="#/sql/${id}" title="Open this statement on the SQL page">Statement ${String(id).padStart(2, '0')}</a>`).join('');
function srcX(res, title) {
  const i = sqlLog.push({ title, sql: res.sql, params: res.params }) - 1;
  return `<button class="src x" data-sql="${i}" title="Show the SQL behind this panel">SQL</button>`;
}

// ------------------------------------------------------------------ UI pieces
function panel(id, title, desc = '', cls = '') {
  return `<section class="panel ${cls}" id="${id}"><header><h3>${title}${desc ? `<span class="desc">${desc}</span>` : ''}</h3><div class="srcs"></div></header>
          <div class="body"><div class="loading">Loading</div></div></section>`;
}
function fill(id, html, src = '') {
  const el = document.getElementById(id); if (!el) return;
  el.querySelector('.body').innerHTML = html;
  if (src) el.querySelector('.srcs').innerHTML = src;
}
function failed(id, e) { fill(id, `<div class="err">${esc(e.message)}</div>`); }
async function load(id, fn) { try { await fn(); } catch (e) { failed(id, e); } }
const kpi = (l, v, s = '') => `<div class="kpi"><div class="l">${l}</div><div class="v">${v}</div>${s ? `<div class="s">${s}</div>` : ''}</div>`;

/* Horizontal bar chart. rows: {label, value, tip, color, valueHtml}. One series -> no legend. */
function hbars(rows, { max, color } = {}) {
  if (!rows.length) return '<div class="empty">No data.</div>';
  const top = max ?? Math.max(...rows.map(r => r.value), 1);
  return `<div class="bars">` + rows.map(r => `<div class="row-hit" data-tip="${esc(r.tip || '')}">
      <div class="lab">${r.label}</div>
      <div class="track"><div class="bar" style="width:${Math.max(0, r.value / top * 100)}%;--c:${r.color || color || 'var(--s1)'}"></div></div>
      <div class="val">${r.valueHtml ?? `<b>${fmt(r.value)}</b>`}</div></div>`).join('') + `</div>`;
}

/* Generic table with entity-aware cells */
function cell(col, v, row, cols, changed) {
  const cls = c => `<td class="${c}${changed ? ' changed' : ''}">`;
  const get = name => { const i = cols.indexOf(name); return i < 0 ? undefined : row[i]; };
  if (v === null || v === undefined) return `${cls('')}<span class="null">NULL</span></td>`;
  switch (col) {
    case 'result': return `${cls('')}<span class="result ${esc(v)}">${esc(v)}</span></td>`;
    case 'brawler_name': {
      const id = get('brawler_id') ?? (BRAWLER_BY_NAME.get(v) || {}).id;
      return `${cls('')}${id ? brawlerLink(id, v, 24) : esc(v)}</td>`;
    }
    case 'map_name': return `${cls('')}${mapLink(v, get('map_id'))}</td>`;
    case 'mode_name': return `${cls('')}${modeTag(v)}</td>`;
    case 'archetype': return `${cls('')}${classBadge(v)}</td>`;
    case 'player_tag': return `${cls('')}<a class="link" href="#/player/${enc(v)}">${esc(v)}</a></td>`;
    case 'club_tag': return `${cls('')}<a class="link" href="#/club/${enc(v)}">${esc(v)}</a></td>`;
    case 'club_name': case 'player_name': return `${cls('')}${esc(cleanName(v))}</td>`;
    case 'battle_time': case 'first_battle': case 'last_battle': return `${cls('')}${when(v)}</td>`;
  }
  if (typeof v === 'number') return `${cls('n')}${/_id$/.test(col) ? v : fmt(v)}</td>`;
  return `${cls('')}${esc(v)}</td>`;
}
function table(res, compareTo) {
  if (!res.columns.length) return '<div class="empty">No columns.</div>';
  const numCol = res.columns.map((_, i) => res.rows.some(r => typeof r[i] === 'number'));
  const head = `<thead><tr>${res.columns.map((c, i) => `<th class="${numCol[i] ? 'n' : ''}">${esc(c)}</th>`).join('')}</tr></thead>`;
  if (!res.rows.length) return `<div class="tbl-wrap"><table>${head}</table><div class="empty">No rows.</div></div>`;
  const prev = compareTo ? new Map(compareTo.rows.map(r => [r[0], r])) : null;
  return `<div class="tbl-wrap"><table>${head}<tbody>` + res.rows.map(r => {
    const old = prev && prev.get(r[0]);
    return '<tr>' + r.map((v, i) => cell(res.columns[i], v, r, res.columns, prev && (!old || old[i] !== v))).join('') + '</tr>';
  }).join('') + '</tbody></table></div>';
}

// ------------------------------------------------------------------ pages
const view = () => $('#view');
const page = html => { view().innerHTML = `<div class="page">${html}</div>`; view().scrollTop = 0; };

/* ===== Dashboard ===== */
async function pageDashboard() {
  page(`<h2 class="title">Dashboard</h2><p class="sub" id="dashSub">A snapshot of everything recorded in the database.</p>
    <div class="kpis" id="kpis"><div class="loading">Loading</div></div>
    <div class="grid">
      ${panel('pModes', 'Matches by game mode', 'Every mode, including those with zero recorded matches')}
      ${panel('pTopB', 'Most-played brawlers', 'Total recorded appearances; hover for win rate')}
      ${panel('pClass', 'Class popularity', 'Appearances by brawler class')}
      ${panel('pTypes', 'Battle types', 'Recorded matches per battle type')}
      ${panel('pPlayers', 'Top players by trophies')}
      ${panel('pClubs', 'Largest clubs in the dataset', 'Clubs with the most recorded members')}
      ${panel('pHot', 'Busiest map + brawler pairs', 'From the Checkpoint2_MapBrawlerPerformance view', 'span-all')}
    </div>`);

  load('kpis', async () => {
    const r = await X('overview'); const o = r.objects[0];
    $('#kpis').innerHTML = kpi('Players', fmt(o.players), `${fmt(o.players_with_matches)} with recorded matches`) +
      kpi('Matches', fmt(o.matches), `avg length ${dur(o.average_duration_seconds)}`) +
      kpi('Match appearances', fmt(o.appearances), '6 per 3v3 match') +
      kpi('Clubs', fmt(o.clubs)) + kpi('Brawlers', fmt(o.brawlers)) + kpi('Maps', fmt(o.maps));
    $('#dashSub').innerHTML = `A snapshot of everything recorded in the database: matches from ${when(o.first_battle)} to ${when(o.last_battle)}. ${srcX(r, 'Dashboard totals')}`;
  });
  load('pModes', async () => {
    const r = await S(16);
    fill('pModes', hbars(r.objects.map(o => ({ label: modeTag(o.mode_name), value: o.match_count, color: 'var(--s1)',
      tip: `${modeInfo(o.mode_name).label}: ${fmt(o.match_count)} matches` }))), srcStmt(16));
  });
  load('pTopB', async () => {
    const r = await X('top_brawlers', { limit: 10 });
    fill('pTopB', hbars(r.objects.map(o => ({ label: brawlerLink(o.brawler_id, o.brawler_name, 26), value: o.appearances,
      valueHtml: `<b>${fmt(o.appearances)}</b> · ${pct(o.win_rate_percent)} WR`,
      tip: `${o.brawler_name} (${o.archetype})\n${fmt(o.appearances)} appearances, ${fmt(o.wins)} wins\nWin rate ${pct(o.win_rate_percent)}` }))), srcX(r, 'Most-played brawlers'));
  });
  load('pClass', async () => {
    const r = await X('class_usage');
    fill('pClass', hbars(r.objects.map(o => ({ label: classBadge(o.archetype), value: o.appearances, color: classColor(o.archetype),
      valueHtml: `<b>${fmt(o.appearances)}</b> · ${pct(o.win_rate_percent)} WR`,
      tip: `${o.archetype}: ${fmt(o.appearances)} appearances\nWin rate ${pct(o.win_rate_percent)}` }))), srcX(r, 'Class popularity'));
  });
  load('pTypes', async () => {
    const r = await X('battle_types');
    fill('pTypes', hbars(r.objects.map(o => ({ label: esc(o.battle_type), value: o.matches, tip: `${o.battle_type}: ${fmt(o.matches)} matches` }))), srcX(r, 'Battle types'));
  });
  load('pPlayers', async () => {
    const r = await X('top_players', { limit: 10 });
    fill('pPlayers', `<div class="list">` + r.objects.map((o, i) => `<a class="row" href="#/player/${enc(o.player_tag)}">
      <span class="rank">${i + 1}</span><div class="main"><div class="n">${esc(cleanName(o.player_name))}</div>
      <div class="m">${esc(o.player_tag)}${o.club_name ? ' · ' + esc(cleanName(o.club_name)) : ''}</div></div>
      <div class="num">${fmt(o.trophies)}<small>trophies</small></div></a>`).join('') + `</div>`, srcX(r, 'Top players'));
  });
  load('pClubs', async () => {
    const r = await X('top_clubs', { limit: 10 });
    fill('pClubs', `<div class="list">` + r.objects.map((o, i) => `<a class="row" href="#/club/${enc(o.club_tag)}">
      <span class="rank">${i + 1}</span><div class="main"><div class="n">${esc(cleanName(o.club_name))}</div>
      <div class="m">${esc(o.club_tag)} · ${esc(o.club_type)} · requires ${fmt(o.required_trophies)}</div></div>
      <div class="num">${o.recorded_members}<small>members</small></div></a>`).join('') + `</div>`, srcX(r, 'Largest clubs'));
  });
  load('pHot', async () => {
    const r = await S(31, { limit: 10 });
    fill('pHot', table(r), srcStmt(30, 31));
  });
}

/* ===== Brawler gallery ===== */
const gallery = { cls: 'All', q: '', sort: 'name', data: null };
async function pageBrawlers() {
  page(`<h2 class="title">Brawlers</h2>
    <p class="sub">All ${state.meta.brawlers.length} brawlers in the database. Filtering by class runs <a class="link" href="#/sql/2">Statement 02</a>;
      searching runs <a class="link" href="#/sql/5">Statement 05</a>.</p>
    <div class="toolbar">
      <input class="search" id="bq" placeholder="Search brawlers…" value="${esc(gallery.q)}">
      <div class="chips" id="bcls"></div><span class="grow"></span>
      <label class="hint">Sort <select id="bsort">
        <option value="name">Name</option><option value="appearances">Most played</option>
        <option value="win">Win rate</option><option value="owners">Most owned</option></select></label>
    </div>
    <div id="bgrid"><div class="loading">Loading</div></div>`);
  $('#bsort').value = gallery.sort;
  const classes = ['All', ...Object.keys(CLASS_COLOR)];
  $('#bcls').innerHTML = classes.map(c => `<button class="chip-btn ${gallery.cls === c ? 'on' : ''}" data-c="${esc(c)}" style="--c:${classColor(c)}">
    ${c === 'All' ? '' : '<span class="dot"></span>'}${esc(c)}</button>`).join('');
  $('#bcls').onclick = e => { const b = e.target.closest('button'); if (!b) return; gallery.cls = b.dataset.c;
    for (const x of $('#bcls').children) x.classList.toggle('on', x === b); renderGallery(); };
  $('#bsort').onchange = e => { gallery.sort = e.target.value; renderGallery(); };
  let t; $('#bq').oninput = e => { clearTimeout(t); t = setTimeout(() => { gallery.q = e.target.value.trim(); renderGallery(); }, 200); };
  try {
    if (!gallery.data) gallery.data = (await X('brawler_list')).objects;
    renderGallery();
  } catch (e) { $('#bgrid').innerHTML = `<div class="err">${esc(e.message)}</div>`; }
}
async function renderGallery() {
  const grid = $('#bgrid'); if (!grid || !gallery.data) return;
  let rows = gallery.data;
  try {
    // run the actual course statements to filter
    if (gallery.cls !== 'All') { const ids = new Set((await S(2, { archetype: gallery.cls })).objects.map(o => o.brawler_id)); rows = rows.filter(r => ids.has(r.brawler_id)); }
    if (gallery.q) { const ids = new Set((await S(5, { name_part: gallery.q })).objects.map(o => o.brawler_id)); rows = rows.filter(r => ids.has(r.brawler_id)); }
  } catch (e) { grid.innerHTML = `<div class="err">${esc(e.message)}</div>`; return; }
  const key = { name: (a, b) => a.brawler_name.localeCompare(b.brawler_name),
    appearances: (a, b) => b.appearances - a.appearances, owners: (a, b) => b.owners - a.owners,
    win: (a, b) => (b.appearances >= 30 ? b.win_rate_percent : -1) - (a.appearances >= 30 ? a.win_rate_percent : -1) }[gallery.sort];
  rows = [...rows].sort(key);
  grid.innerHTML = rows.length ? `<div class="gallery">` + rows.map((o, i) => `<a class="bcard" href="#/brawler/${o.brawler_id}" style="--c:${classColor(o.archetype)};--i:${i}">
      ${portrait(o.brawler_id, 76)}<div class="name">${esc(o.brawler_name)}</div>${classBadge(o.archetype)}
      <div class="stat">${o.appearances ? `<b>${fmt(o.appearances)}</b> games · <b>${pct(o.win_rate_percent)}</b>` : 'No recorded matches'}</div>
    </a>`).join('') + `</div>` + (gallery.sort === 'win' ? '<p class="hint">Win-rate sort only ranks brawlers with at least 30 recorded games.</p>' : '')
    : '<div class="empty">No brawlers match.</div>';
}

/* ===== Brawler detail ===== */
async function pageBrawler(id) {
  id = Number(id);
  const b = BRAWLER_BY_ID.get(id);
  if (!b) return page(`<div class="empty">Unknown brawler ${esc(id)}.</div>`);
  const list = state.meta.brawlers, i = list.findIndex(x => x[0] === id);
  const prev = list[(i - 1 + list.length) % list.length], next = list[(i + 1) % list.length];
  page(`<div class="crumbs"><a href="#/brawlers">Brawlers</a> / ${esc(b.name)}</div>
    <div class="hero" style="--c:${classColor(b.archetype)}">
      ${portrait(id, 128)}
      <div><h2>${esc(b.name)}</h2><div class="meta">${classBadge(b.archetype)}<span>ID ${id}</span></div></div>
      <div class="nav"><a class="ghost" href="#/brawler/${prev[0]}">← ${esc(prev[1])}</a><a class="ghost" href="#/brawler/${next[0]}">${esc(next[1])} →</a></div>
    </div>
    <div class="kpis" id="bk"><div class="loading">Loading</div></div>
    <div class="grid">
      ${panel('bMaps', 'Best maps', 'Highest win rate, at least 10 recorded games (from the Statement 30 view)')}
      ${panel('bModes', 'Games by mode', 'Hover for win rate')}
      ${panel('bOwners', 'Top owners', 'Players with the most trophies on this brawler')}
      ${panel('bSame', b.archetype ? `Other ${esc(b.archetype)} brawlers` : 'Other brawlers', 'Same class')}
    </div>`);
  load('bk', async () => {
    const r = await X('brawler_detail', { brawler_id: id }); const o = r.objects[0];
    $('#bk').innerHTML = kpi('Recorded games', fmt(o.appearances)) + kpi('Wins', fmt(o.wins)) +
      kpi('Win rate', pct(o.win_rate_percent), o.appearances < 30 ? 'small sample' : '') +
      kpi('Owned by', fmt(o.owners), 'players') + kpi('Average power', o.average_power_level ?? '–', 'out of 11');
  });
  load('bMaps', async () => {
    const r = await X('brawler_maps', { brawler_id: id, min_appearances: 10 });
    fill('bMaps', hbars(r.objects.map(o => ({ label: mapLink(o.map_name, o.map_id), value: o.win_rate_percent,
      valueHtml: `<b>${pct(o.win_rate_percent)}</b> · ${o.appearances} games`, tip: `${o.map_name}\n${o.wins} wins in ${o.appearances} games` })), { max: 100 }), srcX(r, `Best maps for ${b.name}`));
  });
  load('bModes', async () => {
    const r = await X('brawler_modes', { brawler_id: id });
    fill('bModes', hbars(r.objects.map(o => ({ label: modeTag(o.mode_name), value: o.appearances,
      valueHtml: `<b>${fmt(o.appearances)}</b> · ${pct(o.win_rate_percent)} WR`, tip: `${modeInfo(o.mode_name).label}\n${fmt(o.appearances)} games, ${pct(o.win_rate_percent)} win rate` }))), srcX(r, `${b.name} by mode`));
  });
  load('bOwners', async () => {
    const r = await X('brawler_owners', { brawler_id: id });
    fill('bOwners', r.objects.length ? `<div class="list">` + r.objects.map((o, k) => `<a class="row" href="#/player/${enc(o.player_tag)}">
      <span class="rank">${k + 1}</span><div class="main"><div class="n">${esc(cleanName(o.player_name))}</div><div class="m">${esc(o.player_tag)} · <span class="pl">${o.power_level}</span> power</div></div>
      <div class="num">${fmt(o.brawler_trophies)}<small>trophies</small></div></a>`).join('') + `</div>` : '<div class="empty">Nobody owns this brawler in the dataset.</div>', srcX(r, `Top ${b.name} owners`));
  });
  load('bSame', async () => {
    if (!b.archetype) return fill('bSame', '<div class="empty">This brawler has no class in the database.</div>');
    const r = await S(2, { archetype: b.archetype });
    fill('bSame', `<div class="owned">` + r.objects.filter(o => o.brawler_id !== id).map(o => `<a href="#/brawler/${o.brawler_id}" style="--c:${classColor(o.archetype)}">
      ${portrait(o.brawler_id, 52)}<span class="name">${esc(o.brawler_name)}</span></a>`).join('') + `</div>`, srcStmt(2));
  });
}

/* ===== Maps ===== */
const mapsState = { mode: 0 };
async function pageMaps() {
  page(`<h2 class="title">Maps</h2>
    <p class="sub">${state.meta.maps.length} maps across ${state.meta.options.modes.length} game modes. Filtering by mode runs <a class="link" href="#/sql/3">Statement 03</a>;
      top picks come from <a class="link" href="#/sql/26">Statement 26</a>.</p>
    <div class="toolbar"><div class="chips" id="mmodes"></div></div>
    <div id="mgrid"><div class="loading">Loading</div></div>`);
  const modes = state.meta.options.modes;
  $('#mmodes').innerHTML = `<button class="chip-btn ${mapsState.mode ? '' : 'on'}" data-m="0">All modes</button>` + modes.map(m => {
    const name = m.label.split(' - ')[1];
    return `<button class="chip-btn ${mapsState.mode == m.value ? 'on' : ''}" data-m="${m.value}" style="--c:${modeInfo(name).c}"><span class="dot"></span>${esc(modeInfo(name).label)}</button>`;
  }).join('');
  $('#mmodes').onclick = e => { const b = e.target.closest('button'); if (!b) return; mapsState.mode = +b.dataset.m;
    for (const x of $('#mmodes').children) x.classList.toggle('on', x === b); renderMaps(); };
  renderMaps();
}
let mapCache = null;
async function renderMaps() {
  const grid = $('#mgrid');
  try {
    if (!mapCache) {
      const [list, top] = await Promise.all([X('map_list'), S(26)]);
      const picks = new Map();
      for (const o of top.objects) { if (!picks.has(o.map_name)) picks.set(o.map_name, []); picks.get(o.map_name).push(o); }
      mapCache = { list: list.objects, picks };
    }
    let rows = mapCache.list;
    if (mapsState.mode) { const ids = new Set((await S(3, { mode_id: mapsState.mode })).objects.map(o => o.map_id)); rows = rows.filter(r => ids.has(r.map_id)); }
    grid.innerHTML = `<div class="maps">` + rows.map((o, i) => {
      const mi = modeInfo(o.mode_name), picks = mapCache.picks.get(o.map_name) || [];
      return `<a class="mcard" href="#/map/${o.map_id}" style="--c:${mi.c};--i:${i}">
        <div class="art">${modeSvg(o.mode_name)}<span class="mlabel" style="--c:#fff">${modeSvg(o.mode_name)}${esc(mi.label)}</span></div>
        <div class="body"><div class="name">${esc(o.map_name)}</div>
          <div class="info"><span>${o.matches ? `<b>${fmt(o.matches)}</b> matches` : 'No recorded matches'}</span>
          <span class="picks" title="Most-used brawler(s)">${picks.slice(0, 3).map(p => portrait((BRAWLER_BY_NAME.get(p.brawler_name) || {}).id, 28)).join('')}
            ${picks.length > 3 ? `<span class="hint">+${picks.length - 3}</span>` : ''}</span></div></div></a>`;
    }).join('') + `</div>`;
  } catch (e) { grid.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
}

/* ===== Map detail ===== */
async function pageMap(id) {
  id = Number(id);
  const m = MAP_BY_ID.get(id);
  if (!m) return page(`<div class="empty">Unknown map ${esc(id)}.</div>`);
  const mi = modeInfo(m.mode);
  page(`<div class="crumbs"><a href="#/maps">Maps</a> / ${esc(m.name)}</div>
    <div class="hero" style="--c:${mi.c}"><div class="watermark">${modeSvg(m.mode)}</div>
      <div><h2>${esc(m.name)}</h2><div class="meta">${modeTag(m.mode)}<span>Map ID ${id}</span></div></div></div>
    <div class="kpis" id="mk"><div class="loading">Loading</div></div>
    <div class="grid">
      ${panel('mUsed', 'Most-used brawlers', 'Appearances on this map; hover for win rate')}
      ${panel('mWin', 'Best win rates', `<label>Min games <select id="minApp"><option>5</option><option selected>10</option><option>30</option></select></label>`)}
      ${panel('mTypes', 'Battle types')}
      ${panel('mBoth', 'Players who won here and on the most-played other map', 'INTERSECT of two sets of winners')}
    </div>`);
  load('mk', async () => {
    const r = await X('map_detail', { map_id: id }); const o = r.objects[0];
    $('#mk').innerHTML = kpi('Recorded matches', fmt(o.matches)) + kpi('Average length', dur(o.average_duration_seconds), 'minutes') +
      kpi('First match', o.first_battle ? when(o.first_battle) : '–') + kpi('Latest match', o.last_battle ? when(o.last_battle) : '–');
  });
  load('mUsed', async () => {
    const r = await X('map_most_used', { map_id: id });
    fill('mUsed', hbars(r.objects.map(o => ({ label: brawlerLink(o.brawler_id, o.brawler_name, 26), value: o.appearances,
      valueHtml: `<b>${fmt(o.appearances)}</b> · ${pct(o.win_rate_percent)} WR`, tip: `${o.brawler_name}\n${o.wins} wins in ${o.appearances} games` }))), srcX(r, `Most-used on ${m.name}`));
  });
  const loadWin = () => load('mWin', async () => {
    const r = await S(13, { map_name: m.name, min_appearances: +$('#minApp').value, limit: 10 });
    fill('mWin', r.objects.length ? hbars(r.objects.map(o => ({ label: brawlerLink((BRAWLER_BY_NAME.get(o.brawler_name) || {}).id, o.brawler_name, 26),
      value: o.win_rate_percent, valueHtml: `<b>${pct(o.win_rate_percent)}</b> · ${o.appearances} games`, tip: `${o.brawler_name}\n${o.wins} wins in ${o.appearances} games` })), { max: 100 })
      : '<div class="empty">No brawler has that many games here. Lower the minimum.</div>', srcStmt(13));
  });
  $('#minApp').onchange = loadWin; loadWin();
  load('mTypes', async () => {
    const r = await X('map_battle_types', { map_id: id });
    fill('mTypes', hbars(r.objects.map(o => ({ label: esc(o.battle_type), value: o.matches, tip: `${o.battle_type}: ${o.matches} matches` }))), srcX(r, `Battle types on ${m.name}`));
  });
  load('mBoth', async () => {
    const r = await S(23, { map_name: m.name, limit: 40 });
    fill('mBoth', r.objects.length ? `<div class="tag-row">${r.objects.map(o => `<a href="#/player/${enc(o.player_tag)}">${esc(o.player_tag)}</a>`).join('')}</div>`
      : '<div class="empty">No player has wins on both maps.</div>', srcStmt(23));
  });
}

/* ===== Players & clubs search ===== */
async function pagePlayers() {
  page(`<h2 class="title">Players &amp; Clubs</h2><p class="sub">Search by name or tag (with or without #).</p>
    <div class="grid">
      <section class="panel"><header><h3>Players</h3><div class="srcs" id="psSrc"></div></header>
        <input class="search" id="pq" placeholder="e.g. Momo or #Q2JU8GRVJ" style="width:100%;margin-bottom:12px"><div id="pres"><div class="loading">Loading</div></div></section>
      <section class="panel"><header><h3>Clubs</h3><div class="srcs" id="csSrc"></div></header>
        <input class="search" id="cq" placeholder="e.g. Provocation or #82JL08JUP" style="width:100%;margin-bottom:12px"><div id="cres"><div class="loading">Loading</div></div></section>
    </div>`);
  const playerRows = objs => objs.length ? `<div class="list">` + objs.map(o => `<a class="row" href="#/player/${enc(o.player_tag)}">
      <div class="main"><div class="n">${esc(cleanName(o.player_name))}</div><div class="m">${esc(o.player_tag)}${o.club_name ? ' · ' + esc(cleanName(o.club_name)) : ''}</div></div>
      <div class="num">${fmt(o.trophies)}<small>trophies</small></div></a>`).join('') + `</div>` : '<div class="empty">No players found.</div>';
  const clubRows = objs => objs.length ? `<div class="list">` + objs.map(o => `<a class="row" href="#/club/${enc(o.club_tag)}">
      <div class="main"><div class="n">${esc(cleanName(o.club_name))}</div><div class="m">${esc(o.club_tag)} · ${esc(o.club_type)}</div></div>
      <div class="num">${o.recorded_members}<small>members</small></div></a>`).join('') + `</div>` : '<div class="empty">No clubs found.</div>';
  const searchP = async q => { try {
      const r = q ? await X('player_search', { q }) : await X('top_players', { limit: 15 });
      $('#pres').innerHTML = (q ? '' : '<p class="hint">Top players by trophies</p>') + playerRows(r.objects); $('#psSrc').innerHTML = srcX(r, 'Player search');
    } catch (e) { $('#pres').innerHTML = `<div class="err">${esc(e.message)}</div>`; } };
  const searchC = async q => { try {
      const r = q ? await X('club_search', { q }) : await X('top_clubs', { limit: 15 });
      $('#cres').innerHTML = (q ? '' : '<p class="hint">Clubs with the most recorded members</p>') + clubRows(r.objects); $('#csSrc').innerHTML = srcX(r, 'Club search');
    } catch (e) { $('#cres').innerHTML = `<div class="err">${esc(e.message)}</div>`; } };
  let t1, t2;
  $('#pq').oninput = e => { clearTimeout(t1); t1 = setTimeout(() => searchP(e.target.value.trim()), 250); };
  $('#cq').oninput = e => { clearTimeout(t2); t2 = setTimeout(() => searchC(e.target.value.trim()), 250); };
  searchP(''); searchC('');
}

/* ===== Player profile ===== */
async function pagePlayer(tag) {
  page(`<div class="crumbs"><a href="#/players">Players</a> / ${esc(tag)}</div><div id="phero"><div class="loading">Loading</div></div>
    <div class="kpis" id="pk"></div>
    <div class="grid">
      ${panel('pMode', 'Performance by game mode', 'Recorded wins, losses and draws')}
      ${panel('pRecent', 'Recent matches', 'Latest 10 recorded matches')}
      ${panel('pOwned', 'Highest-trophy brawlers', 'Top 10 owned brawlers', 'span-all')}
    </div>`);
  let prof;
  try { prof = (await S(1, { player_tag: tag })).objects[0]; } catch (e) { return $('#phero').innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  if (!prof) { $('#phero').innerHTML = `<div class="empty">No player with tag ${esc(tag)} in the database.
      <a class="link" href="#/import/${enc(tag)}">Import them from the Brawl Stars API</a> or <a class="link" href="#/players">search players</a>.</div>`; $('.grid').remove(); return; }
  const club = (await X('player_club', { player_tag: tag }).catch(() => ({ objects: [{}] }))).objects[0] || {};
  const name = cleanName(prof.player_name);
  $('#phero').innerHTML = `<div class="hero" style="--c:var(--sun)"><div class="avatar">${esc([...name][0] || '?')}</div>
    <div><h2>${esc(name)}</h2><div class="meta"><span>${esc(prof.player_tag)}</span>
      ${club.club_tag ? `<span>· ${esc(prof.club_role)} of ${clubLink(club.club_tag, club.club_name)}</span>` : '<span>· No club</span>'}
      <a class="src" href="#/sql/1">Statement 01</a></div></div>
      <div class="nav" style="flex-direction:column;align-items:flex-end"><button class="run" id="pull">↻ Pull latest battles</button><span class="hint" id="pullMsg"></span></div></div>`;
  $('#pull').onclick = async () => {
    const btn = $('#pull'), msg = $('#pullMsg');
    if (!(await importStatus()).configured) { location.hash = `#/import/${enc(tag)}`; return; }
    btn.disabled = true; btn.textContent = 'Pulling…'; msg.textContent = 'Contacting the Brawl Stars API';
    try {
      const r = await runImport(tag, true);
      invalidateCaches(); await reloadMeta();
      sessionStorage.setItem('pullMsg', `Pulled ${r.stats.battles_in_log} battles: ${r.stats.new_matches} new, ${r.stats.duplicates} already stored, ${r.stats.skipped_not_3v3} not 3v3.`);
      pagePlayer(tag);
    } catch (e) { msg.textContent = e.message; btn.disabled = false; btn.textContent = '↻ Pull latest battles'; }
  };
  const done = sessionStorage.getItem('pullMsg');
  if (done) { sessionStorage.removeItem('pullMsg'); $('#pullMsg').textContent = done; }
  $('#pk').innerHTML = kpi('Trophies', fmt(prof.trophies)) + kpi('3v3 victories', fmt(prof.three_vs_three_victories)) +
    kpi('Ranked ELO', fmt(prof.ranked_elo)) + kpi('Recorded matches', fmt(club.recorded_matches)) + kpi('Brawlers owned', fmt(club.brawlers_owned));
  load('pMode', async () => {
    const r = await S(29, { player_tag: tag });
    if (!r.objects.length) return fill('pMode', '<div class="empty">No recorded matches.</div>', srcStmt(29));
    const max = Math.max(...r.objects.map(o => o.matches_played));
    fill('pMode', `<div class="legend"><span style="--c:var(--s1)"><i></i>Wins</span><span style="--c:var(--s2)"><i></i>Losses</span><span style="--c:var(--s-other)"><i></i>Draws</span></div>
      <div class="bars">` + r.objects.map(o => `<div class="row-hit" data-tip="${esc(`${modeInfo(o.mode_name).label}\n${o.wins} wins, ${o.losses} losses, ${o.other_outcomes} draws\nWin rate ${pct(o.win_rate_percent)}`)}">
        <div class="lab">${modeTag(o.mode_name)}</div>
        <div class="track"><div class="stack" style="width:${o.matches_played / max * 100}%">
          ${o.wins ? `<span style="flex:${o.wins};background:var(--s1)"></span>` : ''}${o.losses ? `<span style="flex:${o.losses};background:var(--s2)"></span>` : ''}${o.other_outcomes ? `<span style="flex:${o.other_outcomes};background:var(--s-other)"></span>` : ''}
        </div></div><div class="val"><b>${pct(o.win_rate_percent)}</b> of ${o.matches_played}</div></div>`).join('') + `</div>`, srcStmt(29));
  });
  load('pRecent', async () => {
    const r = await S(11, { player_tag: tag, limit: 10 });
    fill('pRecent', r.objects.length ? `<div class="matches">` + r.objects.map(o => `<div class="row"><time>${when(o.battle_time)}<br>${esc(o.battle_type)}</time>
      <span>${mapLink(o.map_name)}</span><span>${brawlerLink((BRAWLER_BY_NAME.get(o.brawler_name) || {}).id, o.brawler_name, 26)}</span>
      <span class="result ${esc(o.result)}">${esc(o.result)}</span></div>`).join('') + `</div>` : '<div class="empty">No recorded matches.</div>', srcStmt(11));
  });
  load('pOwned', async () => {
    const r = await S(12, { player_tag: tag, limit: 10 });
    fill('pOwned', r.objects.length ? `<div class="owned">` + r.objects.map(o => { const id = (BRAWLER_BY_NAME.get(o.brawler_name) || {}).id;
      return `<a href="#/brawler/${id}" style="--c:${classColor(o.archetype)}">${portrait(id, 60)}<span class="name">${esc(o.brawler_name)}</span>
        <span class="stat"><span class="pl">${o.power_level}</span> · ${fmt(o.brawler_trophies)} 🏆</span>
        ${o.current_win_streak ? `<span class="stat">${o.current_win_streak} win streak</span>` : ''}</a>`; }).join('') + `</div>` : '<div class="empty">No brawler data.</div>', srcStmt(12));
  });
}

/* ===== Club page ===== */
async function pageClub(tag) {
  page(`<div class="crumbs"><a href="#/players">Clubs</a> / ${esc(tag)}</div><div id="chero"><div class="loading">Loading</div></div>
    <div class="kpis" id="ck"></div>
    <div class="grid">
      ${panel('cPerf', 'Member win rates', 'Members with recorded matches; hover for details')}
      ${panel('cPromo', 'Promotion shortlist', 'Regular members with 180,000+ trophies or 6,000+ ranked ELO')}
      ${panel('cBelow', 'Below the club average', 'Members with fewer trophies than the club average')}
      ${panel('cRoster', 'Roster', 'All recorded members by trophies')}
    </div>`);
  let club;
  try { club = (await X('club_detail', { club_tag: tag })).objects[0]; } catch (e) { return $('#chero').innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  if (!club) { $('#chero').innerHTML = `<div class="empty">No club with tag ${esc(tag)}.</div>`; $('.grid').remove(); return; }
  $('#chero').innerHTML = `<div class="hero" style="--c:var(--grape)"><div class="avatar" style="background:var(--grape);color:#fff">${esc([...cleanName(club.club_name)][0] || '?')}</div>
    <div><h2>${esc(cleanName(club.club_name))}</h2><div class="meta"><span>${esc(club.club_tag)}</span><span>· ${esc(club.club_type)}</span></div></div></div>`;
  load('ck', async () => {
    const r = await S(6, { club_tag: tag }); const o = r.objects[0];
    $('#ck').innerHTML = kpi('Recorded members', fmt(o.total_members), `<a class="src" href="#/sql/6">Statement 06</a>`) + kpi('Average trophies', fmt(o.average_trophies)) +
      kpi('Average ranked ELO', fmt(o.average_ranked_elo)) + kpi('Required trophies', fmt(club.required_trophies)) + kpi('Club total trophies', fmt(club.total_trophies));
  });
  load('cPerf', async () => {
    const r = await S(14, { club_tag: tag });
    const rows = r.objects.filter(o => o.games_played);
    fill('cPerf', hbars(rows.map(o => ({ label: playerLink(o.player_tag, o.player_name), value: o.win_rate_percent,
      valueHtml: `<b>${pct(o.win_rate_percent)}</b> · ${o.games_played} games`, tip: `${cleanName(o.player_name)}\n${o.wins} wins in ${o.games_played} games` })), { max: 100 })
      + (r.objects.length > rows.length ? `<p class="hint">${r.objects.length - rows.length} member(s) have no recorded matches.</p>` : ''), srcStmt(14));
  });
  load('cPromo', async () => { const r = await S(25, { club_tag: tag }); fill('cPromo', table(r), srcStmt(25)); });
  load('cBelow', async () => { const r = await S(15, { club_tag: tag }); fill('cBelow', table(r), srcStmt(15)); });
  load('cRoster', async () => { const r = await S(4, { club_tag: tag }); fill('cRoster', table(r), srcStmt(4)); });
}

// ------------------------------------------------------------------ Live import (official Brawl Stars API)
const importStatus = () => fetch('/api/import/status').then(r => r.json());
const runImport = (player_tag, commit) => post('/api/import', { player_tag, commit });
function invalidateCaches() { gallery.data = null; mapCache = null; }
async function reloadMeta() {
  const meta = await fetch('/api/meta').then(r => r.json());
  state.meta = meta;
  for (const [id, name, archetype] of meta.brawlers) { const b = { id, name, archetype }; BRAWLER_BY_ID.set(id, b); BRAWLER_BY_NAME.set(name, b); }
  for (const [id, name, mode] of meta.maps) { const m = { id, name, mode }; MAP_BY_ID.set(id, m); MAP_BY_NAME.set(name, m); }
}
const STAT_LABELS = [
  ['battles_in_log', 'Battles in log'], ['new_matches', 'New matches saved'], ['duplicates', 'Already in database'],
  ['skipped_not_3v3', 'Skipped (not 3v3)'], ['new_players', 'New players'], ['updated_players', 'Players updated'],
  ['new_clubs', 'New clubs'], ['new_maps', 'New maps'], ['new_brawlers', 'New brawlers'], ['api_calls', 'API calls'],
];

async function pageImport(prefill) {
  page(`<h2 class="title">Live Import</h2>
    <p class="sub">Pull a player's profile and latest battle log (about 25 battles) from the official Brawl Stars API and add any new 3v3 matches to the database.
      Showdown and Duels battles are skipped because the schema stores two teams per match.</p>
    <div class="grid">
      <section class="panel" id="keyPanel"><header><h3>API key</h3></header><div class="body"><div class="loading">Checking</div></div></section>
      <section class="panel" id="impPanel"><header><h3>Import a player</h3></header><div class="body">
        <form class="form" id="impForm">
          <div class="field"><label for="impTag">Player tag</label><input id="impTag" class="search" placeholder="#Q2JU8GRVJ" value="${esc(prefill || '')}" autocomplete="off"></div>
          <label class="hint" style="display:flex;gap:6px;align-items:center"><input type="checkbox" id="impDry" style="min-width:0"> Dry run (roll back)</label>
          <button class="run" id="impBtn" type="submit">Pull battle log</button>
        </form>
        <p class="hint">New participants' profiles and clubs are fetched too, so every match has full player rows. One import usually takes 5–20 seconds.</p>
      </div></section>
      <section class="panel span-all" id="impResult" hidden><header><h3>Result</h3><div class="srcs"></div></header><div class="body"></div></section>
    </div>`);
  renderKeyPanel();
  $('#impForm').onsubmit = async e => {
    e.preventDefault();
    const tag = $('#impTag').value.trim(), dry = $('#impDry').checked;
    if (!tag) return;
    const btn = $('#impBtn'), box = $('#impResult');
    btn.disabled = true; btn.textContent = 'Pulling…';
    box.hidden = false; box.querySelector('.body').innerHTML = '<div class="loading">Contacting the Brawl Stars API</div>';
    try {
      const r = await runImport(tag, !dry);
      const s = r.stats;
      let html = `<div class="banner ${r.committed ? 'ok' : 'warn'}">${r.committed ? 'Saved' : 'Dry run (rolled back)'}:
          <b>${s.new_matches}</b> new match${s.new_matches === 1 ? '' : 'es'} for ${playerLink(r.player_tag, r.player_name)} in ${r.seconds}s.
          ${r.committed ? `<a class="link" href="#/player/${enc(r.player_tag)}">Open profile →</a>` : ''}</div>
        <div class="kpis">${STAT_LABELS.map(([k, l]) => kpi(l, fmt(s[k]))).join('')}</div>`;
      if (r.matches) html += table(r.matches);
      else html += '<div class="empty">No new matches. Everything in the battle log is already stored, or the log had no 3v3 battles.</div>';
      box.querySelector('.body').innerHTML = html;
      if (r.committed) { invalidateCaches(); await reloadMeta(); }
    } catch (err) {
      box.querySelector('.body').innerHTML = `<div class="err">${esc(err.message)}</div>`;
    } finally { btn.disabled = false; btn.textContent = 'Pull battle log'; }
  };
}

// The key is managed only on the server (.env); the website just shows whether one is set.
async function renderKeyPanel() {
  const el = $('#keyPanel .body'); if (!el) return;
  let st;
  try { st = await importStatus(); } catch (e) { el.innerHTML = `<div class="err">${esc(e.message)}</div>`; return; }
  el.innerHTML = st.configured
    ? `<div class="banner ok">API key configured (from <code>${esc(st.source)}</code>). It stays on the server: it can't be viewed or changed from this website.</div>
       <p class="hint">To change it, edit <code>BRAWL_STARS_API_KEY</code> in <code>.env</code> next to <code>app.py</code>. The new key is used on the next import, with no restart needed.</p>`
    : `<div class="banner warn">No API key configured, so imports are disabled.</div>
       <ol class="hint" style="padding-left:18px;margin-bottom:0;line-height:1.8">
         <li>Create a key at <a class="link" href="https://developer.brawlstars.com" target="_blank" rel="noopener">developer.brawlstars.com</a>, listing the server computer's public IP address.</li>
         <li>On the server, copy <code>.env.example</code> to <code>.env</code> and set <code>BRAWL_STARS_API_KEY=</code> to your key.</li>
         <li>Reload this page.</li></ol>`;
}

// ------------------------------------------------------------------ SQL statements page
const KIND_LABEL = { read: 'query', write: 'write', ddl: 'schema' };
function pageSQL(id) {
  id = state.queries.find(x => x.id === Number(id)) ? Number(id) : 1;
  if (!$('.sqlpage')) {
    view().innerHTML = `<div class="sqlpage"><nav>
      <input id="filter" placeholder="Filter statements…" aria-label="Filter statements"><div id="navList"></div></nav>
      <div class="sqlmain" id="main"></div></div>`;
    $('#navList').addEventListener('click', e => { const a = e.target.closest('a[data-id]'); if (a) location.hash = '#/sql/' + a.dataset.id; });
    $('#filter').addEventListener('input', renderNav);
  }
  selectStatement(id);
}
function renderNav() {
  const f = ($('#filter')?.value || '').trim().toLowerCase();
  let html = '';
  for (const [sid, sname] of Object.entries(state.sections)) {
    const items = state.queries.filter(q => q.section == sid &&
      (!f || q.title.toLowerCase().includes(f) || String(q.id).padStart(2, '0').includes(f) || q.sql.toLowerCase().includes(f)));
    if (!items.length) continue;
    html += `<h3>${sname}</h3>` + items.map(q => `<a data-id="${q.id}" class="${state.current === q.id ? 'active' : ''}">
      <span class="n">${String(q.id).padStart(2, '0')}</span><span>${esc(q.title)}</span>
      ${q.kind !== 'read' ? `<span class="k">${KIND_LABEL[q.kind]}</span>` : ''}</a>`).join('');
  }
  $('#navList').innerHTML = html || '<div class="empty">No matches</div>';
}
function optionList(spec) {
  const src = typeof spec.options === 'string' ? state.meta.options[spec.options] : spec.options;
  return (src || []).map(o => typeof o === 'object' ? o : { value: o, label: o });
}
function renderField(q, spec) {
  const val = state.values[`${q.id}:${spec.name}`] ?? spec.default ?? '';
  const id = `f_${spec.name}`;
  if (spec.type === 'select') return `<div class="field"><label for="${id}">${esc(spec.label)}</label><select id="${id}" name="${spec.name}">` +
    optionList(spec).map(o => `<option value="${esc(o.value)}" ${String(o.value) === String(val) ? 'selected' : ''}>${esc(cleanName(o.label))}</option>`).join('') + '</select></div>';
  const list = spec.options ? `list="dl_${spec.name}"` : '';
  return `<div class="field"><label for="${id}">${esc(spec.label)}</label><input id="${id}" name="${spec.name}" type="${spec.type === 'number' ? 'number' : 'text'}"
    ${spec.min != null ? `min="${spec.min}"` : ''} value="${esc(val)}" ${list} autocomplete="off">` +
    (spec.options ? `<datalist id="dl_${spec.name}">` + optionList(spec).map(o => `<option value="${esc(o.value)}">${esc(cleanName(o.label))}</option>`).join('') + '</datalist>' : '') + '</div>';
}
function selectStatement(id) {
  const q = state.queries.find(x => x.id === id);
  state.current = id;
  renderNav();
  const idx = state.queries.indexOf(q), isWrite = q.kind !== 'read';
  $('#main').innerHTML = `
    <div class="crumb">Statement ${String(q.id).padStart(2, '0')} · ${state.sections[q.section]} <span class="kind ${q.kind}">${KIND_LABEL[q.kind]}</span></div>
    <h2>${esc(q.title)}</h2><p class="explain">${esc(q.explanation)}</p>
    <div class="card"><form class="form" id="form">
        ${q.params.map(s => renderField(q, s)).join('')}
        <button class="run ${isWrite ? 'commit' : ''}" id="runBtn" type="submit">${isWrite ? 'Run &amp; commit' : 'Run query'}</button>
        <span class="hint"><kbd>Ctrl</kbd>+<kbd>Enter</kbd></span>
        <div class="nav-btns">
          <a class="ghost" href="#/sql/${state.queries[Math.max(0, idx - 1)].id}">← Prev</a>
          <a class="ghost" href="#/sql/${state.queries[Math.min(state.queries.length - 1, idx + 1)].id}">Next →</a></div>
      </form><details open><summary>SQL</summary><pre class="sql" id="sql"></pre></details></div>
    <div class="card" id="result"><div class="empty">Run the statement to see results.</div></div>`;
  const form = $('#form');
  const sync = () => { for (const s of q.params) state.values[`${q.id}:${s.name}`] = form.elements[s.name].value; $('#sql').innerHTML = highlight(q.sql, q.params, currentParams(q)); };
  form.addEventListener('input', sync); form.addEventListener('change', sync);
  form.addEventListener('submit', e => { e.preventDefault(); runStatement(q); });
  $('#sql').innerHTML = highlight(q.sql, q.params, currentParams(q));
  $('.sqlmain').scrollIntoView({ block: 'start' });
  if (!isWrite) runStatement(q);
}
function currentParams(q) { const f = $('#form'), out = {}; for (const s of q.params) out[s.name] = f.elements[s.name].value; return out; }

const KW = new Set(('SELECT FROM WHERE AND OR NOT IN IS NULL AS JOIN LEFT ON GROUP BY ORDER HAVING LIMIT DESC ASC WITH UNION INTERSECT EXCEPT EXISTS ' +
  'CASE WHEN THEN ELSE END INSERT INTO VALUES UPDATE SET DELETE CREATE VIEW IF OVER PARTITION COLLATE NOCASE DISTINCT LIKE').split(' '));
const FN = new Set('COUNT AVG SUM MIN MAX ROUND NULLIF DENSE_RANK ROW_NUMBER COALESCE UPPER'.split(' '));
function highlight(sql, specs = [], params = {}) {
  const re = /('(?:[^']|'')*')|(:[a-z_]+)|(--[^\n]*)|(\b\d+(?:\.\d+)?\b)|([A-Za-z_]+)|([\s\S])/g;
  let html = '', m;
  while ((m = re.exec(sql))) {
    if (m[1]) html += `<span class="str">${esc(m[1])}</span>`;
    else if (m[2]) {
      const name = m[2].slice(1), spec = specs.find(s => s.name === name), v = params[name];
      const isNum = spec && (spec.type === 'number' || typeof spec.default === 'number');
      html += v === undefined ? `<span class="prm">${esc(m[2])}</span>` : `<span class="prm" title="${esc(m[2])}">${esc(isNum ? v : `'${v}'`)}</span>`;
    }
    else if (m[3]) html += `<span class="cmt">${esc(m[3])}</span>`;
    else if (m[4]) html += `<span class="num">${m[4]}</span>`;
    else if (m[5]) html += KW.has(m[5].toUpperCase()) ? `<span class="kw">${m[5]}</span>` : FN.has(m[5].toUpperCase()) ? `<span class="fn">${m[5]}</span>` : m[5];
    else html += esc(m[6]);
  }
  return html;
}
async function runStatement(q) {
  const btn = $('#runBtn'), box = $('#result'); btn.disabled = true;
  box.innerHTML = '<div class="loading">Running</div>';
  try {
    const res = await post('/api/run', { id: q.id, params: currentParams(q), commit: q.kind !== 'read' });
    if (state.current !== q.id) return;
    if (q.kind === 'read') {
      box.innerHTML = `<div class="result-head"><strong>${res.rows.length.toLocaleString()}${res.truncated ? '+' : ''} row${res.rows.length === 1 ? '' : 's'}</strong>
        <span class="hint">${res.ms} ms</span></div>${table(res)}`;
    } else {
      const saved = res.committed;
      let html = `<div class="banner ${saved ? 'ok' : 'warn'}"><b>${res.changes} row${res.changes === 1 ? '' : 's'} affected</b> in ${res.ms} ms ·
        ${saved ? 'Changes <b>committed</b> to the database.' : 'Preview only: the transaction was <b>rolled back</b>, so the database is unchanged.'}</div>`;
      if (res.before) html += `<div class="ba"><div><h4>Before</h4>${table(res.before)}</div><div><h4>After (changed cells highlighted)</h4>${table(res.after, res.before)}</div></div>`;
      box.innerHTML = html;
      if (saved) { invalidateCaches(); await reloadMeta(); }
    }
  } catch (e) { box.innerHTML = `<div class="err">${esc(e.message)}</div>`; }
  finally { btn.disabled = false; }
}

// ------------------------------------------------------------------ router & global events
const ROUTES = [
  [/^#?\/?$/, pageDashboard, 'dash'],
  [/^#\/brawlers$/, pageBrawlers, 'brawlers'],
  [/^#\/brawler\/(\d+)$/, pageBrawler, 'brawlers'],
  [/^#\/maps$/, pageMaps, 'maps'],
  [/^#\/map\/(\d+)$/, pageMap, 'maps'],
  [/^#\/players$/, pagePlayers, 'players'],
  [/^#\/player\/(.+)$/, t => pagePlayer(decodeURIComponent(t)), 'players'],
  [/^#\/club\/(.+)$/, t => pageClub(decodeURIComponent(t)), 'players'],
  [/^#\/import(?:\/(.+))?$/, t => pageImport(t ? decodeURIComponent(t) : ''), 'import'],
  [/^#\/sql(?:\/(\d+))?$/, id => pageSQL(id || state.current || 1), 'sql'],
  [/^#(\d+)$/, id => pageSQL(id), 'sql'],  // old links like #13
];
function route() {
  const h = location.hash || '#/';
  for (const [re, fn, tab] of ROUTES) {
    const m = h.match(re);
    if (!m) continue;
    for (const a of document.querySelectorAll('.tabs a')) a.classList.toggle('on', a.dataset.tab === tab);
    if (tab !== 'sql') sqlLog.length = 0;
    return fn(m[1]);
  }
  location.hash = '#/';
}

// tooltip
const tip = $('#tip');
document.addEventListener('mouseover', e => { const t = e.target.closest('[data-tip]'); if (t && t.dataset.tip) { tip.textContent = t.dataset.tip; tip.classList.add('on'); } else tip.classList.remove('on'); });
document.addEventListener('mousemove', e => { if (!tip.classList.contains('on')) return;
  const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8), y = Math.min(e.clientY + 14, innerHeight - tip.offsetHeight - 8);
  tip.style.left = x + 'px'; tip.style.top = y + 'px'; });
// SQL modal for supplementary queries
document.addEventListener('click', e => {
  const b = e.target.closest('[data-sql]'); if (!b) return;
  const item = sqlLog[+b.dataset.sql]; if (!item) return;
  const specs = Object.keys(item.params || {}).map(k => ({ name: k, type: typeof item.params[k] === 'number' ? 'number' : 'text' }));
  $('#sqlTitle').textContent = item.title;
  $('#sqlBody').innerHTML = highlight(item.sql, specs, item.params);
  $('#sqlModal').showModal();
});
$('#sqlClose').onclick = () => $('#sqlModal').close();
$('#sqlModal').addEventListener('click', e => { if (e.target === $('#sqlModal')) $('#sqlModal').close(); });
document.addEventListener('keydown', e => { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') $('#form')?.requestSubmit(); });
window.addEventListener('hashchange', route);

(async function init() {
  try {
    const [q, meta] = await Promise.all([fetch('/api/queries').then(r => r.json()), fetch('/api/meta').then(r => r.json())]);
    state.queries = q.queries; state.sections = q.sections; state.meta = meta;
    for (const [id, name, archetype] of meta.brawlers) { const b = { id, name, archetype }; BRAWLER_BY_ID.set(id, b); BRAWLER_BY_NAME.set(name, b); }
    for (const [id, name, mode] of meta.maps) { const m = { id, name, mode }; MAP_BY_ID.set(id, m); MAP_BY_NAME.set(name, m); }
    route();
  } catch (e) {
    view().innerHTML = `<div class="page"><div class="err">Could not reach the server: ${esc(e.message)}. Is <code>python app.py</code> running?</div></div>`;
  }
})();
