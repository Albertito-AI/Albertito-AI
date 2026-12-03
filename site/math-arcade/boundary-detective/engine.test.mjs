import assert from 'node:assert/strict';
import test from 'node:test';
import { budget, caseUrl, compatible, createCase, createRound, decide, expected, families, measure, nextSeed, predict, readCaseUrl } from './engine.mjs';

const familyIds = Object.keys(families);
const blind = { springs: 'bare', erasures: 'one', spectra: 'purity', circuits: 'basis' };

function referenceFraction(numerator, denominator = 1n) {
  let a = BigInt(numerator);
  let b = BigInt(denominator);
  let n = a;
  let d = b;
  while (b) [a, b] = [b, a % b];
  n /= a;
  d /= a;
  return d === 1n ? String(n) : String(n) + '/' + String(d);
}

function fresh(family, seed = 7) {
  return createRound(createCase(family, seed));
}

function signature(c) {
  return [c.family, c.seed, c.hidden, c.setting, c.models.map(m => m.data), c.probes.map(p => [expected(c, p.id, 0), expected(c, p.id, 1)])];
}

test('Each seed fixes the hidden model, public parameters and both counterfactual readings', () => {
  for (const family of familyIds) {
    const bySlot = new Set();
    const byPosition = new Set();
    const configurations = new Set();
    for (let seed = 0; seed < 128; seed++) {
      const c = createCase(family, seed);
      assert.deepEqual(signature(createCase(family, seed)), signature(c));
      bySlot.add(c.hidden);
      byPosition.add(c.models[0].name);
      configurations.add(c.setting + JSON.stringify(c.models.map(m => m.data).sort()));
      assert.notEqual(c.models[0].name, c.models[1].name);
      assert.equal(expected(c, blind[family], 0), expected(c, blind[family], 1));
      assert.notEqual(expected(c, c.decisive, 0), expected(c, c.decisive, 1));
    }
    assert.equal(bySlot.size, 2);
    assert.ok(byPosition.size >= 2);
    assert.ok(configurations.size >= 3);
  }
});

test('All instruments return the hidden model reading, and compatibility follows both candidates', () => {
  for (const family of familyIds) {
    for (let seed = 0; seed < 32; seed++) {
      const start = fresh(family, seed);
      const c = start.instance;
      const ready = predict(start, 1 - c.hidden);
      for (const p of c.probes) {
        const record = measure(ready, p.id);
        const reading = expected(c, p.id, c.hidden);
        assert.deepEqual(record.ledger, [{ id: p.id, reading }]);
        const same = expected(c, p.id, 0) === expected(c, p.id, 1);
        assert.deepEqual(compatible(record), same ? [0, 1] : [c.hidden]);
        const verdict = decide(record, same ? 'both' : c.hidden).verdict;
        assert.equal(verdict.status, same ? 'honest' : 'identified');
        assert.equal(verdict.score, same ? 1 : 3);
      }
      assert.deepEqual(start.ledger, []);
      assert.deepEqual(ready.ledger, []);
      assert.equal(start.prediction, null);
    }
  }
});

test('A revised wrong opening prediction can earn full points, and alternative final verdicts are explicit', () => {
  for (const family of familyIds) {
    const played = fresh(family);
    const c = played.instance;
    const wrong = 1 - c.hidden;
    const ready = predict(played, wrong);
    const clean = measure(ready, c.decisive);
    assert.deepEqual(decide(clean, c.hidden).verdict, { choice: c.hidden, status: 'identified', score: 3 });
    assert.deepEqual(decide(clean, wrong).verdict, { choice: wrong, status: 'contradicted', score: 0 });
    assert.deepEqual(decide(clean, 'both').verdict, { choice: 'both', status: 'missed', score: 0 });
    const tied = measure(ready, blind[family]);
    assert.deepEqual(decide(tied, 'both').verdict, { choice: 'both', status: 'honest', score: 1 });
    for (const choice of [c.hidden, wrong]) {
      assert.deepEqual(decide(tied, choice).verdict, { choice, status: 'unsupported', score: 0 });
    }
    const second = measure(tied, c.decisive);
    assert.equal(decide(second, c.hidden).verdict.score, 2);
    assert.equal(ready.prediction, wrong);
    assert.equal(tied.ledger.length, 1);
    assert.equal(second.ledger.length, 2);
  }
});

