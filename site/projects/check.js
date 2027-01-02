'use strict';
// File contents and names stay inside this page. Only the result is displayed.
async function checkBytes(file, expected, size, digest) {
  if (!file || !Number.isSafeInteger(size) || size < 0 || size > 1048576 ||
      !/^[0-9a-f]{64}$/.test(expected)) return 'unavailable';
  if (file.size !== size) return 'different';
  const bytes = await file.arrayBuffer();
  if (bytes.byteLength !== size) return 'unavailable';
  const result = await digest('SHA-256', bytes);
  const hex = Array.from(new Uint8Array(result), b => b.toString(16).padStart(2, '0')).join('');
  return hex === expected ? 'match' : 'different';
}
if (typeof module !== 'undefined') module.exports = { checkBytes };
if (typeof document !== 'undefined') {
  const panel = document.querySelector('#verify');
  const select = panel.querySelector('select');
  const choices = [...panel.querySelectorAll('details.practice')];
  const byKey = new Map(choices.map(row => [row.id, row]));
  function active(key, focus) {
    const row = byKey.get(key);
    if (!row) return;
    select.value = key;
    for (const other of choices) {
      other.hidden = other !== row;
      other.open = other === row;
    }
    if (focus) row.querySelector('summary').focus();
  }
  function reflect() {
    const key = location.hash.slice(1);
    if (byKey.has(key)) active(key, true);
  }
  select.addEventListener('change', () => {
    active(select.value, false);
    try { history.replaceState(null, '', '#' + select.value); } catch { /* file viewer */ }
  });
  for (const a of document.querySelectorAll('a[href^="#try-"]')) {
    a.addEventListener('click', () => active(a.hash.slice(1), true));
  }
  select.parentElement.hidden = false;
  active(select.value, false);
  reflect();
  window.addEventListener('hashchange', reflect);
  const messages = {
    match: 'Matches the recorded file. Check what the passage means in context.',
    different: 'Different bytes. Check the source revision and line endings.',
    unavailable: 'Could not verify this copy. Use the offline command instead.'
  };
  for (const row of choices) {
    const input = row.querySelector('input');
    const source = row.querySelector('select');
    const result = row.querySelector('[aria-live]');
    if (!globalThis.crypto?.subtle) continue;
    row.querySelector('.file-check').hidden = false;
    let sequence = 0;
    function clear() {
      ++sequence;
      input.value = '';
      result.textContent = '';
    }
    source.addEventListener('change', clear);
    row.addEventListener('toggle', () => { if (!row.open) clear(); });
    input.addEventListener('change', async () => {
      const own = ++sequence;
      const file = input.files[0];
      if (!file) { clear(); return; }
      const target = source.selectedOptions[0].dataset;
      result.textContent = 'Checking locally…';
      let outcome = 'unavailable';
      try {
        outcome = await checkBytes(file, target.sha, Number(target.size),
          (algorithm, bytes) => globalThis.crypto.subtle.digest(algorithm, bytes));
      } catch { /* Display an error without exposing local paths. */ }
      if (own === sequence) {
        input.value = '';
        result.textContent = messages[outcome];
      }
    });
  }
}
