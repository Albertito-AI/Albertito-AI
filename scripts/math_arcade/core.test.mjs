// Offline tests of the same modules used by the browser. No network or npm dependencies.
import test from 'node:test';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { dailyPuzzle, parseRoute, todaySG } from '../../site/math-arcade/arcade-state.mjs';
import { combine, findRoute, initialTiles, makeForge } from '../../site/math-arcade/forge.mjs';
import { makeBoard, shortestRoute } from '../../site/math-arcade/lattice.mjs';
import { makeNim, nimSum, optimalMove, playMove as take } from '../../site/math-arcade/nim.mjs';
import { minimumSolution } from '../../site/math-arcade/parity.mjs';
import * as reversi from '../../site/math-arcade/reversi.mjs';
import { countSolutions, findLogicalHint, makeSudoku } from '../../site/math-arcade/sudoku-engine.mjs';

const levels = [0, 1, 2];
const seeds = [0xffffffff, 0, 1, 2, 4294967296, -1,
  ...Array.from({ length: 256 }, (_, i) => Math.imul(i + 3, 2654435761) >>> 0)];
const sample = seeds.filter(n => n >= 0 && n <= 0xffffffff).slice(0, 24);

test('Target Forge preserves existing shared and daily deals', () => {
  // SHA-256 of JSON deals from db348a81 for each level in the exact seed order above.
  // A mismatch changes an existing puzzle URL. Review individual deals before updating.
  const expected = [
    '358afb1ad783e3b89b1b8785bd198d9c9b2df00061efaf4528f830128f129a02',
    '574ead535ca2bd67fcc5596fa5f35acb810048b19229470226de5c0d8a6f6b37',
    'e846e3de4352e056fc0ace1b5145b2bf282e7a4cebe9944457194f2c773cf2ff'
  ];
  for (const level of levels) {
    const deals = seeds.map(seed => makeForge(level, seed));
    assert.equal(createHash('sha256').update(JSON.stringify(deals)).digest('hex'), expected[level]);
  }
});

test('Target Forge hints reach the exact target and respect the difficulty promise', () => {
  for (const level of levels) for (const seed of sample) {
    const { numbers, target } = makeForge(level, seed);
    let tiles = initialTiles(numbers);
    const path = findRoute(tiles, target, { integerOnly: level < 2 });
    assert.equal(path?.length, 3);
    if (level === 1) assert.equal(findRoute(tiles, target, { ops: ['+', '*'] }), null);
    if (level === 2) assert.equal(findRoute(tiles, target, { integerOnly: true }), null);
    for (const { a, b, op } of path) tiles = combine(tiles, a, op, b);
    assert.deepEqual(tiles.map(t => [t.n, t.d]), [[target, 1]]);
  }
});

test('Every four-by-four Parity Lights pattern has the correct minimum or is impossible', () => {
  const toggle = Array.from({ length: 16 }, (_, i) => {
    let mask = 0;
    for (let j = 0; j < 16; j++) {
      if (Math.abs(i % 4 - j % 4) + Math.abs((i >> 2) - (j >> 2)) <= 1) mask |= 1 << j;
    }
    return mask;
  });
  function simulate(presses) {
    let grid = 0, count = 0;
    for (let i = 0; i < 16; i++) if (presses & (1 << i)) {
      grid ^= toggle[i];
      count++;
    }
    return [grid, count];
  }
  const minimum = new Map();
  for (let presses = 0; presses < 65536; presses++) {
    const [grid, count] = simulate(presses);
    minimum.set(grid, Math.min(minimum.get(grid) ?? Infinity, count));
  }
  for (let grid = 0; grid < 65536; grid++) {
    const answer = minimumSolution(4, grid);
    if (!minimum.has(grid)) assert.equal(answer, null);
    else {
      assert.ok(Number.isInteger(answer) && answer >= 0 && answer < 65536);
      assert.deepEqual(simulate(answer), [grid, minimum.get(grid)]);
    }
  }
});

test('Lattice paths stay on the board and reach the beacon at par', () => {
  for (const level of levels) for (const seed of sample) {
    const board = makeBoard(level, seed);
    const moves = shortestRoute(board);
    assert.equal(moves.length, board.par);
    let position = board.start;
    for (const move of moves) {
      const [dx, dy] = board.vectors[move];
      const x = position % board.size + dx;
      const y = Math.floor(position / board.size) + dy;
      assert.ok(x >= 0 && y >= 0 && x < board.size && y < board.size);
      position = x + y * board.size;
      assert.ok(!board.blocked.has(position));
    }
    assert.equal(position, board.goal);
  }
});

test('Two perfect Nim players always finish with the predicted winner', () => {
  for (const level of levels) for (const seed of seeds.slice(6)) {
    let heaps = makeNim(level, seed);
    const firstWins = nimSum(heaps) !== 0;
    let moves = 0;
    while (heaps.some(Boolean)) {
      const { heap, take: amount } = optimalMove(heaps);
      assert.ok(amount > 0 && amount <= heaps[heap]);
      heaps = take(heaps, heap, amount);
      moves++;
    }
    assert.equal(moves % 2 === 1, firstWins);
  }
});

test('Reversi endgames replay from legal histories including passes', () => {
  for (const level of levels) for (const seed of sample) {
    const puzzle = reversi.makeEndgame(level, seed);
    let board = reversi.startBoard(), side = reversi.BLACK;
    for (const square of puzzle.history) {
      if (square === -1) assert.deepEqual(reversi.legalMoves(board, side), []);
      else board = reversi.playMove(board, square, side);
      side = -side;
    }
    assert.equal(side, puzzle.side);
    assert.deepEqual(board, puzzle.board);
    assert.ok(puzzle.analysis[0].score > puzzle.analysis.at(-1).score);
  }
});

test('Sudoku hints preserve the unique solution and teach the first two levels to completion', () => {
  for (const level of levels) for (const seed of sample) {
    const { puzzle, solution } = makeSudoku(level, seed);
    const board = [...puzzle];
    assert.equal(countSolutions(board), 1);
    for (let hint; (hint = findLogicalHint(board));) {
      assert.equal(board[hint.index], 0);
      assert.equal(hint.digit, solution[hint.index]);
      board[hint.index] = hint.digit;
    }
    if (level < 2) assert.deepEqual(board, solution);
  }
});

test('The daily rotation changes at midnight in Singapore and round trips its puzzle links', () => {
  assert.equal(todaySG(new Date('2026-12-31T15:59:59Z')), '2026-12-31');
  assert.equal(todaySG(new Date('2026-12-31T16:00:00Z')), '2027-01-01');
  const pairs = new Set();
  for (let i = 1; i <= 9; i++) {
    const day = '2027-01-0' + i;
    const puzzle = dailyPuzzle(day);
    assert.deepEqual(parseRoute('#daily/' + day, day), { view: 'play', ...puzzle });
    pairs.add(puzzle.game + '/' + puzzle.level);
  }
  assert.equal(pairs.size, 9);
});