test('Prediction, budget, duplicate probes, case closure and a full same-seed restart are enforced', () => {
  const start = fresh('springs', 0);
  const ready = predict(start, 0);
  const one = measure(ready, 'bare');
  const two = measure(one, 'bare-double');
  assert.equal(budget, 2);
  assert.throws(() => measure(start, 'bare'));
  assert.throws(() => decide(start, 0));
  assert.throws(() => decide(ready, 'both'));
  assert.throws(() => predict(ready, 1));
  assert.throws(() => predict(start, 2));
  assert.throws(() => measure(one, 'bare'));
  assert.throws(() => measure(ready, 'unknown'));
  assert.throws(() => measure(two, 'braced'));
  assert.throws(() => decide(one, '0'));
  const done = decide(one, 'both');
  assert.throws(() => measure(done, 'braced'));
  assert.throws(() => decide(done, 'both'));
  assert.throws(() => createCase('unknown', 0));
  for (const seed of [-1, 1.5, 4294967296]) assert.throws(() => createCase('springs', seed));
  const restarted = fresh(start.instance.family, start.instance.seed);
  assert.deepEqual(signature(restarted.instance), signature(start.instance));
  assert.equal(restarted.prediction, null);
  assert.equal(restarted.verdict, null);
  assert.deepEqual(restarted.ledger, []);
  assert.deepEqual(compatible(restarted), [0, 1]);
});

test('Share links round-trip at both deployment prefixes, preserve unrelated arguments, and omit the answer', () => {
  for (const prefix of ['', '/Albertito-AI']) {
    for (const family of familyIds) {
      for (const seed of [0, 7, 4294967295]) {
        const link = caseUrl('https://example.org' + prefix + '/math-arcade/boundary-detective/?language=en#classroom', family, seed);
        assert.equal(link.pathname, prefix + '/math-arcade/boundary-detective/');
        assert.equal(link.searchParams.get('language'), 'en');
        assert.deepEqual([...link.searchParams.keys()].sort(), ['case', 'language', 'seed']);
        assert.equal(link.hash, '');
        assert.deepEqual(readCaseUrl(link.href, () => 11), { family, seed });
      }
    }
  }
  const base = 'https://example.org/play/';
  assert.deepEqual(readCaseUrl(base + '?case=constructor&seed=17', () => 99), { family: 'springs', seed: 17 });
  for (const value of ['', '-1', '1.5', '4294967296', 'words']) {
    assert.equal(readCaseUrl(base + '?case=spectra&seed=' + value, () => 99).seed, 99);
  }
  assert.equal(readCaseUrl(base, () => 99).seed, 99);
  assert.equal(nextSeed(7, () => 7), 8);
  assert.equal(nextSeed(0xffffffff, () => 0xffffffff), 0);
  assert.equal(nextSeed(7, () => 14), 14);
});

test('Every spring reading solves the internal force-balance equation', () => {
  for (let seed = 0; seed < 40; seed++) {
    const c = createCase('springs', seed);
    const brace = Number(c.setting.match(/brace of stiffness (\d+)/)[1]);
    for (const [i, m] of c.models.entries()) {
      const [nearest, farthest] = m.data;
      for (const [id, s, x] of [['bare', 0, 1], ['braced', brace, 1], ['bare-double', 0, 2], ['braced-double', brace, 2]]) {
        // Equilibrium is nearest * (x-y) = (farthest+s) * y.
        const displacementNumerator = nearest * x;
        const displacementDenominator = nearest + farthest + s;
        const forceNumerator = nearest * (x * displacementDenominator - displacementNumerator);
        assert.equal(expected(c, id, i), referenceFraction(forceNumerator, displacementDenominator));
      }
    }
  }
});

function enumerateLosses(leaves, n, d, event) {
  let numerator = 0n;
  for (let mask = 0; mask < 2 ** leaves; mask++) {
    const lost = Array.from({ length: leaves }, (_, i) => (mask >> i) & 1);
    if (!event(lost)) continue;
    const k = lost.reduce((a, b) => a + b, 0);
    numerator += n ** BigInt(k) * (d - n) ** BigInt(leaves - k);
  }
  return referenceFraction(numerator, d ** BigInt(leaves));
}

