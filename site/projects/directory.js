'use strict';
// Without JavaScript all original entries and the upstream section stay readable.
function matches(name, text, topic, hasPaper, query, subject, papersOnly) {
  const search = (name + ' ' + text).toLowerCase();
  return (!subject || topic === subject) && (!papersOnly || hasPaper) &&
    query.toLowerCase().trim().split(/\s+/).every(term => search.includes(term));
}
if (typeof module !== 'undefined') module.exports = {matches};
if (typeof document !== 'undefined') {
  const form = document.querySelector('form[role="search"]');
  const rows = [...document.querySelectorAll('#list article')];
  const status = document.querySelector('[role="status"]');
  const [field, select, papers] = form.elements;
  function apply() {
    let count = 0;
    for (const row of rows) {
      const paper = row.querySelector('[data-paper]');
      row.hidden = !matches(row.dataset.project, [...row.querySelectorAll('h2,p,.links a:not([href^="#try-"])')].map(el => el.textContent).join(' '), row.dataset.topic,
        !!paper, field.value, select.value, papers.checked);
      if (!row.hidden) count++;
    }
    status.textContent = count
      ? count + ' of ' + rows.length + ' projects'
      : 'No projects match. Try fewer words or clear the filters.';
  }
  form.addEventListener('input', apply);
  // The reset event precedes the browser restoring the initial control values.
  // A microtask can still see the old filters when a user clicks Reset.
  form.addEventListener('reset', () => setTimeout(apply, 0));
  form.addEventListener('submit', event => { event.preventDefault(); apply(); });
  form.hidden = false;
  apply();
}
