/* Client-side archive filters enhance the complete static list; no fetches. */
(() => {
  'use strict';
  const form = document.getElementById('archive-filters');
  const list = document.getElementById('archive-list');
  if (!form || !list) return;
  const query = document.getElementById('archive-query');
  const topic = document.getElementById('archive-topic');
  const year = document.getElementById('archive-year');
  const rows = [...list.querySelectorAll(':scope > li')];
  const count = document.getElementById('archive-count');
  const empty = document.getElementById('archive-empty');
  const update = () => {
    const q = (query.value || '').trim().toLocaleLowerCase();
    const t = (topic.value || '').toLocaleLowerCase();
    const y = year.value || '';
    let visible = 0;
    rows.forEach((row) => {
      const ok = (!q || row.textContent.toLocaleLowerCase().includes(q))
        && (!t || row.dataset.topic.includes(t))
        && (!y || row.dataset.year === y);
      row.hidden = !ok;
      if (ok) visible += 1;
    });
    count.textContent = `${visible} of ${rows.length} published investigations`;
    empty.hidden = visible !== 0;
  };
  form.addEventListener('input', update);
  form.addEventListener('change', update);
  form.addEventListener('reset', () => requestAnimationFrame(update));
  update();
})();