test('Erasure probabilities match enumeration of all 512 nine-leaf configurations at every offered rate', () => {
  const seen = new Set();
  const losesGroup = bits => bits.reduce((a, b) => a + b, 0) >= 2;
  for (let seed = 0; seed < 128; seed++) {
    const c = createCase('erasures', seed);
    const rate = c.setting.match(/probability (\d+)\/(\d+)/);
    if (seen.has(rate[0])) continue;
    seen.add(rate[0]);
    const n = BigInt(rate[1]);
    const d = BigInt(rate[2]);
    const shared = c.models.findIndex(m => m.data === 'shared');
    const independent = 1 - shared;
    const e = referenceFraction(n, d);
    for (const slot of [shared, independent]) {
      assert.equal(expected(c, 'one', slot), e);
      assert.equal(expected(c, 'count', slot), referenceFraction(3n * n, d));
    }
    for (const id of ['pair', 'majority', 'depth-two']) assert.equal(expected(c, id, shared), e);
    assert.equal(expected(c, 'pair', independent), enumerateLosses(2, n, d, x => x.every(Boolean)));
    assert.equal(expected(c, 'majority', independent), enumerateLosses(3, n, d, losesGroup));
    const depthTwo = bits => losesGroup([0, 3, 6].map(i => Number(losesGroup(bits.slice(i, i + 3)))));
    assert.equal(expected(c, 'depth-two', independent), enumerateLosses(9, n, d, depthTwo));
  }
  assert.equal(seen.size, 4);
});

function enumerateDraws(weights, count, event) {
  const total = weights.reduce((a, b) => a + b, 0);
  let numerator = 0;
  function visit(draws, multiplicity) {
    if (draws.length === count) {
      if (event(draws)) numerator += multiplicity;
      return;
    }
    for (const [outcome, weight] of weights.entries()) visit([...draws, outcome], multiplicity * weight);
  }
  visit([], 1);
  return referenceFraction(numerator, total ** count);
}

test('Replica readings match ordered-draw enumeration and reproduce the equal-purity counterexample', () => {
  const seen = new Set();
  for (let seed = 0; seed < 128; seed++) {
    const c = createCase('spectra', seed);
    for (const [slot, m] of c.models.entries()) {
      const weights = m.data;
      if (seen.has(weights.join())) continue;
      seen.add(weights.join());
      for (const [id, count] of [['mass', 1], ['purity', 2], ['third', 3], ['fourth', 4]]) {
        assert.equal(expected(c, id, slot), enumerateDraws(weights, count, draws => draws.every(x => x === draws[0])));
      }
      assert.equal(expected(c, 'pairs', slot), enumerateDraws(weights, 4, x => x[0] === x[1] && x[2] === x[3]));
      if (weights.join() === '3,3,0' || weights.join() === '4,1,1') assert.equal(expected(c, 'purity', slot), '1/2');
      if (weights.join() === '3,3,0') assert.equal(expected(c, 'third', slot), '1/4');
      if (weights.join() === '4,1,1') assert.equal(expected(c, 'third', slot), '11/36');
    }
  }
  assert.equal(seen.size, 6);
});

test('Gate readings equal the squared mean of the occupied amplitudes’ signs in all offered dimensions', () => {
  const seen = new Set();
  for (let seed = 0; seed < 128; seed++) {
    const c = createCase('circuits', seed);
    const d = Number(c.subject.match(/among (\d+) labels/)[1]);
    if (seen.has(d)) continue;
    seen.add(d);
    for (const [slot, m] of c.models.entries()) {
      const signs = Array.from({ length: d }, (_, i) => m.data && i === 0 ? -1 : 1);
      for (const id of ['zero', 'basis']) assert.equal(expected(c, id, slot), '1');
      assert.equal(expected(c, 'uniform', slot), referenceFraction(signs.reduce((a, b) => a + b, 0) ** 2, d ** 2));
      assert.equal(expected(c, 'two', slot), referenceFraction((signs[0] + signs[d - 1]) ** 2, 4));
      if (d === 8 && m.data) assert.equal(expected(c, 'uniform', slot), '9/16');
    }
  }
  assert.deepEqual([...seen].sort((a, b) => a - b), [8, 16, 32, 64, 128, 256]);
});
