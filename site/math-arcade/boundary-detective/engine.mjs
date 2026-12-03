/* Pure game rules. Every instrument reports a reduced rational number. */
export const families = Object.freeze({
  springs: 'Spring layers',
  erasures: 'Erasure tree',
  spectra: 'Replica spectra',
  circuits: 'Quantum phase gate'
});

const salts = { springs: 0x24a98755, erasures: 0x86ab521f, spectra: 0x3c98e116, circuits: 0x61744d81 };
const researchBase = 'https://github.com/Albertito-AI/atlas-open-mathematics/blob/main/research/holography/';
export const budget = 2;

function gcd(a, b) {
  while (b !== 0n) [a, b] = [b, a % b];
  return a;
}

function fraction(numerator, denominator = 1) {
  const n = BigInt(numerator);
  const d = BigInt(denominator);
  if (n < 0n || d <= 0n) throw new RangeError('Expected a nonnegative fraction with positive denominator');
  const g = gcd(n, d);
  return { n: n / g, d: d / g };
}

function show({ n, d }) {
  return d === 1n ? String(n) : String(n) + '/' + String(d);
}

function mix(value) {
  value = Math.imul(value ^ (value >>> 16), 0x7feb352d);
  value = Math.imul(value ^ (value >>> 15), 0x846ca68b);
  return (value ^ (value >>> 16)) >>> 0;
}

function model(name, detail, visual, data) {
  return { name, detail, visual, data };
}

function probe(id, name, detail, evaluate) {
  return { id, name, detail, evaluate };
}

function springs(variant) {
  const soft = 2 + (variant % 3);
  const firm = soft + 1 + ((variant >>> 5) % 4);
  const load = 1 + ((variant >>> 12) % 4);
  const spring = (a, b) => model(a + ' then ' + b, 'From the handle, stiffness ' + a + ' comes first and ' + b + ' is nearest the wall.', { kind: 'spring', values: [a, b] }, [a, b]);
  const force = (s, drive) => ([a, b]) => fraction(drive * a * (b + s), a + b + s);
  return {
    subject: 'Two springs behind a wall',
    setting: 'Two springs meet at a hidden joint. You can pull the handle, or attach a brace of stiffness ' + load + ' at the joint before pulling. The instrument reads the force at the handle.',
    models: [spring(soft, firm), spring(firm, soft)],
    probes: [
      probe('bare', 'Bare joint', 'Pull the handle one unit.', force(0, 1)),
      probe('braced', 'Braced joint', 'Attach the brace, then pull one unit.', force(load, 1)),
      probe('bare-double', 'Double pull', 'Leave the joint bare and pull two units.', force(0, 2)),
      probe('braced-double', 'Braced double pull', 'Attach the brace, then pull two units.', force(load, 2))
    ],
    guide: 'If a is the spring nearest the handle, b the far spring, s the brace stiffness and x the pull, the boundary force is x × a(b + s)/(a + b + s). A bare joint has s = 0. The same formula describes a unit mass at the bare joint driven exponentially at positive Laplace frequency r, with s = r².',
    explanation: 'With the joint bare, ab/(a+b) is symmetric in the two springs. Doubling the pull just doubles that same reading. The brace adds a restoring force at the joint, so exchanging the springs now changes the boundary force.',
    decisive: 'braced', source: researchBase + '03-layered-response.md',
    sourceLabel: 'Layered response and the inverse problem'
  };
}

function majority({ n, d }) {
  return fraction(3n * n * n * d - 2n * n * n * n, d ** 3n);
}

