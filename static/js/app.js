(function () {
  'use strict';

  var MAX_WORDS = 500;
  var MAX_CRITERIA = 6;

  var SAMPLES = {
    ru: 'Современные технологии прочно вошли в нашу жизнь. я думаю, что без смартфонов сегодня невозможно представить школьника. С одной стороны, телефон помогает быстро найти нужную информацию и связаться с учителем. С другой стороны, он отвлекает от уроков, потому что уведомления приходят каждую минуту!! Многие ученики тратят на социальные сети по несколько часов в день, и это сказывается на успеваемости. Например, в моём классе несколько человек стали хуже учиться после того как завели аккаунты в новых приложениях. Школа должна научить детей пользоваться гаджетами с пользой а не во вред. Таким образом, технологии сами по себе не хороши и не плохи, всё зависит от того, как мы их используем. Поэтому важно воспитывать цифровую культуру с раннего возраста.',
    kk: 'Қазіргі заманда кітап оқу адамның өмірінде маңызды рөл атқарады. менің ойымша, кітап оқымаған адам тарихты да, мәдениетті де терең түсіне алмайды. Бір жағынан, интернеттен қажетті ақпаратты тез табуға болады. Екінші жағынан, бүгінгі оқушылар ұзақ мәтіндерді оқуға құлықсыз, бірақ олар кітаптың пайдасын жақсы біледі. Мысалы, Абайдың қара сөздерін оқыған жас адам өмірге басқаша қарай бастайды. Кітап оқу сөздік қорды байытады және ойлау қабілетін дамытады. Кітап кітап оқу әдетін мектептен бастау керек. Сондықтан ата-аналар мен мұғалімдер балаларды кітапқа жақындатуға тиіс, себебі бұл болашақ ұрпақтың білімі мен тәрбиесіне тікелей әсер етеді. Қорытындылай айтқанда, кітап — рухани байлықтың кілті.'
  };

  var DEFAULT_RUBRIC = [
    { name: 'Грамматика', max_score: 10 },
    { name: 'Аргументация', max_score: 10 },
    { name: 'Стиль', max_score: 10 }
  ];

  var $ = function (id) { return document.getElementById(id); };
  var essayEl = $('essay');
  var langEl = $('language');
  var rubricList = $('rubric-list');
  var evalBtn = $('evaluate-btn');
  var queue = []; // история проверок в рамках сессии
  var busy = false;

  // ---------- утилиты ----------
  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function countWords(t) {
    var m = t.match(/[\p{L}\p{N}]+(?:[-’'][\p{L}\p{N}]+)*/gu);
    return m ? m.length : 0;
  }
  function fmt(n) {
    return Number(n).toLocaleString('ru-RU', { maximumFractionDigits: 1 });
  }
  function colorFor(ratio) {
    return ratio >= 0.8 ? '#16a34a' : ratio >= 0.6 ? '#2563eb' : ratio >= 0.4 ? '#f59e0b' : '#ef4444';
  }
  function showError(msg) {
    var el = $('form-error');
    if (!msg) { el.classList.add('hidden'); el.textContent = ''; return; }
    el.textContent = msg;
    el.classList.remove('hidden');
  }

  // ---------- счётчик слов ----------
  function updateCounter() {
    var n = countWords(essayEl.value);
    var el = $('word-counter');
    el.textContent = n + ' / ' + MAX_WORDS + ' слов';
    var over = n > MAX_WORDS;
    el.className = over ? 'text-red-600 font-medium' : 'text-slate-500';
    essayEl.classList.toggle('invalid', over);
  }

  // ---------- рубрика ----------
  function rubricRow(item) {
    var row = document.createElement('div');
    row.className = 'flex items-center gap-2 rubric-row';
    row.innerHTML =
      '<input type="text" class="input r-name" maxlength="80" placeholder="Название критерия" value="' + esc(item.name) + '">' +
      '<input type="number" class="input r-max" style="width:5.5rem" min="1" max="100" step="0.5" value="' + esc(item.max_score) + '" title="Максимальный балл">' +
      '<button type="button" class="r-del h-10 w-10 shrink-0 rounded-lg text-slate-400 hover:text-red-600 hover:bg-red-50" title="Удалить критерий" aria-label="Удалить критерий">✕</button>';
    row.querySelector('.r-del').addEventListener('click', function () {
      if (rubricList.children.length > 1) { row.remove(); refreshRubric(); }
    });
    row.querySelector('.r-max').addEventListener('input', refreshRubric);
    return row;
  }
  function refreshRubric() {
    var rows = rubricList.querySelectorAll('.rubric-row');
    var total = 0;
    rows.forEach(function (r) { total += parseFloat(r.querySelector('.r-max').value) || 0; });
    $('rubric-total').textContent = 'Всего: ' + fmt(total) + ' б.';
    $('add-criterion').classList.toggle('hidden', rows.length >= MAX_CRITERIA);
    rows.forEach(function (r) { r.querySelector('.r-del').classList.toggle('invisible', rows.length <= 1); });
  }
  function readRubric() {
    var out = [];
    var ok = true;
    rubricList.querySelectorAll('.rubric-row').forEach(function (r) {
      var nameEl = r.querySelector('.r-name');
      var maxEl = r.querySelector('.r-max');
      var name = nameEl.value.trim();
      var max = parseFloat(maxEl.value);
      var badName = !name;
      var badMax = !(max > 0 && max <= 100);
      nameEl.classList.toggle('invalid', badName);
      maxEl.classList.toggle('invalid', badMax);
      if (badName || badMax) ok = false;
      out.push({ name: name, max_score: max });
    });
    return ok ? out : null;
  }

  // ---------- состояния правой колонки ----------
  function setView(view) {
    $('empty-state').classList.toggle('hidden', view !== 'empty');
    $('loading-state').classList.toggle('hidden', view !== 'loading');
    $('results').classList.toggle('hidden', view !== 'results');
  }

  // ---------- отрисовка результата ----------
  function highlightEssay(text, errors) {
    var sorted = errors.slice().sort(function (a, b) { return a.start - b.start; });
    var html = '';
    var cursor = 0;
    sorted.forEach(function (e) {
      if (e.start < cursor) return;
      var idx = errors.indexOf(e) + 1;
      html += esc(text.slice(cursor, e.start)) +
        '<mark class="err">' + esc(text.slice(e.start, e.end)) + '<sup>' + idx + '</sup></mark>';
      cursor = e.end;
    });
    html += esc(text.slice(cursor));
    return html;
  }

  function render(r) {
    var ratio = r.max_total ? r.total_score / r.max_total : 0;
    var color = colorFor(ratio);
    var circ = 2 * Math.PI * 42;
    var confColor = r.confidence >= 80 ? '#16a34a' : r.confidence >= 60 ? '#2563eb' : '#f59e0b';

    var html = '';

    if (r.warnings && r.warnings.length) {
      html += '<div class="rounded-lg border border-amber-200 bg-amber-50 text-amber-800 text-sm px-4 py-3 fade-in">' +
        r.warnings.map(function (w) { return '⚠ ' + esc(w); }).join('<br>') + '</div>';
    }

    // Итог + уверенность
    html += '<div class="card fade-in"><div class="flex flex-col sm:flex-row sm:items-center gap-5">' +
      '<div class="relative h-28 w-28 shrink-0 mx-auto sm:mx-0">' +
        '<svg viewBox="0 0 100 100" class="h-28 w-28 -rotate-90">' +
          '<circle cx="50" cy="50" r="42" fill="none" stroke="#e2e8f0" stroke-width="9"/>' +
          '<circle cx="50" cy="50" r="42" fill="none" stroke="' + color + '" stroke-width="9" stroke-linecap="round" ' +
            'stroke-dasharray="' + circ.toFixed(1) + '" stroke-dashoffset="' + (circ * (1 - ratio)).toFixed(1) + '"/>' +
        '</svg>' +
        '<div class="absolute inset-0 grid place-items-center text-center"><div>' +
          '<div class="text-2xl font-bold leading-none">' + fmt(r.total_score) + '</div>' +
          '<div class="text-xs text-slate-500 mt-1">из ' + fmt(r.max_total) + '</div></div></div>' +
      '</div>' +
      '<div class="flex-1">' +
        '<h2 class="font-semibold text-lg">Общая оценка: ' + r.percent + '%</h2>' +
        '<p class="text-sm text-slate-500 mb-3">Слов в работе: ' + r.word_count + '</p>' +
        '<div class="flex items-center justify-between text-sm mb-1"><span class="font-medium">Уверенность системы</span>' +
          '<span class="font-semibold" style="color:' + confColor + '">' + r.confidence + '%</span></div>' +
        '<div class="bar-track"><div class="bar-fill" style="width:' + r.confidence + '%;background:' + confColor + '"></div></div>' +
        '<p class="text-xs text-slate-400 mt-1.5">' + (r.confidence < 70
          ? 'Низкая уверенность — рекомендуем проверить работу вручную.'
          : 'Достаточная уверенность для предварительной оценки.') + '</p>' +
      '</div></div></div>';

    // Баллы по критериям
    html += '<div class="card fade-in"><h2 class="font-semibold mb-4">Оценка по критериям</h2><div class="space-y-4">' +
      r.scores.map(function (s) {
        var ratio = s.max_score ? s.score / s.max_score : 0;
        return '<div><div class="flex items-baseline justify-between gap-3 mb-1">' +
          '<span class="font-medium">' + esc(s.criterion) + '</span>' +
          '<span class="text-sm font-semibold">' + fmt(s.score) + ' / ' + fmt(s.max_score) + '</span></div>' +
          '<div class="bar-track"><div class="bar-fill" style="width:' + Math.round(ratio * 100) + '%;background:' + colorFor(ratio) + '"></div></div>' +
          (s.comment ? '<p class="text-xs text-slate-500 mt-1">' + esc(s.comment) + '</p>' : '') + '</div>';
      }).join('') + '</div></div>';

    // Сильные стороны
    html += '<div class="card fade-in border-green-200"><h2 class="font-semibold mb-3 text-green-700">Сильные стороны</h2><ul class="space-y-2">' +
      r.strengths.map(function (s) {
        return '<li class="flex gap-2 text-sm"><span class="text-green-600 font-bold">✓</span><span>' + esc(s) + '</span></li>';
      }).join('') + '</ul></div>';

    // Ошибки
    html += '<div class="card fade-in"><h2 class="font-semibold mb-4 text-amber-700">Ошибки и рекомендации</h2><div class="space-y-5">' +
      r.errors.map(function (e, i) {
        return '<div><div class="flex items-center gap-2 mb-2">' +
          '<span class="h-6 w-6 grid place-items-center rounded-full bg-amber-100 text-amber-800 text-xs font-bold">' + (i + 1) + '</span>' +
          '<span class="text-xs font-semibold uppercase tracking-wide text-slate-500">' + esc(e.category) + '</span>' +
          (e.verified ? '<span class="ml-auto text-xs text-green-600" title="Цитата найдена в тексте дословно">✓ цитата подтверждена</span>' : '') +
          '</div>' +
          '<blockquote class="quote">«' + esc(e.exact_quote) + '»</blockquote>' +
          '<p class="text-sm mt-2"><span class="font-medium">Что не так:</span> ' + esc(e.explanation) + '</p>' +
          '<p class="text-sm mt-1 text-slate-600"><span class="font-medium text-slate-700">Как исправить:</span> ' + esc(e.suggestion) + '</p></div>';
      }).join('') + '</div></div>';

    // Текст с подсветкой
    html += '<div class="card fade-in"><h2 class="font-semibold mb-3">Текст работы с отметками</h2>' +
      '<div class="essay-view text-sm text-slate-700">' + highlightEssay(r.text, r.errors) + '</div></div>';

    html += '<p class="text-xs text-slate-400 fade-in">Модель: ' + esc(r.model) + '</p>';

    $('results').innerHTML = html;
    setView('results');
  }

  // ---------- очередь ----------
  function renderQueue() {
    var card = $('queue-card');
    if (!queue.length) { card.classList.add('hidden'); return; }
    card.classList.remove('hidden');
    $('queue-list').innerHTML = queue.map(function (q, i) {
      return '<li><button type="button" class="queue-item w-full flex items-center justify-between gap-3 py-2 text-left hover:bg-slate-50 rounded" data-i="' + i + '">' +
        '<span class="truncate"><span class="text-slate-400 mr-2">' + esc(q.time) + '</span>' + esc(q.title) + '</span>' +
        '<span class="shrink-0 font-semibold" style="color:' + colorFor(q.result.max_total ? q.result.total_score / q.result.max_total : 0) + '">' +
          fmt(q.result.total_score) + '/' + fmt(q.result.max_total) + '</span></button></li>';
    }).join('');
    $('queue-list').querySelectorAll('.queue-item').forEach(function (b) {
      b.addEventListener('click', function () { render(queue[+b.dataset.i].result); });
    });
  }
  function pushQueue(result) {
    var now = new Date();
    var title = result.text.length > 38 ? result.text.slice(0, 38).trim() + '…' : result.text;
    queue.unshift({
      time: now.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }),
      title: title,
      result: result
    });
    queue = queue.slice(0, 8);
    renderQueue();
  }

  // ---------- запрос ----------
  async function evaluate() {
    if (busy) return;
    showError('');
    var text = essayEl.value.trim();
    var words = countWords(text);

    if (!text) { showError('Текст эссе пуст. Вставьте работу ученика.'); essayEl.classList.add('invalid'); essayEl.focus(); return; }
    if (words > MAX_WORDS) { showError('Текст слишком длинный: ' + words + ' слов (максимум ' + MAX_WORDS + ').'); return; }
    if (words < 5) { showError('Текст слишком короткий: минимум 5 слов.'); return; }
    var rubric = readRubric();
    if (!rubric) { showError('Проверьте критерии: нужны название и максимальный балл (от 1 до 100).'); return; }

    busy = true;
    evalBtn.disabled = true;
    evalBtn.textContent = 'Проверяем…';
    setView('loading');
    $('loading-text').textContent = 'Анализируем работу…';
    var t = setTimeout(function () { $('loading-text').textContent = 'Подбираем цитаты и рекомендации…'; }, 700);

    try {
      var resp = await fetch('/api/evaluate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: text, language: langEl.value, rubric: rubric })
      });
      var data = null;
      try { data = await resp.json(); } catch (e) { /* не JSON */ }
      if (!resp.ok) {
        throw new Error((data && data.detail && typeof data.detail === 'string') ? data.detail : 'Ошибка сервера (' + resp.status + '). Повторите попытку.');
      }
      render(data);
      pushQueue(data);
    } catch (err) {
      setView(queue.length ? 'results' : 'empty');
      showError(err.message && err.message !== 'Failed to fetch' ? err.message : 'Не удалось связаться с сервером. Проверьте подключение.');
    } finally {
      clearTimeout(t);
      busy = false;
      evalBtn.disabled = false;
      evalBtn.textContent = 'Проверить работу';
    }
  }

  // ---------- инициализация ----------
  DEFAULT_RUBRIC.forEach(function (c) { rubricList.appendChild(rubricRow(c)); });
  refreshRubric();
  updateCounter();

  essayEl.addEventListener('input', function () { essayEl.classList.remove('invalid'); updateCounter(); });
  $('clear-btn').addEventListener('click', function () { essayEl.value = ''; updateCounter(); essayEl.focus(); });
  $('sample-btn').addEventListener('click', function () { essayEl.value = SAMPLES[langEl.value]; updateCounter(); showError(''); });
  $('add-criterion').addEventListener('click', function () {
    if (rubricList.children.length >= MAX_CRITERIA) return;
    var row = rubricRow({ name: '', max_score: 10 });
    rubricList.appendChild(row);
    refreshRubric();
    row.querySelector('.r-name').focus();
  });
  rubricList.addEventListener('input', function (e) { e.target.classList.remove('invalid'); });
  evalBtn.addEventListener('click', evaluate);
})();
