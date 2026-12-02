const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');

test('legacy compendium damage remains available for migration and fallback', () => {
  const packRoot = path.join(root, 'compendium', 'packs');
  let checked = 0;

  for (const source of fs.readdirSync(packRoot)) {
    const file = path.join(packRoot, source, 'creatures.json');
    if (!fs.existsSync(file)) continue;

    for (const creature of JSON.parse(fs.readFileSync(file, 'utf8'))) {
      for (const attack of creature.data?.attacks || []) {
        if (!attack.damage) continue;
        assert.equal(typeof attack.damage, 'string');
        assert.doesNotMatch(attack.damage, /\]\((?:\/)?roll\b/);
        checked += 1;
      }
    }
  }

  assert.ok(checked > 3000, `expected broad creature coverage, checked ${checked}`);
});
