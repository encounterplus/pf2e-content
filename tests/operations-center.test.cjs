const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');

const root = path.resolve(__dirname, '..');
const pages = fs.readFileSync(path.join(root, 'pages.json'), 'utf8');

// tools/build_operations_center.py embeds the system's dark palette in each
// page; a stale pages.json shows up here after a system palette change.
test('Operations Center pages carry the shared dark palette', () => {
  assert.match(pages, /--ops-paper:\s*#181716;/);
});
