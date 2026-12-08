const { test } = require('node:test');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const { Resvg } = require('@resvg/resvg-js');
const path = require('node:path');

test('baseline moves colored ink within a transparent cell', () => {
  const request = { tex: 'x', cw: 10, ch: 24, em: 20, color: '#123456' };
  const input = [0.6, 0.8].map(baseline => JSON.stringify({ ...request, baseline })).join('\n');
  const lines = execFileSync(process.execPath, [path.join(__dirname, 'helper.cjs')],
                             { input, encoding: 'utf8' }).trim().split('\n');
  const tops = lines.map(line => {
    const { ok, cols, rows, png } = JSON.parse(line);
    assert.ok(ok);
    assert.equal(rows, 1);
    const width = cols * request.cw;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
      width="${width}" height="24"><image width="${width}" height="24"
      xlink:href="data:image/png;base64,${png}"/></svg>`;
    const pixels = new Resvg(svg).render().pixels;
    assert.equal(pixels[3], 0);
    let first = Infinity;
    let opaque = 0;
    for (let i = 0; i < pixels.length; i += 4) {
      if (pixels[i+3]) first = Math.min(first, Math.floor(i / (4 * width)));
      if (pixels[i+3] === 255) {
        assert.deepEqual([...pixels.subarray(i, i + 3)], [18, 52, 86]);
        opaque++;
      }
    }
    assert.ok(opaque > 0);
    return first;
  });
  assert.equal(tops[1] - tops[0], 5);
});