function erasures(variant) {
  const rates = [[1, 5], [1, 4], [1, 3], [2, 5]];
  const [n, d] = rates[variant % rates.length];
  const e = fraction(n, d);
  const p = show(e);
  const leaf = model('Independent losses', 'Every leaf has its own loss event with probability ' + p + '.', { kind: 'tree', shared: false }, 'independent');
  const common = model('One shared loss', 'One event with probability ' + p + ' erases every leaf together.', { kind: 'tree', shared: true }, 'shared');
  const atDepth = depth => rule => {
    let z = e;
    if (rule === 'independent') for (let level = 0; level < depth; level++) z = majority(z);
    return z;
  };
  return {
    subject: 'Three shares, one message',
    setting: 'One leaf fails with probability ' + p + '. Each parent fails when at least two of its three children fail. The meter reports exact probabilities or expected counts across repeated messages.',
    models: [leaf, common],
    probes: [
      probe('one', 'One leaf', 'Probability a selected leaf fails.', () => e),
      probe('count', 'Expected losses', 'Average number lost among three siblings.', () => fraction(3 * n, d)),
      probe('pair', 'Two leaves together', 'Probability two specified siblings both fail.', rule => rule === 'shared' ? e : fraction(n * n, d * d)),
      probe('majority', 'One decoding layer', 'Probability a group of three fails.', atDepth(1)),
      probe('depth-two', 'Two decoding layers', 'Failure probability after grouping nine leaves twice.', atDepth(2))
    ],
    guide: 'For three independent inputs with failure probability z, a parent fails with f(z) = 3z² − 2z³. A second independent layer uses f(f(z)). In the shared model one event decides every outcome.',
    explanation: 'The single-leaf probability and the average number of losses give the same answers under both models. A joint or majority reading sees how often failures coincide. A shared erasure propagates through every layer.',
    decisive: 'majority', source: researchBase + '05-erasure-tree.md',
    sourceLabel: 'Erasure codes and correlated reconstruction'
  };
}

function spectra(variant) {
  const offset = variant % 3;
  const spectrum = weights => {
    const values = weights.map(w => w + offset);
    const total = values.reduce((a, b) => a + b, 0);
    const probs = values.map(w => show(fraction(w, total)));
    return model('(' + probs.join(', ') + ')', 'Three possible outcomes with these probabilities in order.', { kind: 'spectrum', values, total }, values);
  };
  const power = k => values => {
    const total = BigInt(values.reduce((a, b) => a + b, 0));
    return fraction(values.reduce((sum, w) => sum + BigInt(w) ** BigInt(k), 0n), total ** BigInt(k));
  };
  return {
    subject: 'Two spectra with equal purity',
    setting: 'A source emits one of three outcomes. Each draw uses the same hidden probability distribution. Measure how often repeated independent draws match.',
    models: [spectrum([3, 3, 0]), spectrum([4, 1, 1])],
    probes: [
      probe('mass', 'Total probability', 'Sum all three probabilities.', power(1)),
      probe('purity', 'Two draws match', 'Probability two draws give the same outcome.', power(2)),
      probe('third', 'Three draws match', 'Probability all three give the same outcome.', power(3)),
      probe('pairs', 'Two separate pairs', 'Probability each pair matches within itself.', values => { const p = power(2)(values); return fraction(p.n ** 2n, p.d ** 2n); }),
      probe('fourth', 'Four draws match', 'Probability all four give the same outcome.', power(4))
    ],
    guide: 'For probabilities p₁, p₂, p₃, the chance that k independent draws all match is p₁ᵏ + p₂ᵏ + p₃ᵏ. Two separate pairs both matching gives the square of the two-draw reading.',
    explanation: 'The total and the sum of squares agree for these spectra. Repeating the pair experiment independently only squares that common value. Requiring three outcomes to match measures a different moment and separates the candidates.',
    decisive: 'third', source: researchBase + '09-replica-moments.md',
    sourceLabel: 'Replica moments and missing entropy'
  };
}

