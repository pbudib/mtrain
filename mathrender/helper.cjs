#!/usr/bin/env node
'use strict';

const { createInterface } = require('node:readline');
const { Resvg } = require('@resvg/resvg-js');

// MathJax's SVG viewBox uses 1000 units per em with the baseline at y = 0.
// Extend that viewBox to the terminal cell edges and rasterize just once.
function place(req, box) {
  const [left, top, width, height] = box;
  const { cw, ch, em, display, auto_display, max_cols = 0 } = req;
  let scale = em / 1000;
  const baseline = Math.round(ch * (req.baseline > 0 && req.baseline < 1 ? req.baseline : 0.78));
  let anchored = !display;
  if (!display) {
    const ascent = Math.max(0, -top) * scale;
    const descent = Math.max(0, top + height) * scale;
    let fit = Math.min(1, ascent > 0 ? baseline / ascent : 1,
                          descent > 0 ? (ch - baseline) / descent : 1);
    if (fit < 0.8) {
      anchored = false;
      fit = Math.min(1, ch / (height * scale));
    }
    if (auto_display && fit < 0.70) return { needs_display: true };
    scale *= fit;
  }
  const side = display ? 0 : cw / 6;
  if (max_cols) scale = Math.min(scale, (max_cols * cw - 2 * side) / width);
  const cols = Math.max(1, Math.ceil((width * scale + 2 * side) / cw - 1e-10));
  const rows = display ? Math.max(1, Math.ceil(height * scale / ch + 0.5)) : 1;
  const pxW = cols * cw;
  const pxH = rows * ch;
  if (pxW * pxH > 16000000) throw Error('Formula exceeds rendering limits');
  const x = display ? left : left - (pxW / scale - width) / 2;
  const y = anchored ? -baseline / scale : top - (pxH / scale - height) / 2;
  return { cols, rows, pxW, pxH, viewBox: [x, y, pxW / scale, pxH / scale].join(' ') };
}

async function renderer() {
  const mj = await require('mathjax').init({
    loader: { load: ['input/tex', 'output/svg', 'adaptors/liteDOM'] },
    tex: {
      packages: { '[-]': ['noundefined', 'require', 'autoload'] },
      formatError(_jax, error) { throw error; }
    },
    svg: { fontCache: 'local', linebreaks: { inline: false }, displayOverflow: 'overflow' },
    startup: { typeset: false }
  });
  const startup = mj.startup;
  const adaptor = startup.adaptor;
  return async function render(req) {
    const { tex, cw, ch, em, max_cols = 0 } = req;
    if (typeof tex !== 'string' || !tex.trim()) throw Error('Empty formula');
    if (!Number.isInteger(cw) || cw < 1 || cw > 512 || !Number.isInteger(ch) || ch < 1 ||
        ch > 1024 || !Number.isFinite(em) || em <= 0 || em > 1024 ||
        !Number.isInteger(max_cols) || max_cols < 0 || max_cols > 4096) {
      throw Error('Invalid render dimensions');
    }
    // Each expression gets its own macro definitions and equation numbering.
    // The SVG output engine and its locally installed font data stay warm.
    const doc = startup.mathjax.document('', {
      InputJax: startup.getInputJax(), OutputJax: startup.output
    });
    const node = await doc.convertPromise(tex, { format: 'TeX', display: !!req.display, em, ex: em / 2 });
    const svg = adaptor.tags(node, 'svg')[0];
    // Font-backed glyphs are paths. A text fallback needs a system font and
    // would silently disappear in our offline, font-independent rasterizer.
    if (adaptor.tags(svg, 'text').length) throw Error('Glyph unavailable in MathJax fonts');
    const box = (adaptor.getAttribute(svg, 'viewBox') || '').trim().split(/\s+/).map(Number);
    if (box.length !== 4 || !box.every(Number.isFinite) || box[2] <= 0 || box[3] <= 0) {
      throw Error('Formula has no drawable bounds');
    }
    const layout = place(req, box);
    if (layout.needs_display) return { ok: false, needs_display: true };
    adaptor.setAttribute(svg, 'width', String(layout.pxW));
    adaptor.setAttribute(svg, 'height', String(layout.pxH));
    adaptor.setAttribute(svg, 'viewBox', layout.viewBox);
    const color = /^#[\da-f]{6}$/i.test(req.color) ? req.color : '#ffffff';
    const xml = adaptor.serializeXML(svg).replaceAll('currentColor', color);
    const png = new Resvg(xml, { font: { loadSystemFonts: false } }).render().asPng();
    return { ok: true, cols: layout.cols, rows: layout.rows, png: png.toString('base64') };
  };
}

async function main() {
  const option = process.argv[2];
  if (option === '--version' || option === '-v') {
    console.log('mtrain-mathjax 4 (MathJax + resvg)');
    return;
  }
  const render = await renderer();
  if (option === '--check') {
    await render({ tex: 'α ∈ ℝ', cw: 10, ch: 20, em: 20 });
    console.log('MathJax + resvg ready');
    return;
  }
  if (option) throw Error('usage: mtrain-mathjax [--version | --check]');
  for await (const line of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
    if (!line.trim()) continue;
    try {
      console.log(JSON.stringify(await render(JSON.parse(line))));
    } catch (error) {
      console.log(JSON.stringify({ ok: false, error: error.message }));
    }
  }
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
