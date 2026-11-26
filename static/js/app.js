(function () {
  'use strict';

  /* ========================================================================
     Константы, иконки (inline SVG, stroke 1.75), утилиты
     ======================================================================== */
  var MAX_WORDS = 500, MAX_CRITERIA = 6, SHORT_WORDS = 35;
  var STORE_WORKS = 'daryn.works.v1', STORE_LLM = 'daryn.llm.v1';

  var ICONS = {
    'check': '<path d="M20 6 9 17l-5-5"/>',
    'plus': '<path d="M5 12h14"/><path d="M12 5v14"/>',
    'minus': '<path d="M5 12h14"/>',
    'x': '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    'chevron-down': '<path d="m6 9 6 6 6-6"/>',
    'upload': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
    'download': '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
    'file-text': '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M10 9H8"/><path d="M16 13H8"/><path d="M16 17H8"/>',
    'book-open': '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    'leaf': '<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z"/><path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>',
    'feather': '<path d="M20.24 12.24a6 6 0 0 0-8.49-8.49L5 10.5V19h8.5z"/><line x1="16" x2="2" y1="8" y2="22"/><line x1="17.5" x2="9" y1="15" y2="15"/>',
    'timer': '<line x1="10" x2="14" y1="2" y2="2"/><line x1="12" x2="15" y1="14" y2="11"/><circle cx="12" cy="14" r="8"/>',
    'layers': '<path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/>',
    'bar-chart': '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
    'sliders': '<line x1="4" x2="4" y1="21" y2="14"/><line x1="4" x2="4" y1="10" y2="3"/><line x1="12" x2="12" y1="21" y2="12"/><line x1="12" x2="12" y1="8" y2="3"/><line x1="20" x2="20" y1="21" y2="16"/><line x1="20" x2="20" y1="12" y2="3"/><line x1="2" x2="6" y1="14" y2="14"/><line x1="10" x2="14" y1="8" y2="8"/><line x1="18" x2="22" y1="16" y2="16"/>',
    'clipboard-check': '<rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="m9 14 2 2 4-4"/>',
    'shield-check': '<path d="M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z"/><path d="m9 12 2 2 4-4"/>',
    'alert': '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    'clock': '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    'hash': '<line x1="4" x2="20" y1="9" y2="9"/><line x1="4" x2="20" y1="15" y2="15"/><line x1="10" x2="8" y1="3" y2="21"/><line x1="16" x2="14" y1="3" y2="21"/>',
    'languages': '<path d="m5 8 6 6"/><path d="m4 14 6-6 2-3"/><path d="M2 5h12"/><path d="M7 2h1"/><path d="m22 22-5-10-5 10"/><path d="M14 18h6"/>',
    'sparkles': '<path d="m12 3 1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9z"/><path d="M19 3v4"/><path d="M21 5h-4"/><path d="M5 17v4"/><path d="M7 19H3"/>',
    'eye': '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    'eye-off': '<path d="M9.88 9.88a3 3 0 1 0 4.24 4.24"/><path d="M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68"/><path d="M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61"/><line x1="2" x2="22" y1="2" y2="22"/>',
    'rotate-ccw': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    'history': '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
    'arrow-right': '<path d="M5 12h14"/><path d="m12 5 7 7-7 7"/>',
    'info': '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    'lock': '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    'check-circle': '<circle cx="12" cy="12" r="10"/><path d="m9 12 2 2 4-4"/>',
    'loader': '<path d="M21 12a9 9 0 1 1-6.219-8.56"/>',
    'file-warn': '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/><path d="M12 12v3"/><path d="M12 18h.01"/>'
  };
  function svg(name) { return '<svg viewBox="0 0 24 24" aria-hidden="true">' + (ICONS[name] || '') + '</svg>'; }
  function ic(name) { return '<i data-i="' + name + '">' + svg(name) + '</i>'; }

  var $ = function (id) { return document.getElementById(id); };
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmt(n) { return Number(n).toLocaleString('ru-RU', { maximumFractionDigits: 2 }); }
  function plural(n, f) {
    var a = Math.abs(n) % 100, b = a % 10;
    if (a > 10 && a < 20) return f[2];
    if (b > 1 && b < 5) return f[1];
    if (b === 1) return f[0];
    return f[2];
  }
  function words(n) { return n + ' ' + plural(n, ['слово', 'слова', 'слов']); }
  function countWords(t) {
    var m = t.match(/[\p{L}\p{N}]+(?:[-’'][\p{L}\p{N}]+)*/gu);
    return m ? m.length : 0;
  }
  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }
  function colorFor(r) { return r >= 0.8 ? '#059669' : r >= 0.6 ? '#2563EB' : r >= 0.4 ? '#D97706' : '#DC2626'; }
  function time() { return new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit', second: '2-digit' }); }
  function langName(l) { return l === 'kk' ? 'Қазақша' : 'Русский'; }
  function store(key, val) { try { localStorage.setItem(key, val); } catch (e) { /* недоступно */ } }
  function load(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }
  function sstore(key, val) { try { sessionStorage.setItem(key, val); } catch (e) { /* квота/приватный режим */ } }
  function sload(key) { try { return sessionStorage.getItem(key); } catch (e) { return null; } }

  function toast(msg, kind) {
    var el = document.createElement('div');
    el.className = 'toast' + (kind ? ' is-' + kind : '');
    el.textContent = msg;
    $('toasts').appendChild(el);
    setTimeout(function () { el.style.transition = 'opacity .3s'; el.style.opacity = '0'; setTimeout(function () { el.remove(); }, 300); }, kind === 'error' ? 6000 : 3500);
  }

  function injectIcons(root) {
    (root || document).querySelectorAll('i[data-i]').forEach(function (el) {
      if (!el.firstChild) el.innerHTML = svg(el.getAttribute('data-i'));
    });
  }

  /* ========================================================================
     Состояние
     ======================================================================== */
  var S = {
    tab: 'check',
    lang: 'ru',
    rubric: [{ name: 'Грамматика', max_score: 10 }, { name: 'Аргументация', max_score: 10 }, { name: 'Стиль', max_score: 10 }],
    tpl: null,            // 'kk' | 'ru' | null (свой набор)
    templates: null,
    presets: [],
    activePreset: null,
    pendingTitle: null,
    works: [],
    current: null,
    filters: { lang: 'all', status: 'all' },
    busy: false,
    journalOpen: false,
    pinned: null,
    hover: null,
    llm: { enabled: false, provider: 'openai', base_url: '', model: '', api_key: '' },
    metrics: null,
    skipped: [],
    uid: 0,
    lastRatio: 0
  };
  var PROVIDERS = {
    openai: { base: 'https://api.openai.com/v1', model: 'gpt-4o-mini', ph: 'sk-…' },
    qwen: { base: 'https://dashscope-intl.aliyuncs.com/compatible-mode/v1', model: 'qwen-plus', ph: 'sk-…' },
    kazllm: { base: '', model: '', ph: 'Ключ KazLLM' },
    custom: { base: '', model: '', ph: 'API-ключ' }
  };

  /* ========================================================================
     API
     ======================================================================== */
  function llmHeaders() {
    var l = S.llm;
    if (!l.enabled || !l.api_key) return {};
    var h = { 'X-LLM-Key': l.api_key };
    if (l.base_url) h['X-LLM-Base-URL'] = l.base_url;
    if (l.model) h['X-LLM-Model'] = l.model;
    return h;
  }
  async function api(path, opts) {
    opts = opts || {};
    var headers = llmHeaders();
    var body = opts.body;
    if (opts.json !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.json); }
    var resp;
    try {
      resp = await fetch(path, { method: opts.method || 'GET', headers: headers, body: body });
    } catch (e) {
      throw new Error('Не удалось связаться с сервером. Проверьте подключение.');
    }
    var data = null;
    if ((resp.headers.get('content-type') || '').indexOf('json') >= 0) {
      try { data = await resp.json(); } catch (e) { /* не JSON */ }
    }
    if (!resp.ok) {
      throw new Error(data && typeof data.detail === 'string' ? data.detail : 'Ошибка сервера (' + resp.status + '). Повторите попытку.');
    }
    return data;
  }

  /* ========================================================================
     Модель данных «работа в очереди»
     ======================================================================== */
  function addWork(result, source) {
    var w = {
      uid: ++S.uid, result: result, adj: {}, confirmed: false, confirmedAt: null, source: source || 'single',
      log: [{ t: time(), msg: 'ИИ выставил оценки: <b>' + fmt(result.total_score) + ' / ' + fmt(result.max_total) + '</b>, уверенность ' + result.confidence + '%' }]
    };
    S.works.unshift(w);
    S.works = S.works.slice(0, 40);
    persistWorks();
    updateQueueCount();
    return w;
  }
  function getWork(uid) { return S.works.filter(function (w) { return w.uid === uid; })[0] || null; }
  function scoreOf(w, i) { return w.adj[i] !== undefined ? w.adj[i] : w.result.scores[i].score; }
  function totalOf(w) { return w.result.scores.reduce(function (a, s, i) { return a + scoreOf(w, i); }, 0); }
  function statusOf(w) { return w.confirmed ? 'approved' : (w.result.status === 'recommended' ? 'recommended' : 'manual'); }
  var STATUS_LABEL = { approved: 'Утверждено', recommended: 'Рекомендовано', manual: 'Ручная проверка' };

  function persistWorks() {
    var slim = S.works.slice(0, 25).map(function (w) { return { uid: w.uid, result: w.result, adj: w.adj, confirmed: w.confirmed, confirmedAt: w.confirmedAt, source: w.source, log: w.log }; });
    sstore(STORE_WORKS, JSON.stringify({ uid: S.uid, works: slim }));
  }
  function restoreWorks() {
    var raw = sload(STORE_WORKS);
    if (!raw) return;
    try {
      var d = JSON.parse(raw);
      if (d && Array.isArray(d.works)) { S.works = d.works; S.uid = d.uid || d.works.length; }
    } catch (e) { /* повреждённые данные игнорируем */ }
  }
  function updateQueueCount() {
    var el = $('queue-count');
    el.hidden = S.works.length === 0;
    el.textContent = S.works.length;
  }

  /* ========================================================================
     Вкладки
     ======================================================================== */
  function setTab(name) {
    S.tab = name;
    document.querySelectorAll('.tab').forEach(function (t) {
      var on = t.dataset.tab === name;
      t.classList.toggle('is-active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
    });
    ['check', 'queue', 'metrics'].forEach(function (v) { $('view-' + v).hidden = v !== name; });
    if (name === 'queue') renderQueue();
    if (name === 'metrics') renderMetrics();
    window.scrollTo({ top: 0 });
  }

  /* ========================================================================
     Segmented control
     ======================================================================== */
  function setSeg(el, value) {
    var btns = Array.prototype.slice.call(el.querySelectorAll('button'));
    var idx = 0;
    btns.forEach(function (b, i) {
      var on = b.dataset.value === value;
      b.setAttribute('aria-checked', on ? 'true' : 'false');
      if (on) idx = i;
    });
    el.dataset.value = value;
    var thumb = el.querySelector('.seg-thumb');
    if (thumb) thumb.style.transform = 'translateX(' + (idx * 100) + '%)';
  }
  function bindSeg(el, cb) {
    el.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-value]');
      if (!b) return;
      setSeg(el, b.dataset.value);
      cb(b.dataset.value);
    });
  }

  /* ========================================================================
     Левая колонка: текст, счётчик, рубрика, пресеты
     ======================================================================== */
  function autosize() {
    var el = $('essay');
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight + 2, 420) + 'px';
  }
  function updateCounter() {
    var n = countWords($('essay').value);
    var bar = $('wc-bar'), hint = $('wc-hint');
    $('wc-text').textContent = words(n);
    bar.style.width = Math.min(100, n / MAX_WORDS * 100) + '%';
    bar.className = n > MAX_WORDS ? 'over' : n >= MAX_WORDS * 0.9 ? 'warn' : (n > 0 && n < SHORT_WORDS) ? 'short' : '';
    $('wc-text').style.color = n > MAX_WORDS ? 'var(--red)' : '';
    if (n === 0) hint.textContent = 'лимит — ' + MAX_WORDS + ' слов';
    else if (n > MAX_WORDS) hint.textContent = 'превышение на ' + (n - MAX_WORDS) + ' ' + plural(n - MAX_WORDS, ['слово', 'слова', 'слов']);
    else if (n < SHORT_WORDS) hint.textContent = 'короткий ответ — работа будет помечена для ручной проверки';
    else hint.textContent = 'осталось ' + words(MAX_WORDS - n);
  }

  function rubricTotal() { return S.rubric.reduce(function (a, c) { return a + (Number(c.max_score) || 0); }, 0); }

  function renderTemplates() {
    var row = $('tpl-row');
    if (!S.templates) { row.innerHTML = ''; return; }
    row.innerHTML = ['kk', 'ru'].map(function (k) {
      return '<button type="button" class="tpl' + (S.tpl === k ? ' is-active' : '') + '" data-tpl="' + k + '">' + esc(S.templates[k].label) + '</button>';
    }).join('');
  }
  function renderRubric() {
    var list = $('rubric-list');
    list.innerHTML = S.rubric.map(function (c, i) {
      return '<div class="rubric-row" data-idx="' + i + '">' +
        '<input class="field r-name" maxlength="80" value="' + esc(c.name) + '" placeholder="Название критерия" aria-label="Название критерия ' + (i + 1) + '">' +
        '<div class="stepper"><button type="button" data-step="-1" aria-label="Уменьшить максимальный балл">' + ic('minus') + '</button>' +
        '<input type="number" class="r-max" min="1" max="100" step="1" value="' + esc(c.max_score) + '" aria-label="Максимальный балл"><button type="button" data-step="1" aria-label="Увеличить максимальный балл">' + ic('plus') + '</button></div>' +
        '<button type="button" class="icon-btn r-del' + (S.rubric.length <= 1 ? ' is-hidden' : '') + '" aria-label="Удалить критерий">' + ic('x') + '</button></div>';
    }).join('');
    $('add-criterion').hidden = S.rubric.length >= MAX_CRITERIA;
    updateRubricMeta();
    renderTemplates();
  }
  function updateRubricMeta() {
    $('rubric-total').textContent = 'Σ ' + fmt(rubricTotal()) + ' б.';
    var name = S.tpl && S.templates ? S.templates[S.tpl].label : 'свой набор (' + S.rubric.length + ' ' + plural(S.rubric.length, ['критерий', 'критерия', 'критериев']) + ', ' + fmt(rubricTotal()) + ' б.)';
    $('queue-rubric-name').textContent = name;
  }
  function applyTemplate(k) {
    if (!S.templates) return;
    S.tpl = k;
    S.rubric = S.templates[k].criteria.map(function (c) { return { name: c.name, max_score: c.max_score }; });
    renderRubric();
  }
  function readRubric(markErrors) {
    var ok = true;
    var rows = $('rubric-list').querySelectorAll('.rubric-row');
    var out = [];
    rows.forEach(function (r, i) {
      var nameEl = r.querySelector('.r-name'), maxEl = r.querySelector('.r-max');
      var name = nameEl.value.trim(), max = parseFloat(maxEl.value);
      var badName = !name, badMax = !(max > 0 && max <= 100);
      if (markErrors) { nameEl.classList.toggle('invalid', badName); maxEl.closest('.stepper').style.borderColor = badMax ? 'var(--red)' : ''; }
      if (badName || badMax) ok = false;
      out.push({ name: name, max_score: max });
    });
    return ok ? out : null;
  }

  function renderPresets() {
    var box = $('presets');
    if (!S.presets.length) {
      box.innerHTML = '<p class="muted small">Не удалось загрузить примеры. <button type="button" class="link-btn" id="retry-presets">Повторить</button></p>';
      return;
    }
    box.innerHTML = S.presets.map(function (p) {
      var parts = p.title.split(' · ');
      return '<button type="button" class="preset' + (S.activePreset === p.id ? ' is-active' : '') + (p.id === 'ru-short' ? ' is-warn' : '') + '" data-preset="' + p.id + '" data-lang="' + p.language + '">' +
        '<span class="p-ico">' + ic(p.icon) + '</span><span class="p-main"><span class="p-title">' + esc(parts[0]) + ' · ' + esc(parts[1] || '') + '</span>' +
        '<span class="p-meta"><span class="p-badge">' + esc(p.badge) + '</span><span class="mono">' + p.words + ' сл.</span></span></span></button>';
    }).join('');
  }
  async function loadPresets() {
    try {
      var d = await api('/api/presets');
      S.presets = d.presets;
      S.templates = d.rubric_templates;
      if (!S.tpl && !S.rubricTouched) applyTemplate(S.lang);
      renderPresets();
      renderTemplates();
      updateRubricMeta();
    } catch (e) {
      S.presets = [];
      renderPresets();
    }
  }
  function applyPreset(id) {
    var p = S.presets.filter(function (x) { return x.id === id; })[0];
    if (!p || S.busy) return;
    S.activePreset = id;
    S.pendingTitle = p.title;
    S.lang = p.language;
    setSeg($('lang-seg'), p.language);
    $('essay').value = p.text;
    $('essay').classList.remove('invalid');
    applyTemplate(p.template);
    renderPresets();
    updateCounter();
    autosize();
    showFormError('');
    evaluate();
  }
  function showFormError(msg) {
    var el = $('form-error');
    if (!msg) { el.hidden = true; el.innerHTML = ''; return; }
    el.innerHTML = ic('alert') + '<span>' + esc(msg) + '</span>';
    el.hidden = false;
  }

  /* ========================================================================
     Правая колонка: состояния
     ======================================================================== */
  function setView(v) {
    $('empty-state').hidden = v !== 'empty';
    $('loading-state').hidden = v !== 'loading';
    $('results').hidden = v !== 'results';
  }
  var stepTimers = [];
  function startSteps() {
    var items = $('load-steps').querySelectorAll('li');
    items.forEach(function (li) { li.className = ''; });
    stepTimers.forEach(clearTimeout);
    stepTimers = [];
    items.forEach(function (li, i) {
      stepTimers.push(setTimeout(function () {
        if (i > 0) items[i - 1].className = 'is-done';
        li.className = 'is-now';
      }, i * 260));
    });
  }
  function stopSteps() { stepTimers.forEach(clearTimeout); stepTimers = []; }

  /* ---------- Сводка ---------- */
  function renderSummary(w, animate) {
    var r = w.result, total = totalOf(w), ratio = r.max_total ? total / r.max_total : 0;
    var R = 56, C = 2 * Math.PI * R, color = colorFor(ratio);
    var st = statusOf(w);
    var badge = st === 'approved' ? '<span class="badge badge-blue">' + ic('shield-check') + 'Утверждено преподавателем</span>'
      : st === 'recommended' ? '<span class="badge badge-green">' + ic('check-circle') + 'Рекомендовано к утверждению</span>'
      : '<span class="badge badge-amber">' + ic('alert') + 'Требует ручной проверки</span>';
    var confColor = r.confidence >= 80 ? '#059669' : r.confidence >= 70 ? '#2563EB' : '#D97706';
    var html = '<div class="card' + (animate ? ' fade-in' : '') + '"><div class="summary">' +
      '<div class="ring"><svg viewBox="0 0 132 132"><circle class="ring-bg" cx="66" cy="66" r="' + R + '" fill="none" stroke-width="11"/>' +
      '<circle class="ring-fg" id="ring-fg" cx="66" cy="66" r="' + R + '" fill="none" stroke="' + color + '" stroke-width="11" stroke-linecap="round" stroke-dasharray="' + C.toFixed(1) + '" stroke-dashoffset="' + (C * (1 - S.lastRatio)).toFixed(1) + '"/></svg>' +
      '<div class="ring-val"><b>' + fmt(total) + '</b><span>из ' + fmt(r.max_total) + '</span></div></div>' +
      '<div><div class="sum-top"><span class="sum-title">Итог: ' + fmt(total) + ' / ' + fmt(r.max_total) + '</span>' + badge + '</div>' +
      '<div class="sum-top"><span class="badge badge-blue">' + ic('sparkles') + 'Уверенность ИИ: <span class="mono">' + r.confidence + '%</span></span>' +
      '<span class="badge badge-gray">' + ic('languages') + 'Язык: ' + langName(r.detected_language) + '</span></div>' +
      '<div class="sum-meta"><span class="pill mono">' + ic('hash') + esc(r.work_id) + '</span><span class="pill mono">' + ic('clock') + r.processing_ms + ' мс</span><span class="pill mono">' + words(r.word_count) + '</span></div>' +
      '</div></div>' +
      '<div class="conf"><div class="conf-row"><span>Уверенность системы</span><b style="color:' + confColor + '">' + r.confidence + '%</b></div><div class="meter"><i style="width:' + r.confidence + '%;background:' + confColor + '"></i></div></div>';
    var notes = [];
    if (r.review_reasons && r.review_reasons.length && st !== 'approved') notes = notes.concat(r.review_reasons);
    if (notes.length) html += '<div class="alert alert-amber review-box">' + ic('alert') + '<div><b>Причины ручной проверки</b><ul>' + notes.map(function (n) { return '<li>' + esc(n) + '</li>'; }).join('') + '</ul></div></div>';
    if (r.warnings && r.warnings.length) html += '<div class="alert alert-blue review-box">' + ic('info') + '<div>' + r.warnings.map(esc).join('<br>') + '</div></div>';
    html += '</div>';
    $('r-summary').innerHTML = html;
    var fg = $('ring-fg');
    requestAnimationFrame(function () { requestAnimationFrame(function () { if (fg) fg.setAttribute('stroke-dashoffset', (C * (1 - ratio)).toFixed(1)); }); });
    S.lastRatio = ratio;
  }

  /* ---------- Текст с подсветкой ---------- */
  function renderEssay(w) {
    var r = w.result, errs = r.errors, html = '', cursor = 0;
    errs.map(function (e, i) { return { e: e, i: i }; }).sort(function (a, b) { return a.e.start - b.e.start; }).forEach(function (o) {
      if (o.e.start < cursor) return;
      html += esc(r.text.slice(cursor, o.e.start)) + '<mark class="mk" data-err="' + o.i + '" tabindex="0" aria-label="Ошибка ' + (o.i + 1) + '">' + esc(r.text.slice(o.e.start, o.e.end)) + '<sup>' + (o.i + 1) + '</sup></mark>';
      cursor = o.e.end;
    });
    html += esc(r.text.slice(cursor));
    $('r-essay').innerHTML = '<div class="card fade-in"><div class="card-head"><h2 class="card-title">Текст работы' + (r.title ? ' · <span class="muted" style="font-weight:500">' + esc(r.title) + '</span>' : '') + '</h2></div>' +
      '<div class="essay-scroll" id="essay-scroll"><div class="essay-view">' + html + '</div></div>' +
      '<p class="legend">' + ic('info') + 'Наведите на карточку ошибки ниже или нажмите на отметку в тексте — фрагмент подсветится.</p></div>';
  }

  /* ---------- Критерии (Teacher-in-the-Loop) ---------- */
  function renderCriteria(w, animate) {
    var r = w.result, total = totalOf(w), diff = total - r.total_score, changed = Object.keys(w.adj).length > 0;
    var rows = r.scores.map(function (s, i) {
      var v = scoreOf(w, i), ch = w.adj[i] !== undefined && w.adj[i] !== s.score, ratio = s.max_score ? v / s.max_score : 0;
      return '<div class="crit-row"><div><div class="crit-name">' + esc(s.criterion) + '</div>' +
        '<div class="crit-ai">Оценка ИИ: <span class="mono">' + fmt(s.score) + ' / ' + fmt(s.max_score) + '</span></div></div>' +
        '<div class="stepper' + (ch ? ' is-changed' : '') + '"><button type="button" data-act="adj" data-crit="' + i + '" data-d="-1" aria-label="Уменьшить балл"' + (v <= 0 ? ' disabled' : '') + '>' + ic('minus') + '</button>' +
        '<span class="step-val" aria-live="polite">' + fmt(v) + '</span>' +
        '<button type="button" data-act="adj" data-crit="' + i + '" data-d="1" aria-label="Увеличить балл"' + (v >= s.max_score ? ' disabled' : '') + '>' + ic('plus') + '</button></div>' +
        '<div class="crit-bar"><i style="width:' + Math.round(ratio * 100) + '%;background:' + colorFor(ratio) + '"></i></div>' +
        (s.comment ? '<div class="crit-reason">' + esc(s.comment) + '</div>' : '') + '</div>';
    }).join('');
    var delta = Math.abs(diff) > 0.001 ? '<span class="delta ' + (diff > 0 ? 'up' : 'down') + '">' + (diff > 0 ? '+' : '−') + fmt(Math.abs(diff)) + ' к оценке ИИ</span>' : '';
    var journal = w.log.slice().reverse().map(function (l) { return '<div class="j-row"><span class="j-time">' + esc(l.t) + '</span><span>' + l.msg + '</span></div>'; }).join('');
    $('r-criteria').innerHTML = '<div class="card' + (animate ? ' fade-in' : '') + '"><div class="card-head"><h2 class="card-title">Оценка по критериям</h2><span class="pill">Teacher-in-the-loop</span></div>' +
      '<div class="crit">' + rows + '</div>' +
      '<div class="crit-total"><div><span class="muted small">Итоговый балл</span><div><span class="big">' + fmt(total) + ' / ' + fmt(r.max_total) + '</span>' + delta + '</div></div>' +
      '<span class="muted small">ИИ: <span class="mono">' + fmt(r.total_score) + '</span></span></div>' +
      (w.confirmed ? '<div class="alert alert-green confirmed-box">' + ic('shield-check') + '<div><b>Оценка подтверждена преподавателем</b><div class="small">' + esc(w.confirmedAt) + ' · итог ' + fmt(total) + ' / ' + fmt(r.max_total) + '</div></div></div>' : '') +
      '<div class="crit-actions">' +
      (w.confirmed ? '<button type="button" class="btn btn-ghost" data-act="unconfirm">' + ic('rotate-ccw') + '<span>Снять утверждение</span></button>'
        : '<button type="button" class="btn btn-green" data-act="confirm">' + ic('shield-check') + '<span>Подтвердить оценку преподавателя</span></button>') +
      (changed ? '<button type="button" class="btn btn-ghost" data-act="reset">' + ic('rotate-ccw') + '<span>Сбросить к оценке ИИ</span></button>' : '') + '</div>' +
      '<div class="journal' + (S.journalOpen ? ' is-open' : '') + '" id="journal"><button type="button" class="journal-head" data-act="journal">' + ic('history') + 'Журнал правок <span class="pill mono">' + w.log.length + '</span><span class="chev">' + ic('chevron-down') + '</span></button>' +
      '<div class="journal-body">' + journal + '</div></div></div>';
  }

  /* ---------- Обратная связь ---------- */
  function renderFeedback(w) {
    var r = w.result;
    var strengths = '<div class="card fade-in"><h2 class="fb-title green">' + ic('check-circle') + 'Сильные стороны</h2><div class="fb-grid">' +
      r.strengths.map(function (s) { return '<div class="str-card"><span class="ico">' + ic('check') + '</span><span>' + esc(s) + '</span></div>'; }).join('') + '</div></div>';
    var errors = '<div class="card fade-in"><h2 class="fb-title amber">' + ic('alert') + 'Ошибки и рекомендации</h2><div class="fb-grid">' +
      r.errors.map(function (e, i) {
        return '<div class="err-card" data-err="' + i + '" tabindex="0" role="button" aria-label="Показать ошибку ' + (i + 1) + ' в тексте">' +
          '<div class="err-head"><span class="err-num">' + (i + 1) + '</span><span class="err-cat">' + esc(e.category) + '</span>' +
          (e.verified ? '<span class="badge badge-green">' + ic('check') + 'Подтверждено в тексте</span>' : '') + '</div>' +
          '<blockquote class="quote" style="margin:0">«' + esc(e.exact_quote) + '»</blockquote>' +
          '<p class="err-line"><b>Что не так:</b> ' + esc(e.explanation) + '</p>' +
          '<p class="err-line fix"><b>Как исправить:</b> ' + esc(e.suggestion) + '</p></div>';
      }).join('') + '</div>' +
      '<p class="muted small mt8">Модель: ' + esc(r.model) + (r.quotes_corrected ? ' · цитат скорректировано: ' + r.quotes_corrected : '') + '</p></div>';
    $('r-feedback').innerHTML = strengths + errors;
  }

  function renderAll(w) {
    S.pinned = null; S.hover = null;
    renderSummary(w, true);
    renderEssay(w);
    renderCriteria(w, true);
    renderFeedback(w);
    injectIcons($('results'));
  }
  function showWork(uid) {
    var w = getWork(uid);
    if (!w) return;
    S.current = uid;
    S.lastRatio = 0;
    setView('results');
    renderAll(w);
    if (S.tab !== 'check') setTab('check');
  }
  function refreshCurrent() {
    var w = getWork(S.current);
    if (!w) return;
    renderSummary(w, false);
    renderCriteria(w, false);
    persistWorks();
    if (S.tab === 'queue') renderQueue();
  }

  /* ---------- Синхронизация ошибка ↔ текст ---------- */
  function applyActive(i) {
    document.querySelectorAll('#results [data-err]').forEach(function (el) {
      el.classList.toggle('is-active', i !== null && +el.dataset.err === i);
    });
  }
  function scrollEssay(i) {
    var box = $('essay-scroll');
    if (!box) return;
    var mk = box.querySelector('mark[data-err="' + i + '"]');
    if (!mk) return;
    box.scrollTo({ top: Math.max(0, mk.offsetTop - box.clientHeight / 2 + mk.offsetHeight / 2), behavior: 'smooth' });
  }
  function bindResults() {
    var root = $('results');
    root.addEventListener('mouseover', function (e) {
      var el = e.target.closest('[data-err]');
      if (!el) return;
      var i = +el.dataset.err;
      if (S.hover === i) return;
      S.hover = i;
      applyActive(i);
      if (el.classList.contains('err-card')) scrollEssay(i);
    });
    root.addEventListener('mouseout', function (e) {
      var el = e.target.closest('[data-err]');
      if (!el || el.contains(e.relatedTarget)) return;
      S.hover = null;
      applyActive(S.pinned);
    });
    function activate(el) {
      var i = +el.dataset.err;
      S.pinned = S.pinned === i && el.classList.contains('err-card') ? null : i;
      applyActive(S.pinned === null ? S.hover : S.pinned);
      if (el.classList.contains('err-card')) scrollEssay(i);
      else {
        var card = root.querySelector('.err-card[data-err="' + i + '"]');
        if (card) card.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    }
    root.addEventListener('click', function (e) {
      var el = e.target.closest('[data-err]');
      if (el) { activate(el); return; }
      var b = e.target.closest('[data-act]');
      if (!b || b.disabled) return;
      var w = getWork(S.current);
      if (!w) return;
      var act = b.dataset.act;
      if (act === 'adj') adjust(w, +b.dataset.crit, +b.dataset.d);
      else if (act === 'confirm') confirmWork(w, true);
      else if (act === 'unconfirm') confirmWork(w, false);
      else if (act === 'reset') resetWork(w);
      else if (act === 'journal') { S.journalOpen = !S.journalOpen; $('journal').classList.toggle('is-open', S.journalOpen); }
    });
    root.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      var el = e.target.closest('[data-err]');
      if (el) { e.preventDefault(); activate(el); }
    });
    root.addEventListener('focusin', function (e) {
      var el = e.target.closest('[data-err]');
      if (el) { S.hover = +el.dataset.err; applyActive(S.hover); }
    });
  }

  /* ---------- Правки преподавателя ---------- */
  function adjust(w, i, d) {
    var s = w.result.scores[i], cur = scoreOf(w, i);
    var next = clamp(Math.round((cur + d * 0.5) * 2) / 2, 0, s.max_score);
    if (next === cur) return;
    if (next === s.score) delete w.adj[i]; else w.adj[i] = next;
    w.log.push({ t: time(), msg: esc(s.criterion) + ': <b>' + fmt(cur) + ' → ' + fmt(next) + '</b> (' + (next > cur ? '+' : '−') + fmt(Math.abs(next - cur)) + ')' });
    if (w.confirmed) { w.confirmed = false; w.confirmedAt = null; w.log.push({ t: time(), msg: 'Утверждение снято из-за правки балла' }); }
    refreshCurrent();
  }
  function confirmWork(w, on) {
    if (on) {
      w.confirmed = true;
      w.confirmedAt = time();
      w.log.push({ t: time(), msg: 'Оценка подтверждена преподавателем: <b>' + fmt(totalOf(w)) + ' / ' + fmt(w.result.max_total) + '</b> (ИИ: ' + fmt(w.result.total_score) + ')' });
      toast('Оценка подтверждена и добавлена в ведомость', 'ok');
    } else {
      w.confirmed = false; w.confirmedAt = null;
      w.log.push({ t: time(), msg: 'Утверждение снято преподавателем' });
    }
    refreshCurrent();
  }
  function resetWork(w) {
    w.adj = {};
    w.log.push({ t: time(), msg: 'Возврат к оценке ИИ: <b>' + fmt(w.result.total_score) + ' / ' + fmt(w.result.max_total) + '</b>' });
    if (w.confirmed) { w.confirmed = false; w.confirmedAt = null; }
    refreshCurrent();
  }

  /* ========================================================================
     Проверка одной работы
     ======================================================================== */
  function setBusy(b) {
    S.busy = b;
    var btn = $('evaluate-btn');
    btn.disabled = b;
    btn.classList.toggle('is-busy', b);
    btn.querySelector('span').textContent = b ? 'Проверяем…' : 'Проверить работу';
    btn.querySelector('i').innerHTML = svg(b ? 'loader' : 'sparkles');
  }
  async function evaluate() {
    if (S.busy) return;
    showFormError('');
    var text = $('essay').value.trim();
    var n = countWords(text);
    if (!text) { $('essay').classList.add('invalid'); $('essay').focus(); return showFormError('Текст эссе пуст. Вставьте работу ученика или выберите пример.'); }
    if (n > MAX_WORDS) return showFormError('Текст слишком длинный: ' + words(n) + ' (максимум ' + MAX_WORDS + ').');
    if (n < 5) return showFormError('Текст слишком короткий: нужно минимум 5 слов (сейчас — ' + n + ').');
    var rubric = readRubric(true);
    if (!rubric) return showFormError('Проверьте критерии: нужны название и максимальный балл от 1 до 100.');

    setBusy(true);
    setView('loading');
    startSteps();
    var title = S.pendingTitle || (text.length > 60 ? text.slice(0, 60).trim() + '…' : text);
    try {
      var data = await api('/api/evaluate', { method: 'POST', json: { text: text, language: S.lang, rubric: rubric, title: title } });
      var w = addWork(data, 'single');
      showWork(w.uid);
    } catch (e) {
      setView(S.current && getWork(S.current) ? 'results' : 'empty');
      showFormError(e.message);
    } finally {
      stopSteps();
      setBusy(false);
    }
  }

  /* ========================================================================
     Очередь, пакетная загрузка, экспорт
     ======================================================================== */
  function filteredWorks() {
    return S.works.filter(function (w) {
      return (S.filters.lang === 'all' || w.result.language === S.filters.lang) &&
        (S.filters.status === 'all' || statusOf(w) === S.filters.status);
    });
  }
  function renderQueue() {
    var all = S.works;
    var cnt = function (f) { return all.filter(f).length; };
    // статистика
    var avgPct = all.length ? Math.round(all.reduce(function (a, w) { return a + totalOf(w) / (w.result.max_total || 1) * 100; }, 0) / all.length) : 0;
    $('queue-stats').innerHTML =
      stat('Работ в очереди', all.length, 'всего проверено') +
      stat('Средний результат', all.length ? avgPct + '%' : '—', 'по итоговым баллам') +
      stat('Ручная проверка', cnt(function (w) { return statusOf(w) === 'manual'; }), 'требуют внимания') +
      stat('Утверждено', cnt(function (w) { return w.confirmed; }), 'подтверждено преподавателем');
    // фильтры
    var langs = [['all', 'Все'], ['kk', 'KK'], ['ru', 'RU']];
    $('f-lang').innerHTML = langs.map(function (l) {
      var n = l[0] === 'all' ? all.length : cnt(function (w) { return w.result.language === l[0]; });
      return '<button type="button" class="fchip' + (S.filters.lang === l[0] ? ' is-active' : '') + '" data-flang="' + l[0] + '">' + l[1] + '<span class="n">' + n + '</span></button>';
    }).join('');
    var sts = [['all', 'Все'], ['recommended', 'Рекомендовано'], ['manual', 'Ручная проверка'], ['approved', 'Утверждено']];
    $('f-status').innerHTML = sts.map(function (s) {
      var n = s[0] === 'all' ? all.length : cnt(function (w) { return statusOf(w) === s[0]; });
      return '<button type="button" class="fchip' + (S.filters.status === s[0] ? ' is-active' : '') + '" data-fstatus="' + s[0] + '">' + s[1] + '<span class="n">' + n + '</span></button>';
    }).join('');
    // таблица
    var rows = filteredWorks();
    $('queue-empty').hidden = rows.length > 0;
    $('queue-empty').textContent = all.length ? 'Нет работ по выбранным фильтрам.' : 'Очередь пуста — загрузите файлы или тестовый пакет.';
    $('queue-table').hidden = rows.length === 0;
    $('queue-table').innerHTML = rows.length ? '<thead><tr><th>ID</th><th>Работа</th><th>Язык</th><th class="right">Слов</th><th class="right">Балл</th><th class="right">Уверенность</th><th>Статус</th><th></th></tr></thead><tbody>' +
      rows.map(function (w) {
        var r = w.result, st = statusOf(w), total = totalOf(w), edited = Math.abs(total - r.total_score) > 0.001;
        var badge = st === 'approved' ? '<span class="badge badge-blue">' + ic('shield-check') + 'Утверждено</span>'
          : st === 'recommended' ? '<span class="badge badge-green">' + ic('check-circle') + 'Рекомендовано</span>'
          : '<span class="badge badge-amber">' + ic('alert') + 'Ручная проверка</span>';
        return '<tr><td class="num">' + esc(r.work_id) + '</td><td class="t-title">' + esc(r.title || 'Без названия') + '</td>' +
          '<td><span class="lang-tag ' + r.language + '">' + r.language.toUpperCase() + '</span></td><td class="num right">' + r.word_count + '</td>' +
          '<td class="num right"><b>' + fmt(total) + '</b> / ' + fmt(r.max_total) + (edited ? ' <span class="edit-flag">изм.</span>' : '') + '</td>' +
          '<td class="num right">' + r.confidence + '%</td><td>' + badge + '</td>' +
          '<td class="right"><button type="button" class="btn btn-ghost" style="padding:6px 12px" data-open="' + w.uid + '"><span>Открыть</span>' + ic('arrow-right') + '</button></td></tr>';
      }).join('') + '</tbody>' : '';
  }
  function stat(label, val, sub) {
    return '<div class="stat"><div class="s-label">' + label + '</div><div class="s-val">' + val + '</div><div class="s-sub">' + sub + '</div></div>';
  }

  function setBatchStatus(html) { $('batch-status').innerHTML = html || ''; if (html) injectIcons($('batch-status')); }
  function renderSkipped() {
    var box = $('skipped-box');
    if (!S.skipped.length) { box.innerHTML = ''; return; }
    box.innerHTML = '<div class="alert alert-amber">' + ic('file-warn') + '<div><b>Не обработано: ' + S.skipped.length + '</b><ul>' +
      S.skipped.map(function (s) { return '<li><b>' + esc(s.title) + '</b> — ' + esc(s.reason) + '</li>'; }).join('') + '</ul></div>' +
      '<button type="button" class="icon-btn a-x" data-act-skipped="close" aria-label="Скрыть">' + ic('x') + '</button></div>';
  }
  function handleBatch(res) {
    var added = res.items.map(function (r) { return addWork(r, 'batch'); });
    S.skipped = res.skipped || [];
    renderSkipped();
    S.filters = { lang: 'all', status: 'all' };
    renderQueue();
    var manual = added.filter(function (w) { return statusOf(w) === 'manual'; }).length;
    if (added.length) toast('Проверено работ: ' + added.length + (manual ? ' · на ручную проверку: ' + manual : ''), 'ok');
    else toast('Ни одна работа не обработана — подробности ниже', 'error');
  }
  async function runBatch(label, requestFn) {
    if (S.busy) return;
    S.busy = true;
    $('sample-batch-btn').disabled = true;
    setBatchStatus('<div class="alert alert-blue">' + ic('loader') + '<span><b>' + esc(label) + '</b> — идёт проверка, это займёт несколько секунд…</span></div>');
    document.querySelector('#batch-status i[data-i="loader"]').style.animation = 'spin .9s linear infinite';
    try {
      handleBatch(await requestFn());
    } catch (e) {
      toast(e.message, 'error');
    } finally {
      S.busy = false;
      $('sample-batch-btn').disabled = false;
      setBatchStatus('');
    }
  }
  function uploadFiles(fileList) {
    var files = Array.prototype.slice.call(fileList || []);
    if (!files.length) return;
    var good = [], rejected = [];
    files.forEach(function (f) {
      var ext = (f.name.split('.').pop() || '').toLowerCase();
      if (['txt', 'docx', 'csv'].indexOf(ext) < 0) rejected.push({ title: f.name, reason: 'Неподдерживаемый формат (нужен .txt, .docx или .csv).' });
      else if (f.size > 2 * 1024 * 1024) rejected.push({ title: f.name, reason: 'Файл больше 2 МБ.' });
      else good.push(f);
    });
    if (good.length > 10) { rejected = rejected.concat(good.slice(10).map(function (f) { return { title: f.name, reason: 'Не более 10 файлов за раз.' }; })); good = good.slice(0, 10); }
    if (!good.length) { S.skipped = rejected; renderSkipped(); toast('Нет подходящих файлов', 'error'); return; }
    var rubric = readRubric(false);
    if (!rubric) { toast('Исправьте критерии на вкладке «Проверка работы»', 'error'); return; }
    var fd = new FormData();
    good.forEach(function (f) { fd.append('files', f, f.name); });
    fd.append('rubric', JSON.stringify(rubric));
    fd.append('language', 'auto');
    runBatch('Загрузка ' + good.length + ' ' + plural(good.length, ['файла', 'файлов', 'файлов']), function () {
      return api('/api/evaluate/batch', { method: 'POST', body: fd }).then(function (res) { res.skipped = rejected.concat(res.skipped || []); return res; });
    });
  }
  async function exportCsv() {
    var rows = filteredWorks();
    if (!rows.length) { toast('Нет работ для экспорта', 'error'); return; }
    var payload = rows.map(function (w) {
      var r = w.result;
      return {
        work_id: r.work_id, title: r.title || '', language: r.language, word_count: r.word_count,
        ai_total: r.total_score, final_total: totalOf(w), max_total: r.max_total,
        percent: Math.round(totalOf(w) / (r.max_total || 1) * 100), confidence: r.confidence,
        status: STATUS_LABEL[statusOf(w)], confirmed: w.confirmed, processing_ms: r.processing_ms, errors_count: r.errors.length,
        criteria: r.scores.map(function (s, i) { return { name: s.criterion, ai: s.score, final: scoreOf(w, i), max: s.max_score }; })
      };
    });
    var btn = $('export-btn');
    btn.disabled = true;
    try {
      var resp = await fetch('/api/export/csv', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ rows: payload }) });
      if (!resp.ok) { var d = null; try { d = await resp.json(); } catch (e) { /* ignore */ } throw new Error(d && d.detail ? d.detail : 'Не удалось сформировать файл'); }
      var blob = await resp.blob();
      var a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'daryn-vedomost-' + new Date().toISOString().slice(0, 10) + '.csv';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
      toast('Ведомость выгружена: ' + rows.length + ' ' + plural(rows.length, ['работа', 'работы', 'работ']), 'ok');
    } catch (e) {
      toast(e.message || 'Ошибка экспорта', 'error');
    } finally { btn.disabled = false; }
  }

  /* ========================================================================
     Метрики качества
     ======================================================================== */
  async function renderMetrics() {
    if (!S.metrics) {
      try { S.metrics = await api('/api/metrics'); }
      catch (e) { $('kpis').innerHTML = '<div class="alert alert-red">' + ic('alert') + '<span>' + esc(e.message) + '</span></div>'; return; }
    }
    var m = S.metrics;
    $('metrics-note').hidden = false;
    $('metrics-note').innerHTML = ic('info') + '<span>' + esc(m.note) + '</span>';
    var quotes = 0, verified = 0;
    S.works.forEach(function (w) { w.result.errors.forEach(function (e) { quotes++; if (e.verified) verified++; }); });
    $('kpis').innerHTML = m.metrics.map(function (k) {
      var value = k.value, display = k.display;
      if (k.id === 'citations' && quotes) { value = verified / quotes * 100; display = (Math.round(value * 10) / 10) + '%'; }
      display = String(display).replace(/ /g, '\u00a0');
      var ok = k.direction === 'max' ? value <= k.target : value >= k.target;
      var fill = clamp(value / k.scale_max * 100, 1, 100), mark = clamp(k.target / k.scale_max * 100, 0, 100);
      var origin = k.live ? '<span class="badge badge-blue kpi-origin">' + ic('sparkles') + 'Считается на лету</span>' : '<span class="badge badge-gray kpi-origin">Демо-значение</span>';
      var extra = k.id === 'citations' ? (quotes ? ' В сессии подтверждено ' + verified + ' из ' + quotes + '.' : ' Пока нет проверок: значение гарантируется валидатором.') : '';
      return '<div class="kpi kpi-card fade-in">' + origin +
        '<div class="kpi-title">' + esc(k.title) + '</div>' +
        '<div class="kpi-row"><div class="kpi-val">' + esc(display) + '</div>' +
        '<span class="badge kpi-status ' + (ok ? 'badge-green' : 'badge-amber') + '">' + ic(ok ? 'check-circle' : 'alert') + (ok ? 'В норме' : 'Ниже нормы') + '</span></div>' +
        '<div class="kpi-gauge"><div class="gauge"><i style="width:' + fill + '%"></i><span class="mark" style="left:calc(' + mark + '% - 1px)" data-tip="Порог приёмки" tabindex="0" aria-label="Порог приёмки"></span></div>' +
        '<div class="gauge-legend"><span>0</span><span>норма ' + esc(k.target_display) + '</span><span>' + esc(String(k.scale_max)) + '</span></div></div>' +
        '<div class="kpi-foot">' + esc(k.hint) + '.' + esc(extra) + '</div></div>';
    }).join('');

    var n = S.works.length;
    var avgMs = n ? Math.round(S.works.reduce(function (a, w) { return a + w.result.processing_ms; }, 0) / n) : 0;
    var avgConf = n ? Math.round(S.works.reduce(function (a, w) { return a + w.result.confidence; }, 0) / n) : 0;
    var manual = S.works.filter(function (w) { return w.result.status === 'manual_review'; }).length;
    var edits = S.works.reduce(function (a, w) { return a + Object.keys(w.adj).length; }, 0);
    var approved = S.works.filter(function (w) { return w.confirmed; }).length;
    $('telemetry').innerHTML =
      stat('Работ проверено', n, 'в этой сессии') +
      stat('Среднее время обработки', n ? avgMs + ' мс' : '—', 'на одну работу') +
      stat('Средняя уверенность ИИ', n ? avgConf + '%' : '—', 'по всем работам') +
      stat('Цитат подтверждено', quotes ? verified + ' / ' + quotes : '—', 'дословно найдено в тексте') +
      stat('Ручная проверка', n ? manual + ' (' + Math.round(manual / n * 100) + '%)' : '—', 'флаг «Требует ручной проверки»') +
      stat('Правок преподавателя', edits, 'изменено баллов по критериям') +
      stat('Утверждено', approved, 'оценок подтверждено');
    injectIcons($('kpis'));
  }

  /* ========================================================================
     Настройки LLM API, статус движка
     ======================================================================== */
  function loadLlm() {
    var raw = load(STORE_LLM);
    if (!raw) return;
    try { var d = JSON.parse(raw); if (d && typeof d === 'object') S.llm = Object.assign(S.llm, d); } catch (e) { /* ignore */ }
  }
  function updateEngine() {
    var l = S.llm, on = l.enabled && l.api_key;
    $('engine-dot').classList.toggle('is-llm', !!on);
    $('engine-label').textContent = on ? 'Bilingual NLP Engine (KZ/RU) + ' + (l.model || 'LLM') : 'Bilingual NLP Engine (KZ/RU)';
    var pop = $('engine-pop');
    pop.innerHTML = '<h4>Состояние движка</h4>' +
      row('Режим', on ? 'Внешняя LLM + проверка цитат' : 'Встроенный анализатор') +
      row('Модель', on ? l.model : 'Daryn Linguistic Engine 1.0') +
      row('Языки', 'Қазақша · Русский') +
      row('Проверка цитат', 'дословная, 100%') +
      row('Статус', '<span style="color:var(--green)">● готов</span>');
  }
  function row(k, v) { return '<div class="pop-row"><span>' + k + '</span><b>' + v + '</b></div>'; }

  function openModal() {
    var l = S.llm;
    $('llm-enabled').checked = !!l.enabled;
    setSeg($('llm-provider'), l.provider || 'openai');
    $('llm-base').value = l.base_url || '';
    $('llm-model').value = l.model || '';
    $('llm-key').value = l.api_key || '';
    $('llm-key').type = 'password';
    $('llm-eye').innerHTML = ic('eye');
    $('llm-fields').classList.toggle('is-off', !l.enabled);
    $('llm-base').placeholder = (PROVIDERS[l.provider || 'openai'] || PROVIDERS.custom).base || 'https://…/v1';
    $('llm-modal').hidden = false;
    document.body.classList.add('modal-open');
    setTimeout(function () { $('llm-enabled').focus(); }, 30);
  }
  function closeModal() { $('llm-modal').hidden = true; document.body.classList.remove('modal-open'); $('settings-btn').focus(); }
  function bindModal() {
    $('settings-btn').addEventListener('click', openModal);
    $('llm-modal').addEventListener('click', function (e) { if (e.target.closest('[data-close]')) closeModal(); });
    $('llm-enabled').addEventListener('change', function () { $('llm-fields').classList.toggle('is-off', !this.checked); });
    bindSeg($('llm-provider'), function (p) {
      var prev = PROVIDERS[S.llm.provider] || PROVIDERS.custom, pr = PROVIDERS[p];
      var base = $('llm-base'), model = $('llm-model');
      if (!base.value || base.value === prev.base) base.value = pr.base;
      if (!model.value || model.value === prev.model) model.value = pr.model;
      base.placeholder = pr.base || 'https://…/v1';
      $('llm-key').placeholder = pr.ph;
      S.llm.provider = p;
    });
    $('llm-eye').addEventListener('click', function () {
      var k = $('llm-key'), show = k.type === 'password';
      k.type = show ? 'text' : 'password';
      this.innerHTML = ic(show ? 'eye-off' : 'eye');
    });
    $('llm-reset').addEventListener('click', function () {
      S.llm = { enabled: false, provider: 'openai', base_url: '', model: '', api_key: '' };
      store(STORE_LLM, '');
      updateEngine();
      closeModal();
      toast('Настройки сброшены — работает встроенный анализатор');
    });
    $('llm-save').addEventListener('click', function () {
      var enabled = $('llm-enabled').checked, key = $('llm-key').value.trim(), base = $('llm-base').value.trim(), model = $('llm-model').value.trim();
      var provider = $('llm-provider').dataset.value;
      if (enabled) {
        var err = null;
        if (key.length < 8 || !/^[\x21-\x7e]+$/.test(key)) err = 'Введите API-ключ (латиница и символы ASCII, не короче 8 знаков).';
        else if (!/^https:\/\/[^\s]+$/.test(base)) err = 'Base URL должен начинаться с https://';
        else if (!/^[\w.\-:\/]{1,80}$/.test(model)) err = 'Укажите имя модели (например, gpt-4o-mini).';
        if (err) { toast(err, 'error'); return; }
      }
      S.llm = { enabled: enabled, provider: provider, base_url: base, model: model, api_key: key };
      store(STORE_LLM, JSON.stringify(S.llm));
      updateEngine();
      closeModal();
      toast(enabled ? 'Внешняя LLM подключена: ' + model : 'Работает встроенный лингвистический анализатор', 'ok');
    });
    $('engine-btn').addEventListener('click', function (e) {
      e.stopPropagation();
      var pop = $('engine-pop'), open = pop.hidden;
      pop.hidden = !open;
      this.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    document.addEventListener('click', function (e) {
      if (!e.target.closest('.popover-wrap')) { $('engine-pop').hidden = true; $('engine-btn').setAttribute('aria-expanded', 'false'); }
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { if (!$('llm-modal').hidden) closeModal(); $('engine-pop').hidden = true; }
    });
  }

  /* ========================================================================
     Привязка событий и запуск
     ======================================================================== */
  function bindEvents() {
    document.querySelector('.tabs').addEventListener('click', function (e) {
      var t = e.target.closest('.tab'); if (t) setTab(t.dataset.tab);
    });

    bindSeg($('lang-seg'), function (v) {
      S.lang = v;
      if (S.tpl && S.templates) applyTemplate(v);
    });

    var essay = $('essay');
    essay.addEventListener('input', function () {
      essay.classList.remove('invalid');
      S.pendingTitle = null; S.activePreset = null;
      updateCounter();
      autosize();
      if ($('presets').querySelector('.is-active')) renderPresets();
    });
    essay.addEventListener('keydown', function (e) { if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') { e.preventDefault(); evaluate(); } });
    $('clear-btn').addEventListener('click', function () { essay.value = ''; S.pendingTitle = null; S.activePreset = null; renderPresets(); updateCounter(); autosize(); essay.focus(); });

    $('presets').addEventListener('click', function (e) {
      if (e.target.closest('#retry-presets')) { loadPresets(); return; }
      var b = e.target.closest('[data-preset]'); if (b) applyPreset(b.dataset.preset);
    });

    $('tpl-row').addEventListener('click', function (e) {
      var b = e.target.closest('[data-tpl]'); if (b) applyTemplate(b.dataset.tpl);
    });
    var list = $('rubric-list');
    list.addEventListener('input', function (e) {
      var row = e.target.closest('.rubric-row'); if (!row) return;
      var i = +row.dataset.idx;
      if (e.target.classList.contains('r-name')) { S.rubric[i].name = e.target.value; e.target.classList.remove('invalid'); }
      else if (e.target.classList.contains('r-max')) { S.rubric[i].max_score = parseFloat(e.target.value) || 0; e.target.closest('.stepper').style.borderColor = ''; }
      S.tpl = null; S.rubricTouched = true;
      updateRubricMeta(); renderTemplates();
    });
    list.addEventListener('click', function (e) {
      var row = e.target.closest('.rubric-row'); if (!row) return;
      var i = +row.dataset.idx;
      var step = e.target.closest('[data-step]');
      if (step) {
        var inp = row.querySelector('.r-max');
        var v = clamp(Math.round((parseFloat(inp.value) || 0) + +step.dataset.step), 1, 100);
        inp.value = v; S.rubric[i].max_score = v; S.tpl = null; S.rubricTouched = true;
        inp.closest('.stepper').style.borderColor = '';
        updateRubricMeta(); renderTemplates();
        return;
      }
      if (e.target.closest('.r-del') && S.rubric.length > 1) { S.rubric.splice(i, 1); S.tpl = null; S.rubricTouched = true; renderRubric(); }
    });
    $('add-criterion').addEventListener('click', function () {
      if (S.rubric.length >= MAX_CRITERIA) return;
      S.rubric.push({ name: '', max_score: 5 }); S.tpl = null; S.rubricTouched = true;
      renderRubric();
      var rows = list.querySelectorAll('.r-name'); rows[rows.length - 1].focus();
    });
    $('evaluate-btn').addEventListener('click', evaluate);

    // очередь
    var dz = $('dropzone'), fi = $('file-input');
    dz.addEventListener('click', function () { fi.click(); });
    dz.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fi.click(); } });
    fi.addEventListener('change', function () { uploadFiles(fi.files); fi.value = ''; });
    ['dragenter', 'dragover'].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.add('is-over'); }); });
    ['dragleave', 'drop'].forEach(function (ev) { dz.addEventListener(ev, function (e) { e.preventDefault(); dz.classList.remove('is-over'); }); });
    dz.addEventListener('drop', function (e) { uploadFiles(e.dataTransfer && e.dataTransfer.files); });
    window.addEventListener('dragover', function (e) { e.preventDefault(); });
    window.addEventListener('drop', function (e) { if (!e.target.closest('#dropzone')) e.preventDefault(); });

    $('sample-batch-btn').addEventListener('click', function () {
      runBatch('Тестовый пакет (4 работы)', function () { return api('/api/evaluate/batch/sample', { method: 'POST' }); });
    });
    $('skipped-box').addEventListener('click', function (e) { if (e.target.closest('[data-act-skipped]')) { S.skipped = []; renderSkipped(); } });
    $('view-queue').addEventListener('click', function (e) {
      var f = e.target.closest('[data-flang]'); if (f) { S.filters.lang = f.dataset.flang; renderQueue(); return; }
      var s = e.target.closest('[data-fstatus]'); if (s) { S.filters.status = s.dataset.fstatus; renderQueue(); return; }
      var o = e.target.closest('[data-open]'); if (o) showWork(+o.dataset.open);
    });
    $('queue-clear').addEventListener('click', function () {
      if (!S.works.length) return;
      S.works = []; S.current = null; S.skipped = [];
      persistWorks(); updateQueueCount(); renderSkipped(); renderQueue(); setView('empty');
      toast('Очередь очищена');
    });
    $('export-btn').addEventListener('click', exportCsv);
  }

  function syncTopbar() {
    var h = document.querySelector('.topbar').offsetHeight;
    document.documentElement.style.setProperty('--topbar-h', h + 'px');
  }

  function init() {
    injectIcons();
    loadLlm();
    restoreWorks();
    setSeg($('lang-seg'), 'ru');
    renderRubric();
    updateCounter();
    autosize();
    updateEngine();
    updateQueueCount();
    bindEvents();
    bindResults();
    bindModal();
    syncTopbar();
    window.addEventListener('resize', syncTopbar);
    loadPresets();
    if (S.works.length) { S.current = S.works[0].uid; setView('results'); renderAll(S.works[0]); }
    else setView('empty');
  }
  init();
})();