function circuits(variant) {
  const n = 3 + (variant % 6);
  const dim = 2 ** n;
  return {
    subject: 'A phase hidden among ' + dim + ' labels',
    setting: 'A gate acts on ' + n + ' qubits with ' + dim + ' possible bit strings. A return test measures the probability that the output passes a projection onto the original input state.',
    models: [
      model('Identity gate', 'Every basis amplitude keeps its original sign.', { kind: 'phase', flipped: false }, false),
      model('One-sign flip', 'Only the all-zero amplitude changes sign. The other ' + (dim - 1) + ' signs stay fixed.', { kind: 'phase', flipped: true }, true)
    ],
    probes: [
      probe('zero', 'All-zero label', 'Prepare one basis label and test its return.', () => fraction(1)),
      probe('uniform', 'Uniform superposition', 'Give all labels equal amplitude and test return.', flipped => flipped ? fraction((dim - 2) ** 2, dim ** 2) : fraction(1)),
      probe('basis', 'Random basis label', 'Average return over all individual labels.', () => fraction(1)),
      probe('two', 'Two-label superposition', 'Give all-zeros and all-ones equal amplitude and test return.', flipped => fraction(flipped ? 0 : 1))
    ],
    guide: 'A return probability is the squared overlap with the input. A basis label with a minus sign still returns with probability one. In an equal superposition, first average the signs of the occupied labels, then square the result.',
    explanation: 'An isolated label has no relative phase against which to read a sign change. With d labels the uniform return under the flip is (1 − 2/d)², which approaches one as d grows. An equal coherent superposition of the two extreme labels turns a single sign change into exactly zero overlap.',
    decisive: 'two', source: researchBase + '10-channel-tests.md',
    sourceLabel: 'Quantum channel tests and worst-case failure'
  };
}

const builders = { springs, erasures, spectra, circuits };

export function createCase(family, seed) {
  if (!Object.hasOwn(families, family)) throw new RangeError('Unknown case family');
  if (!Number.isInteger(seed) || seed < 0 || seed > 0xffffffff) throw new RangeError('Seed must be an unsigned 32-bit integer');
  const key = seed ^ salts[family];
  const config = builders[family](mix(key));
  if (mix(key ^ 0xb5297a4d) & 1) config.models.reverse();
  return { ...config, family, seed, hidden: mix(key ^ 0x68e31da4) & 1 };
}

export function createRound(instance) {
  return { instance, prediction: null, ledger: [], verdict: null };
}

function requireModel(index) {
  if (index !== 0 && index !== 1) throw new RangeError('Select one of the two models');
}

export function predict(round, index) {
  requireModel(index);
  if (round.prediction !== null) throw new Error('Prediction already recorded');
  return { ...round, prediction: index };
}

export function expected(instance, probeId, modelIndex) {
  requireModel(modelIndex);
  const selected = instance.probes.find(p => p.id === probeId);
  if (!selected) throw new RangeError('Unknown measurement');
  return show(selected.evaluate(instance.models[modelIndex].data));
}

export function measure(round, probeId) {
  if (round.verdict || round.prediction === null) throw new Error('Record a prediction in an open case first');
  if (round.ledger.length >= budget) throw new Error('The measurement budget is exhausted');
  if (round.ledger.some(row => row.id === probeId)) throw new Error('This measurement has already been taken');
  const reading = expected(round.instance, probeId, round.instance.hidden);
  return { ...round, ledger: [...round.ledger, { id: probeId, reading }] };
}

export function compatible(round) {
  return [0, 1].filter(i => round.ledger.every(row => expected(round.instance, row.id, i) === row.reading));
}

export function decide(round, choice) {
  if (choice !== 'both') requireModel(choice);
  if (round.verdict || round.ledger.length === 0) throw new Error('An open case and one reading are required');
  const fitting = compatible(round);
  let status = 'contradicted';
  let score = 0;
  if (fitting.length === 2) {
    status = choice === 'both' ? 'honest' : 'unsupported';
    if (choice === 'both') score = 1;
  } else if (choice === fitting[0]) {
    status = 'identified';
    score = 2 + budget - round.ledger.length;
  } else if (choice === 'both') {
    status = 'missed';
  }
  return { ...round, verdict: { choice, status, score } };
}

export function caseUrl(base, family, seed) {
  const url = new URL(base);
  url.searchParams.set('case', family);
  url.searchParams.set('seed', String(seed));
  url.hash = '';
  return url;
}

export function readCaseUrl(base, fallbackSeed) {
  const url = new URL(base);
  const requested = url.searchParams.get('case');
  const family = Object.hasOwn(families, requested) ? requested : 'springs';
  const value = url.searchParams.get('seed');
  const valid = value !== null && /^\d{1,10}$/.test(value) && Number(value) <= 0xffffffff;
  return { family, seed: valid ? Number(value) : fallbackSeed() };
}

export function nextSeed(previous, randomWord) {
  const value = randomWord() >>> 0;
  return value === previous ? (value + 1) >>> 0 : value;
}
