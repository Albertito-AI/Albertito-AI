import { budget, caseUrl, createCase, createRound, decide, expected, measure, nextSeed, predict, readCaseUrl } from './engine.mjs';

const get = id => document.getElementById(id);
const letter = index => index === 0 ? 'A' : 'B';
let round;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function randomWord() {
  if (globalThis.crypto?.getRandomValues) return crypto.getRandomValues(new Uint32Array(1))[0];
  return Math.floor(Math.random() * 0x100000000);
}

function announce(message) {
  get('announcer').textContent = message;
}

function figure(visual) {
  const box = element('span', undefined, 'figure ' + visual.kind);
  box.setAttribute('aria-hidden', 'true');
  if (visual.kind === 'spring') {
    for (const value of visual.values) box.append(element('i', undefined, value === Math.max(...visual.values) ? 'firm' : ''));
  } else if (visual.kind === 'tree') {
    if (visual.shared) box.classList.add('shared');
    for (let i = 0; i < 3; i++) box.append(element('i'));
  } else if (visual.kind === 'spectrum') {
    for (const value of visual.values) {
      const bar = element('i');
      bar.style.height = String(100 * value / visual.total) + '%';
      box.append(bar);
    }
  } else {
    for (let i = 0; i < 3; i++) {
      const negative = visual.flipped && i === 0;
      box.append(element('i', negative ? '−' : '+', negative ? 'negative' : ''));
    }
    box.append(element('span', '…'));
  }
  return box;
}

function buildCase() {
  const c = round.instance;
  get('family').value = c.family;
  get('seed').textContent = String(c.seed);
  get('case-title').textContent = c.subject;
  get('setting').textContent = c.setting;
  get('guide').textContent = c.guide;
  get('guide-panel').open = false;
  get('model-list').replaceChildren();
  c.models.forEach((m, i) => {
    const card = element('label', undefined, 'model-card');
    const radio = element('input');
    radio.type = 'radio';
    radio.name = 'prediction';
    radio.value = String(i);
    radio.required = true;
    const head = element('span', undefined, 'model-head');
    head.append(element('span', 'Model ' + letter(i)), radio);
    card.append(head, figure(m.visual), element('span', m.name, 'model-name'), element('span', m.detail, 'model-detail'));
    get('model-list').append(card);
  });
  get('probes').replaceChildren();
  for (const p of c.probes) {
    const button = element('button', undefined, 'probe');
    button.type = 'button';
    button.dataset.probe = p.id;
    button.append(element('strong', p.name), element('span', p.detail));
    get('probes').append(button);
  }
  get('decision').value = '';
  get('share-link').href = caseUrl(location.href, c.family, c.seed).href;
  get('copy-status').textContent = '';
}

function renderLedger() {
  const { instance, ledger, verdict } = round;
  get('empty-record').hidden = ledger.length > 0;
  get('log-table-wrap').hidden = ledger.length === 0;
  get('log-count').textContent = ledger.length + (ledger.length === 1 ? ' reading' : ' readings');
  const headings = ['Measurement', 'Observed'];
  if (verdict) headings.push('Model A', 'Model B');
  const header = element('tr');
  for (const title of headings) {
    const cell = element('th', title);
    cell.scope = 'col';
    header.append(cell);
  }
  get('table-head').replaceChildren(header);
  get('ledger').replaceChildren();
  for (const row of ledger) {
    const p = instance.probes.find(item => item.id === row.id);
    const tr = element('tr');
    const first = element('th', p.name);
    first.scope = 'row';
    tr.append(first, element('td', row.reading, 'reading'));
    if (verdict) tr.append(element('td', expected(instance, p.id, 0)), element('td', expected(instance, p.id, 1)));
    get('ledger').append(tr);
  }
}

function renderVerdict() {
  const { instance, verdict } = round;
  get('result').hidden = !verdict;
  if (!verdict) return;
  const winner = 'Model ' + letter(instance.hidden);
  const titles = { identified: 'Model identified', honest: 'Both models still fit', unsupported: 'More evidence needed', contradicted: 'The reading rules out your choice', missed: 'One model is ruled out' };
  const reasons = {
    identified: 'Your measurements distinguish the two models.',
    honest: 'Your conclusion is justified. Both candidates predict every recorded reading.',
    unsupported: 'Both candidates predict every recorded reading, so selecting one is a guess.',
    contradicted: 'At least one observed value differs from the prediction of the model you selected.',
    missed: 'At least one observed value differs between the two candidates.'
  };
  get('verdict').textContent = titles[verdict.status] + ' · ' + verdict.score + '/3 points';
  get('reason').textContent = reasons[verdict.status] + ' The hidden system was ' + winner + ' (' + instance.models[instance.hidden].name + ').';
  const p = instance.probes.find(item => item.id === instance.decisive);
  get('counterfactual').textContent = p.name + ' gives ' + expected(instance, p.id, 0) + ' for Model A and ' + expected(instance, p.id, 1) + ' for Model B.';
  get('insight').textContent = instance.explanation;
  get('math-link').textContent = instance.sourceLabel;
  get('math-link').href = instance.source;
}

