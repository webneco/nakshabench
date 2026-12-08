// NakshaBench demo site: overview, try-a-task, task explorer. All data comes from the benchmark's frozen release.
'use strict';

const VIDEO_URL = ''; // set to the YouTube demo link to show the video buttons

const FAM = {
  label_symbol: 'Symbol lookup', adjacency_count: 'Adjacency count', area_compare: 'Area comparison',
  road_access: 'Road access', scale_length: 'Scale length', direction: 'Compass direction', block_count: 'Block count',
};
const MODELS = [['opus', 'Claude Opus 5.5'], ['sonnet', 'Claude Sonnet 5.5'], ['haiku', 'Claude Haiku 5.5'], ['blind', 'Blind guess (no image)']];
const TIER = { easy: 'Easy (8 to 15 plots)', medium: 'Medium (20 to 40 plots)', hard: 'Hard (50 to 80 plots)' };
const DEV = '०१२३४५६७८९';

let DATA = null;
const $ = (s, r = document) => r.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const mapUrl = (m) => 'maps/' + m + '.webp';

function norm(v) {
  if (v === null || v === undefined) return '';
  let s = String(v).trim().toLowerCase().replace(/[०-९]/g, (d) => String(DEV.indexOf(d)));
  s = s.replace(/^answer:\s*/, '').replace(/[.)\s]+$/, '').replace(/^\(/, '');
  return s;
}
function same(a, b) { return norm(a) !== '' && norm(a) === norm(b); }
function fmtAns(t, v) {
  if (v === null || v === undefined || v === '') return 'no answer';
  if (t.type === 'choice' && t.choices && t.choices[String(v).toUpperCase()] !== undefined) return String(v).toUpperCase() + ' (' + t.choices[String(v).toUpperCase()] + ' m)';
  if (t.type === 'yes_no') return String(v).charAt(0).toUpperCase() + String(v).slice(1);
  return String(v);
}

function modelTable(t) {
  const rows = MODELS.map(([k, name]) => {
    const r = t.r[k];
    if (!r) return '';
    const trap = !r.c && t.naive !== null && t.naive !== undefined && same(r.a, t.naive) ? ' (page-up trap)' : '';
    return '<tr><td>' + name + '</td><td>' + esc(fmtAns(t, r.a)) + trap + '</td><td class="' + (r.c ? 'ok-t">Correct' : 'no-t">Wrong') + '</td></tr>';
  }).join('');
  const ht = t.human && !t.human.c && t.naive !== null && t.naive !== undefined && same(t.human.a, t.naive) ? ' (page-up trap)' : '';
  const h = t.human ? '<tr><td>Human audit (by eye)</td><td>' + esc(fmtAns(t, t.human.a)) + ht + '</td><td class="' + (t.human.c ? 'ok-t">Correct' : 'no-t">Wrong') + '</td></tr>' : '';
  return '<table class="mtab"><thead><tr><th>Answered by</th><th>Answer</th><th>Result</th></tr></thead><tbody>' + rows + h + '</tbody></table>';
}

function mapCaption(t) {
  const m = DATA.maps[t.map];
  const k = t.knobs;
  return esc(m.name) + ' · ' + m.plots + ' plots · ' + (k.script === 'devanagari' ? 'Devanagari numerals' : 'Latin numerals') + ' · ' + (k.rotation === 'rotated' ? 'rotated north arrow' : 'north up') + ' · scan noise level ' + k.degradation;
}

/* ---------- routing ---------- */
function route() {
  const [name, query] = (location.hash.slice(1) || 'overview').split('?');
  const view = ['overview', 'try', 'explore', 'run'].includes(name) ? name : 'overview';
  document.querySelectorAll('.view').forEach((v) => { v.hidden = v.id !== view; });
  document.querySelectorAll('nav a[data-nav]').forEach((a) => a.classList.toggle('on', a.dataset.nav === view));
  if (view === 'explore') {
    const p = new URLSearchParams(query || '');
    $('#fFam').value = p.get('fam') || '';
    $('#fScript').value = p.get('script') || '';
    $('#fRot').value = p.get('rot') || '';
    $('#fTier').value = p.get('tier') || '';
    $('#fOut').value = p.get('out') || '';
    renderGrid();
  }
  if (view === 'try' && !current) nextTask();
  window.scrollTo(0, 0);
}

