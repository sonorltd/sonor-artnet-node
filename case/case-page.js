/* ArtNet Node case page: draws everything from out/case.json, out/print.json, out/files.json, parts.json and README.md. */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const get = (u, t) => fetch(u).then(r => { if (!r.ok) throw new Error(u + ' ' + r.status); return t ? r.text() : r.json(); });
  const links = [...document.querySelectorAll('#tabs a')], ids = links.map(a => a.hash.slice(1));
  function show(id) {
    if (!ids.includes(id)) id = ids[0];
    links.forEach((a, i) => { const on = ids[i] === id; a.classList.toggle('on', on); on ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'); $(ids[i]).hidden = !on; });
  }
  addEventListener('hashchange', () => { show(location.hash.slice(1)); scrollTo(0, 0); });
  show(location.hash.slice(1));

  const hm = s => Math.floor(s / 3600) + ' h ' + String(Math.floor(s % 3600 / 60)).padStart(2, '0') + ' min';
  const gbp = v => '£' + v.toFixed(2);
  const table = (head, rows) => '<tr>' + head.map(h => `<th>${h}</th>`).join('') + '</tr>' + rows.map(r => '<tr>' + r.map(c => `<td>${c}</td>`).join('') + '</tr>').join('');
  const sheet = (f, n) => `<figure class="sheet"><a href="out/sheets/${f}_v${V}.svg" target="_blank" rel="noopener"><img src="out/sheets/${f}_v${V}.svg" alt="${n}" loading="lazy"></a><figcaption>${n}. Opens full size.</figcaption></figure>`;

  let BOARD = () => {}, V = '';
  const btns = [...document.querySelectorAll('#boards button')];
  let cur = 'wt32'; try { cur = localStorage.getItem('an-case-board') || cur; } catch (e) { /* private mode */ }
  const board = () => cur;
  function pick(b) {
    cur = btns.some(x => x.dataset.b === b) ? b : 'wt32';
    btns.forEach(x => x.setAttribute('aria-pressed', x.dataset.b === cur));
    try { localStorage.setItem('an-case-board', cur); } catch (e) { /* private mode */ }
    const src = `out/artnet-node-case_${cur}_v${V}.glb`; if (V && $('mv').getAttribute('src') !== src) $('mv').setAttribute('src', src);
    BOARD();
  }
  btns.forEach(x => { x.onclick = () => pick(x.dataset.b); });

  Promise.all([get('out/case.json'), get('out/print.json'), get('out/files.json'), get('parts.json'), get('README.md', 1)]).then(([c, p, files, parts, md]) => {
    V = c.version; $('ver').textContent = 'v' + V; parts.parts.forEach(r => { r.url = r.url.replace('{v}', V); });
    BOARD = () => {
    const b = board(), bd = c.boards[b], pb = p[b], m = pb.materials, rows = parts.parts.filter(r => r.boards.includes(b)), poe = b === 'p4';
    const buy = rows.reduce((a, r) => a + (r.gbp || 0), 0);
    const tile = (b, s) => `<div class="tile"><b>${b}</b><span>${s}</span></div>`;
    $('tiles').innerHTML = tile(`${c.outer.l} × ${Math.round(c.outer.w)} × ${c.outer.h.toFixed(1)}`, `mm outside, ${c.outer.w_ears.toFixed(0)} over the ears`) +
      ['PLA', 'PETG'].map(k => { const t = m[k].total; return tile(hm(t.seconds), `${k}: ${t.grams} g, ${t.metres} m, ${gbp(t.cost_gbp)}`); }).join('') +
      tile('1 plate', `${pb.parts.length} parts, no supports`) + tile(pb.parts_volume_cm3 + ' cm³', 'printed volume') + (poe ? tile('PoE', 'from the switch, no supply') : tile('0.3 A at 5 V', 'estimate, 1.5 W. Supply 1 A or more')) +
      tile('about £' + buy, 'bought parts, estimate') + tile('3 × M3', 'heat-set inserts and lid screws');
    $('check').innerHTML = 'Check on your board before printing: the RJ45 height (13.5 mm) and board thickness (1.6 mm) are typical values' + { wt32: '.', p4: ', and the height of the PoE module (18 mm) is an estimate.' }[b];
    $('sheets1').innerHTML = sheet('X-01_inside-layout-and-section', 'X-01 Inside, layout and section') + sheet('E-01_wiring', 'E-01 Wiring');
    $('sheets2').innerHTML = sheet('G-01_general-arrangement', 'G-01 General arrangement');
    $('fit').innerHTML = table(['Rule', 'Result', 'Measured'], c.fit.filter(r => !/^Mesh/.test(r.rule)).map(r => [esc(r.rule), r.ok ? '<span class="ok">PASS</span>' : 'FAIL', esc(r.got)]));
    $('shots').innerHTML = [['network-end', 'Network and USB-C end'], ['dmx-end', 'DMX end'], ['inside-' + b, bd.name + ', lid off. The upright blocks are jumper plugs'], ['exploded', 'Lid lifted'], ['body', 'The printed body'], ['mounts', 'The two mounts: WT32 and ESP32-P4']]
      .map(([f, t]) => `<figure><img src="out/render-${f}_v${V}.jpg" alt="${t}" loading="lazy"><figcaption>${t}</figcaption></figure>`).join('');
    $('steps').innerHTML = marked.parse(md.split('## Build\n')[1].split('\n## ')[0]);
    const pc = pb.process_changes; $('pset').textContent = `${pc.wall_loops} walls, ${pc.sparse_infill_density} ${pc.sparse_infill_pattern}, Textured PEI.`;
    $('prints').innerHTML = table(['Material', 'Plate', 'Time', 'Filament', 'Length', 'Cost', 'Price used'], ['PLA', 'PETG'].flatMap(k => [...m[k].plates, ...(m[k].plates.length > 1 ? [{ ...m[k].total, plate: 'Total' }] : [])]
      .map(x => [k === 'PLA' ? 'PLA (first print)' : 'PETG', x.plate, hm(x.seconds), x.grams + ' g', x.metres + ' m', gbp(x.cost_gbp), gbp(m[k].gbp_per_kg) + ' per kg'])));
    $('pparts').innerHTML = table(['Part', 'Size as printed', 'Volume', 'Mesh check'], pb.parts.map(x => [esc(x.name), x.size_mm.join(' × ') + ' mm', x.volume_cm3 + ' cm³', `<span class="ok">${x.mesh}</span>`]));
    $('pnote').textContent = `${bd.name}: about £${buy} of bought parts. ${parts.note}`;
    $('ptab').innerHTML = table(['Qty', 'Part', 'Detail', '≈ £'], rows.map(r => [r.qty, (r.url ? `<a href="${esc(r.url)}"${/^http/.test(r.url) ? ' target="_blank" rel="noopener"' : ' download'}>${esc(r.part)}</a>` : esc(r.part)),
      esc(r.spec) + (r.swap ? `<div class="dim">Swap: ${esc(r.swap)}</div>` : ''), r.gbp == null ? 'printed' : r.gbp || 'kit']));
    $('csv').onclick = () => {
      const q = v => '"' + String(v == null ? '' : v).replace(/"/g, '""') + '"';
      const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([['qty', 'part', 'detail', 'gbp', 'url', 'swap'].join(',') + '\n' + rows.map(r => [r.qty, r.part, r.spec, r.gbp, r.url, r.swap].map(q).join(',')).join('\n')], { type: 'text/csv' }));
      a.download = `artnet-node-case-parts-${b}_v${V}.csv`; a.click(); URL.revokeObjectURL(a.href);
    };
    $('ftab').innerHTML = table(['File', 'Size', 'sha256', ''], files.map(f => [esc(f.path), `<span style="white-space:nowrap">${f.bytes > 1e6 ? (f.bytes / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(f.bytes / 1024)) + ' KB'}</span>`, `<span class="dim">${f.sha}</span>`, `<a href="${f.path}" download>Download</a>`]));
    $('doc').innerHTML = marked.parse(md);
    }; pick(cur);
  }).catch(e => { $('tiles').innerHTML = `<div class="note bad">Could not load the case data: ${esc(e.message)}</div>`; });

  const mv = $('mv'); let off = false;
  function lid() {
    $('lid').setAttribute('aria-pressed', off); $('lid').textContent = off ? 'Put the lid back' : 'Lift the lid off';
    if (mv.model) ['case_lid', 'screws'].forEach(n => { const t = mv.model.materials.find(x => x.name === n); if (!t) return;
      const k = t.pbrMetallicRoughness.baseColorFactor.slice(0, 3); t.setAlphaMode(off ? 'MASK' : 'OPAQUE'); t.setAlphaCutoff(0.5); t.pbrMetallicRoughness.setBaseColorFactor([...k, off ? 0 : 1]); });
  }
  mv.addEventListener('load', () => { if (off) lid(); });
  $('lid').onclick = () => { off = !off; lid(); if (off) mv.cameraOrbit = '-25deg 35deg 0.32m'; };
  $('net').onclick = () => { mv.cameraOrbit = '-65deg 68deg 0.3m'; };
  $('dmx').onclick = () => { mv.cameraOrbit = '65deg 68deg 0.3m'; };
  pick(cur);
})();