function render() {
  const { prediction, ledger, verdict } = round;
  const remaining = budget - ledger.length;
  get('allowance').textContent = remaining + (remaining === 1 ? ' probe left' : ' probes left');
  document.querySelectorAll('.cells i').forEach((cell, i) => cell.classList.toggle('spent', i >= remaining));
  get('model-field').disabled = prediction !== null;
  document.querySelectorAll('.model-card').forEach(card => card.classList.toggle('view-only', prediction !== null));
  get('predict').disabled = prediction !== null || !get('predict-form').querySelector('input:checked');
  get('predict').hidden = prediction !== null;
  get('initial').textContent = prediction === null ? 'You can revise your prediction after a reading.' : 'Initial prediction recorded: Model ' + letter(prediction) + '.';
  const latest = ledger[ledger.length - 1];
  const observed = latest && round.instance.probes.find(p => p.id === latest.id);
  let help = 'Record a prediction to unlock the instruments. Each probe costs one credit.';
  if (prediction !== null) help = 'Each measurement costs one credit. You may close the case after your first reading.';
  if (latest) help = observed.name + ' read ' + latest.reading + '. ' + (remaining ? 'You may take another reading or close the case.' : 'The measurement budget is spent. Choose a conclusion.');
  if (verdict) help = 'Case closed. The evidence log now shows both models’ predictions beside the observed values.';
  get('probe-help').textContent = help;
  for (const b of get('probes').querySelectorAll('button')) {
    const used = ledger.some(row => row.id === b.dataset.probe);
    b.disabled = prediction === null || remaining === 0 || Boolean(verdict) || used;
    b.classList.toggle('used', used);
    const p = round.instance.probes.find(item => item.id === b.dataset.probe);
    b.querySelector('strong').textContent = p.name + (used ? ' · measured' : '');
  }
  get('decision-form').hidden = ledger.length === 0 || Boolean(verdict);
  renderLedger();
  renderVerdict();
}

function start(family, seed, historyAction) {
  round = createRound(createCase(family, seed));
  if (historyAction) {
    const url = caseUrl(location.href, family, seed);
    if (historyAction === 'replace') url.hash = location.hash;
    if (url.href !== location.href) window.history[historyAction + 'State'](null, '', url);
  }
  buildCase();
  render();
  announce('New case. ' + round.instance.subject + '. Choose your initial model.');
}

get('family').addEventListener('change', event => start(event.target.value, round.instance.seed, 'push'));
get('new-case').addEventListener('click', () => start(round.instance.family, nextSeed(round.instance.seed, randomWord), 'push'));
get('restart').addEventListener('click', () => {
  start(round.instance.family, round.instance.seed);
  get('model-list').querySelector('input').focus();
});
get('predict-form').addEventListener('change', render);
get('predict-form').addEventListener('submit', event => {
  event.preventDefault();
  const selected = get('predict-form').querySelector('input:checked');
  if (!selected || round.prediction !== null) return;
  round = predict(round, Number(selected.value));
  render();
  announce('Prediction recorded for Model ' + letter(round.prediction) + '. Two measurements available.');
  get('instrument-heading').focus();
});
get('probes').addEventListener('click', event => {
  const button = event.target.closest('button[data-probe]');
  if (!button || button.disabled) return;
  round = measure(round, button.dataset.probe);
  render();
  announce(get('probe-help').textContent);
  if (round.ledger.length === budget) get('decision').focus();
  else get('instrument-heading').focus();
});
get('decision-form').addEventListener('submit', event => {
  event.preventDefault();
  const choice = get('decision').value;
  if (!choice || round.verdict || !round.ledger.length) return;
  round = decide(round, choice === 'both' ? 'both' : Number(choice));
  render();
  announce('');
  get('verdict').focus();
});
get('copy').addEventListener('click', async () => {
  try {
    await navigator.clipboard.writeText(get('share-link').href);
    get('copy-status').textContent = 'Starting case link copied.';
  } catch {
    get('copy-status').textContent = 'Use the Starting case link to copy its address.';
    get('share-link').focus();
  }
});

function openClassroom() {
  if (location.hash === '#classroom') get('classroom').open = true;
}
function restore() {
  const { family, seed } = readCaseUrl(location.href, randomWord);
  if (!round || round.instance.family !== family || round.instance.seed !== seed) start(family, seed, 'replace');
  openClassroom();
}
window.addEventListener('popstate', restore);
window.addEventListener('hashchange', openClassroom);
restore();