/* ---------- try ---------- */
let current = null, deck = [], score = [0, 0];
function shuffle(a) { for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
function nextTask() {
  const fam = $('#tryFam').value;
  if (!deck.length || deck.fam !== fam) {
    deck = shuffle(DATA.tasks.filter((t) => !fam || t.fam === fam).slice());
    deck.fam = fam;
  }
  current = deck.pop();
  showTask(current);
}
function showTask(t) {
  $('#tryImg').src = mapUrl(t.map);
  $('#tryImg').alt = 'Generated land map ' + DATA.maps[t.map].name;
  $('#tryFull').href = mapUrl(t.map);
  $('#tryMeta').innerHTML = ' · ' + mapCaption(t);
  $('#tryFamLabel').textContent = FAM[t.fam];
  $('#tryQ').textContent = t.q;
  $('#tryResult').innerHTML = '';
  const f = $('#tryForm');
  let html = '<div class="answers">';
  if (t.type === 'choice') {
    html += Object.entries(t.choices).map(([k, v]) => '<button type="button" data-v="' + k + '">' + k + ') ' + v + ' m</button>').join('');
  } else if (t.type === 'yes_no') {
    html += '<button type="button" data-v="yes">Yes</button><button type="button" data-v="no">No</button>';
  } else if (t.fam === 'area_compare') {
    const ids = (t.q.match(/plot (\d+)/g) || []).map((s) => s.replace('plot ', ''));
    html += ids.map((id) => '<button type="button" data-v="' + id + '">Plot ' + id + '</button>').join('');
  } else {
    html += '<input type="text" inputmode="numeric" id="tryIn" aria-label="Your answer" placeholder="' + (t.type === 'integer' ? 'A whole number' : 'Plot number') + '"><button type="submit">Check</button>';
  }
  html += '</div>';
  if (t.knobs.script === 'devanagari' && t.type === 'plot_id') html += '<p class="hint">Plot numbers on this map are printed in Devanagari numerals. Type the number in either script.</p>';
  if (t.fam === 'direction') html += '<p class="hint">Use the north arrow on the map, which is not always pointing up.</p>';
  f.innerHTML = html;
  f.querySelectorAll('button[data-v]').forEach((b) => b.addEventListener('click', () => answer(b.dataset.v)));
  const inp = $('#tryIn');
  if (inp) inp.focus({ preventScroll: true });
}
function answer(v) {
  const t = current;
  if (!t || $('#tryResult').innerHTML) return;
  if (norm(v) === '') return;
  const ok = same(v, t.ans);
  score[1]++; if (ok) score[0]++;
  $('#score').textContent = score[0] + ' / ' + score[1];
  let html = '<div class="verdict ' + (ok ? 'ok' : 'no') + '"><h3>' + (ok ? 'Correct' : 'Not quite') + '</h3>';
  html += '<p>Your answer: <b>' + esc(fmtAns(t, v)) + '</b> · Verified answer: <b>' + esc(fmtAns(t, t.ans)) + '</b></p>';
  if (t.naive !== null && t.naive !== undefined && !same(t.naive, t.ans)) {
    html += '<p>Trap: treating the top of the page as north gives <b>' + esc(t.naive) + '</b>.' + (same(v, t.naive) ? ' That is the answer you gave.' : '') + '</p>';
  }
  html += '<p class="hint">The key was computed from the map geometry and confirmed by an independent verifier that shares no code with the generator.</p>';
  html += modelTable(t) + '<p><button class="btn primary" type="button" id="again">Next task</button></p></div>';
  $('#tryResult').innerHTML = html;
  $('#tryForm').querySelectorAll('button, input').forEach((e) => { e.disabled = true; });
  $('#again').addEventListener('click', nextTask);
}

/* ---------- explore ---------- */
function filtered() {
  const fam = $('#fFam').value, sc = $('#fScript').value, rot = $('#fRot').value, tier = $('#fTier').value, out = $('#fOut').value;
  return DATA.tasks.filter((t) => {
    if (fam && t.fam !== fam) return false;
    if (sc && t.knobs.script !== sc) return false;
    if (rot && t.knobs.rotation !== rot) return false;
    if (tier && t.knobs.plot_count_tier !== tier) return false;
    const w = (k) => t.r[k] && !t.r[k].c;
    if (out === 'anywrong' && !(w('opus') || w('sonnet') || w('haiku'))) return false;
    if (['opus', 'sonnet', 'haiku'].includes(out) && !w(out)) return false;
    if (out === 'allright' && (w('opus') || w('sonnet') || w('haiku'))) return false;
    if (out === 'human' && !t.human) return false;
    return true;
  });
}
function renderGrid() {
  const list = filtered();
  $('#fCount').textContent = list.length + ' of ' + DATA.tasks.length + ' tasks';
  $('#grid').innerHTML = list.map((t) => {
    const pills = [['opus', 'Opus'], ['sonnet', 'Sonnet'], ['haiku', 'Haiku']].map(([k, n]) => {
      const r = t.r[k]; if (!r) return '';
      return '<span class="pill ' + (r.c ? 'ok">' + n + ' right' : 'no">' + n + ' wrong') + '</span>';
    }).join('');
    return '<button class="tcard" type="button" data-id="' + esc(t.id) + '"><img loading="lazy" src="thumbs/' + t.map + '.webp" alt="" width="360" height="360"><div class="tc"><span class="tag">' + FAM[t.fam] + '</span><div class="tq">' + esc(t.q) + '</div><div class="pills">' + pills + '</div></div></button>';
  }).join('') || '<p class="muted">No tasks match these filters.</p>';
  $('#grid').querySelectorAll('.tcard').forEach((b) => b.addEventListener('click', () => openDetail(b.dataset.id)));
}
function syncHash() {
  const p = new URLSearchParams();
  [['fam', '#fFam'], ['script', '#fScript'], ['rot', '#fRot'], ['tier', '#fTier'], ['out', '#fOut']].forEach(([k, s]) => { if ($(s).value) p.set(k, $(s).value); });
  const q = p.toString();
  history.replaceState(null, '', '#explore' + (q ? '?' + q : ''));
  renderGrid();
}
function openDetail(id) {
  const t = DATA.tasks.find((x) => x.id === id);
  if (!t) return;
  const k = t.knobs, m = DATA.maps[t.map];
  $('#dImg').src = mapUrl(t.map);
  $('#dImg').alt = 'Generated land map ' + m.name;
  $('#dFull').href = mapUrl(t.map);
  $('#dMapCap').textContent = 'Click the map to open it full size.';
  $('#dFam').textContent = FAM[t.fam];
  $('#dTitle').textContent = t.q;
  const checks = Object.entries(t.checks).filter(([, v]) => v).map(([c]) => c.replace(/_/g, ' ')).join(', ');
  let kv = '<dl class="kv">';
  kv += '<dt>Verified answer</dt><dd><b>' + esc(fmtAns(t, t.ans)) + '</b></dd>';
  if (t.type === 'choice') kv += '<dt>Options</dt><dd>' + Object.entries(t.choices).map(([a, v]) => a + ') ' + v + ' m').join(' · ') + '</dd>';
  if (t.naive !== null && t.naive !== undefined) kv += '<dt>Page-up trap answer</dt><dd>' + esc(t.naive) + '</dd>';
  kv += '<dt>Map</dt><dd>' + esc(m.name) + ', ' + m.plots + ' plots (' + t.map + ')</dd>';
  kv += '<dt>Numerals</dt><dd>' + (k.script === 'devanagari' ? 'Devanagari' : 'Latin') + '</dd>';
  kv += '<dt>North arrow</dt><dd>' + (k.rotation === 'rotated' ? 'Rotated' : 'Pointing up') + '</dd>';
  kv += '<dt>Plot count</dt><dd>' + (TIER[k.plot_count_tier] || k.plot_count_tier) + '</dd>';
  kv += '<dt>Label size</dt><dd>' + k.label_px_tier + '</dd>';
  kv += '<dt>Scan noise</dt><dd>level ' + k.degradation + ' of 3</dd>';
  kv += '<dt>Checks passed</dt><dd>' + esc(checks) + '</dd>';
  kv += '<dt>Task id</dt><dd><code>' + esc(t.id) + '</code></dd></dl>';
  $('#dBody').innerHTML = kv + '<h3>Model answers</h3>' + modelTable(t) + '<h3 style="margin-top:16px">Exact prompt sent to the models</h3><div class="prompt">' + esc(t.prompt) + '</div>';
  $('#detail').showModal();
}

/* ---------- boot ---------- */
async function boot() {
  DATA = await (await fetch('data.json')).json();
  const famOpts = '<option value="">All types</option>' + Object.entries(FAM).map(([k, v]) => '<option value="' + k + '">' + v + '</option>').join('');
  $('#tryFam').innerHTML = famOpts;
  $('#fFam').innerHTML = famOpts;
  ['#fFam', '#fScript', '#fRot', '#fTier', '#fOut'].forEach((s) => $(s).addEventListener('change', syncHash));
  $('#tryFam').addEventListener('change', () => { deck = []; nextTask(); });
  $('#nextTask').addEventListener('click', nextTask);
  $('#tryForm').addEventListener('submit', (e) => { e.preventDefault(); const i = $('#tryIn'); if (i) answer(i.value); });
  $('#detail .close').addEventListener('click', () => $('#detail').close());
  $('#detail').addEventListener('click', (e) => { if (e.target.id === 'detail') $('#detail').close(); });
  document.querySelectorAll('.copy').forEach((b) => b.addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(b.previousElementSibling.innerText); b.textContent = 'Copied'; setTimeout(() => { b.textContent = 'Copy'; }, 1400); } catch (e) { b.textContent = 'Select and copy'; }
  }));
  if (VIDEO_URL) {
    $('#videoBtn').href = VIDEO_URL; $('#videoBtn').hidden = false;
    $('#videoLink').href = VIDEO_URL; $('#videoLi').hidden = false;
  }
  window.addEventListener('hashchange', route);
  route();
}
boot().catch((e) => { document.querySelector('main').insertAdjacentHTML('afterbegin', '<p class="muted">Could not load the benchmark data: ' + esc(e.message) + '</p>'); });
