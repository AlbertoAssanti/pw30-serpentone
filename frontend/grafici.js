/* Grafici SVG della dashboard, senza librerie esterne.
   Regole: un solo asse verticale per grafico, segni sottili (linee 2 px, colonne ≤ 24 px con estremo arrotondato),
   griglia leggera, legenda sempre presente con due o più serie, valori nel riquadro di suggerimento al passaggio del mouse. */
const NS = 'http://www.w3.org/2000/svg';
const G = {};
G.INCHIOSTRO = '#1b1c1d'; G.GRIGIO = '#55595c'; G.PETROLIO = '#1f6fb2'; G.MATTONE = '#b5432f';

G.el = (tag, attr = {}, figli = []) => {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attr)) if (v !== undefined && v !== null) e.setAttribute(k, v);
  for (const f of [].concat(figli)) e.append(f);
  return e;
};
G.testo = (x, y, s, attr = {}) => G.el('text', { x, y, 'font-size': 11.5, fill: '#55595c', ...attr }, [document.createTextNode(s)]);

/* numeri all'italiana */
G.num = (v, dec = 0) => v == null ? '–' : v.toLocaleString('it-IT', { minimumFractionDigits: dec, maximumFractionDigits: dec, useGrouping: 'always' }).replace(/^-/, '−');   // segno meno tipografico   // 'always': anche 2.657 (in italiano il separatore partirebbe da 5 cifre)
G.euro = (v, dec = 0) => v == null ? '–' : G.num(v, dec) + ' €';
G.compatto = v => Math.abs(v) >= 1e6 ? G.num(v / 1e6, 1) + ' mln' : Math.abs(v) >= 1e4 ? G.num(v / 1e3, 0) + 'k' : G.num(v, Math.abs(v) < 10 && v % 1 ? 1 : 0);
G.pct = (v, dec = 0) => v == null ? '–' : G.num(v * 100, dec) + '%';
G.data = s => { const [a, m, g] = s.split('-'); return `${g}/${m}/${a.slice(2)}`; };
G.dataBreve = s => { const [, m, g] = s.split('-'); return `${+g} ${['gen','feb','mar','apr','mag','giu','lug','ago','set','ott','nov','dic'][+m - 1]}`; };

/* tacche "pulite" */
G.tacche = (min, max, n = 5) => {
  if (max === min) max = min + 1;
  const passo0 = (max - min) / n, p = Math.pow(10, Math.floor(Math.log10(passo0)));
  const passo = [1, 2, 2.5, 5, 10].map(k => k * p).find(s => s >= passo0);
  const t = [];
  for (let v = Math.floor(min / passo) * passo; v <= max + passo * 1e-9; v += passo) t.push(+v.toFixed(10));
  if (t[t.length - 1] < max) t.push(t[t.length - 1] + passo);
  return t;
};

/* riquadro di suggerimento condiviso */
G.tip = (() => {
  let d;
  return {
    mostra(ev, html) {
      if (!d) { d = document.createElement('div'); d.className = 'suggerimento'; document.body.append(d); }
      d.innerHTML = html; d.style.display = 'block';
      const w = d.offsetWidth, h = d.offsetHeight;
      let x = ev.clientX + 14, y = ev.clientY - h - 10;
      if (x + w > innerWidth - 8) x = ev.clientX - w - 14;
      if (y < 8) y = ev.clientY + 16;
      d.style.left = x + 'px'; d.style.top = y + 'px';
    },
    nascondi() { if (d) d.style.display = 'none'; }
  };
})();

G.legenda = (el, voci) => {
  if (voci.length < 2) return;
  const l = document.createElement('div'); l.className = 'legenda';
  l.innerHTML = voci.map(v => `<span><i class="${v.tipo || ''}" style="background:${v.colore}"></i>${v.nome}</span>`).join('');
  el.append(l);
};

G.svg = (el, alt, larg) => {
  const W = larg || Math.max(320, el.clientWidth || 600);
  return { W, s: G.el('svg', { viewBox: `0 0 ${W} 100`, role: 'img' }) };
};

/* colonna con estremo arrotondato (4 px) e base quadrata */
G.colonna = (x, y0, y1, w, colore, r = 4) => {
  const top = Math.min(y0, y1), h = Math.abs(y1 - y0);
  if (h < 0.5) return G.el('rect', { x, y: top, width: w, height: 0.5, fill: colore });
  const rr = Math.min(r, h, w / 2);
  const su = y1 < y0;                          // valore positivo: arrotondato in alto
  const d = su
    ? `M${x},${y0}V${top + rr}Q${x},${top} ${x + rr},${top}H${x + w - rr}Q${x + w},${top} ${x + w},${top + rr}V${y0}Z`
    : `M${x},${y0}V${top + h - rr}Q${x},${top + h} ${x + rr},${top + h}H${x + w - rr}Q${x + w},${top + h} ${x + w},${top + h - rr}V${y0}Z`;
  return G.el('path', { d, fill: colore });
};

/* ---------------------------------------------------------------- colonne (anche impilate)
   opz: { categorie:[...], serie:[{chiave,nome,colore}], valori:{cat:{chiave:v}}, formato, altezza, etichettaX, marcatore } */
G.colonne = (el, opz) => {
  el.innerHTML = '';
  G.legenda(el, opz.serie.map(s => ({ nome: s.nome, colore: s.colore })));
  const { W, s } = G.svg(el);
  const H = opz.altezza || 230, m = { l: 52, r: 10, t: 10, b: 26 };
  const tot = opz.categorie.map(c => opz.serie.reduce((a, se) => a + Math.max(0, opz.valori[c]?.[se.chiave] || 0), 0));
  const tk = G.tacche(0, Math.max(...tot, 1));
  const ymax = tk[tk.length - 1];
  const Y = v => H - m.b - (v / ymax) * (H - m.t - m.b);
  const banda = (W - m.l - m.r) / opz.categorie.length;
  const w = Math.min(24, Math.max(2, banda * 0.66));
  s.setAttribute('viewBox', `0 0 ${W} ${H}`);
  for (const t of tk) {
    s.append(G.el('line', { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), stroke: t === 0 ? '#b4b7b9' : '#ecece8', 'stroke-width': 1 }));
    s.append(G.testo(m.l - 7, Y(t) + 4, (opz.formatoAsse || G.compatto)(t), { 'text-anchor': 'end' }));
  }
  const passoEt = Math.ceil(opz.categorie.length / Math.floor((W - m.l) / 64));
  opz.categorie.forEach((c, i) => {
    const x = m.l + i * banda + (banda - w) / 2;
    let base = 0;
    const g = G.el('g');
    opz.serie.forEach((se, k) => {
      const v = Math.max(0, opz.valori[c]?.[se.chiave] || 0);
      if (!v) return;
      const y0 = Y(base), y1 = Y(base + v);
      const ultimo = opz.serie.slice(k + 1).every(s2 => !(opz.valori[c]?.[s2.chiave] > 0));
      g.append(ultimo ? G.colonna(x, y0, y1, w, se.colore) : G.el('rect', { x, y: y1, width: w, height: Math.max(0, y0 - y1 - (base ? 0 : 0)), fill: se.colore }));
      if (!ultimo) g.append(G.el('rect', { x, y: y1 - 1, width: w, height: 2, fill: '#fff' }));   // spazio di 2 px tra i segmenti
      base += v;
    });
    const area = G.el('rect', { x: m.l + i * banda, y: m.t, width: banda, height: H - m.t - m.b, fill: 'transparent' });
    area.addEventListener('mousemove', ev => {
      const righe = opz.serie.filter(se => opz.valori[c]?.[se.chiave]).map(se =>
        `<div class="riga"><i style="background:${se.colore}"></i>${se.nome}: <b>${(opz.formato || G.euro)(opz.valori[c][se.chiave])}</b></div>`).join('');
      G.tip.mostra(ev, `<b>${(opz.etichettaTip || opz.etichettaX || (x => x))(c)}</b>${righe}${opz.serie.length > 1 ? `<div>Totale: <b>${(opz.formato || G.euro)(tot[i])}</b></div>` : ''}`);
      g.style.opacity = .78;
    });
    area.addEventListener('mouseleave', () => { G.tip.nascondi(); g.style.opacity = 1; });
    s.append(g, area);
    if (i % passoEt === 0) s.append(G.testo(m.l + i * banda + banda / 2, H - 8, (opz.etichettaX || (x => x))(c), { 'text-anchor': 'middle' }));
  });
  if (opz.marcatore) {
    const i = opz.categorie.findIndex(c => c > opz.marcatore.dopo);
    if (i > 0) {
      const x = m.l + i * banda;
      s.append(G.el('line', { x1: x, x2: x, y1: m.t, y2: H - m.b, stroke: '#1b1c1d', 'stroke-width': 1, 'stroke-dasharray': '3 3' }));
      s.append(G.testo(x + 5, m.t + 10, opz.marcatore.testo, { fill: '#1b1c1d' }));
    }
  }
  el.append(s);
};

/* ---------------------------------------------------------------- linee nel tempo
   opz: { x:[date ISO], serie:[{nome,colore,valori,tratteggio}], formato, altezza, riferimento:{valore,testo}, marcatore:{x,testo}, min } */
G.linee = (el, opz) => {
  el.innerHTML = '';
  G.legenda(el, opz.serie.map(s => ({ nome: s.nome, colore: s.colore, tipo: s.tratteggio ? 'tratteggio' : 'linea' })));
  const { W, s } = G.svg(el);
  const H = opz.altezza || 240, m = { l: 52, r: 64, t: 12, b: 26 };
  const tutti = opz.serie.flatMap(se => se.valori.filter(v => v != null));
  if (opz.riferimento) tutti.push(opz.riferimento.valore);
  const tk = G.tacche(opz.min ?? Math.min(0, ...tutti), Math.max(...tutti));
  const y0 = tk[0], y1 = tk[tk.length - 1];
  const n = opz.x.length;
  const X = i => m.l + (n === 1 ? 0 : i * (W - m.l - m.r) / (n - 1));
  const Y = v => H - m.b - ((v - y0) / (y1 - y0)) * (H - m.t - m.b);
  s.setAttribute('viewBox', `0 0 ${W} ${H}`);
  for (const t of tk) {
    s.append(G.el('line', { x1: m.l, x2: W - m.r, y1: Y(t), y2: Y(t), stroke: '#ecece8', 'stroke-width': 1 }));
    s.append(G.testo(m.l - 7, Y(t) + 4, (opz.formatoAsse || G.compatto)(t), { 'text-anchor': 'end' }));
  }
  const passo = Math.max(1, Math.ceil(n / Math.floor((W - m.l - m.r) / 70)));
  opz.x.forEach((d, i) => { if (i % passo === 0) s.append(G.testo(X(i), H - 8, G.dataBreve(d), { 'text-anchor': 'middle' })); });
  if (opz.riferimento) {
    s.append(G.el('line', { x1: m.l, x2: W - m.r, y1: Y(opz.riferimento.valore), y2: Y(opz.riferimento.valore), stroke: '#1b1c1d', 'stroke-width': 1 }));
    // l'etichetta del riferimento sta a sinistra, sopra la linea: a destra ci sono le etichette finali delle serie (difetto D19)
    if (opz.riferimento.testo) s.append(G.testo(m.l + 4, Y(opz.riferimento.valore) - 5, opz.riferimento.testo, { fill: '#1b1c1d', 'font-size': 11 }));
  }
  if (opz.marcatore) {
    const i = opz.x.findIndex(d => d > opz.marcatore.x);
    if (i > 0) {
      const xm = (X(i - 1) + X(i)) / 2;
      s.append(G.el('line', { x1: xm, x2: xm, y1: m.t, y2: H - m.b, stroke: '#b4b7b9', 'stroke-width': 1, 'stroke-dasharray': '3 3' }));
      s.append(G.testo(xm + 5, m.t + 9, opz.marcatore.testo, { fill: '#55595c', 'font-size': 11 }));
    }
  }
  const fine = [];
  for (const se of opz.serie) {
    let d = '';
    se.valori.forEach((v, i) => { if (v != null) d += (d && se.valori[i - 1] != null ? 'L' : 'M') + X(i).toFixed(1) + ',' + Y(v).toFixed(1); });
    if (se.area) {
      const idx = se.valori.map((v, i) => v != null ? i : null).filter(i => i != null);
      s.append(G.el('path', { d: d + `L${X(idx[idx.length - 1])},${Y(y0)}L${X(idx[0])},${Y(y0)}Z`, fill: se.colore, opacity: .1 }));
    }
    s.append(G.el('path', { d, fill: 'none', stroke: se.colore, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round',
                            'stroke-dasharray': se.tratteggio ? '5 4' : null }));
    const ul = se.valori.map((v, i) => [v, i]).filter(p => p[0] != null).pop();
    if (ul) {
      s.append(G.el('circle', { cx: X(ul[1]), cy: Y(ul[0]), r: 4, fill: se.colore, stroke: '#fff', 'stroke-width': 2 }));
      fine.push({ y: Y(ul[0]), x: X(ul[1]), t: (opz.formato || G.compatto)(ul[0]), colore: se.colore });
    }
  }
  // etichette finali: se due valori sono vicini, la seconda etichetta scende quanto basta per non sovrapporsi (difetto D19)
  fine.sort((a, b) => a.y - b.y);
  for (let i = 1; i < fine.length; i++) if (fine[i].y - fine[i - 1].y < 14) fine[i].y = fine[i - 1].y + 14;
  for (const f of fine) s.append(G.testo(f.x + 8, f.y + 4, f.t, { fill: f.colore, 'font-weight': 600 }));
  // linea guida verticale e suggerimento
  const guida = G.el('line', { y1: m.t, y2: H - m.b, stroke: '#1b1c1d', 'stroke-width': 1, opacity: 0 });
  const pallini = opz.serie.map(se => G.el('circle', { r: 4, fill: se.colore, stroke: '#fff', 'stroke-width': 2, opacity: 0 }));
  s.append(guida, ...pallini);
  const area = G.el('rect', { x: m.l, y: m.t, width: W - m.l - m.r, height: H - m.t - m.b, fill: 'transparent' });
  area.addEventListener('mousemove', ev => {
    const r = s.getBoundingClientRect(), px = (ev.clientX - r.left) * W / r.width;
    const i = Math.max(0, Math.min(n - 1, Math.round((px - m.l) / ((W - m.l - m.r) / Math.max(1, n - 1)))));
    guida.setAttribute('x1', X(i)); guida.setAttribute('x2', X(i)); guida.setAttribute('opacity', .35);
    opz.serie.forEach((se, k) => {
      const v = se.valori[i];
      pallini[k].setAttribute('opacity', v == null ? 0 : 1);
      if (v != null) { pallini[k].setAttribute('cx', X(i)); pallini[k].setAttribute('cy', Y(v)); }
    });
    G.tip.mostra(ev, `<b>${G.data(opz.x[i])}</b>` + opz.serie.map(se => se.valori[i] == null ? '' :
      `<div class="riga"><i style="background:${se.colore}"></i>${se.nome}: <b>${(opz.formato || G.compatto)(se.valori[i])}</b></div>`).join(''));
  });
  area.addEventListener('mouseleave', () => { G.tip.nascondi(); guida.setAttribute('opacity', 0); pallini.forEach(p => p.setAttribute('opacity', 0)); });
  s.append(area);
  el.append(s);
};

/* ---------------------------------------------------------------- barre orizzontali con riferimento
   opz: { voci:[{etichetta, valore, colore, dettaglio}], formato, riferimento:{valore,testo}, max } */
G.barre = (el, opz) => {
  el.innerHTML = '';
  const { W, s } = G.svg(el);
  const rh = 26, m = { l: opz.margineSx || 150, r: 58, t: opz.riferimento ? 16 : 4, b: 6 };
  const H = m.t + m.b + rh * opz.voci.length;
  s.setAttribute('viewBox', `0 0 ${W} ${H}`);
  const max = opz.max || Math.max(...opz.voci.map(v => v.valore || 0), opz.riferimento?.valore || 0) * 1.08 || 1;
  const X = v => m.l + (v / max) * (W - m.l - m.r);
  opz.voci.forEach((v, i) => {
    const y = m.t + i * rh, h = Math.min(14, rh - 10);
    s.append(G.testo(m.l - 8, y + rh / 2 + 4, v.etichetta, { 'text-anchor': 'end', fill: '#1b1c1d', 'font-size': 12 }));
    const g = G.el('g');
    const x1 = X(Math.max(0, v.valore || 0));
    const rr = Math.min(4, (x1 - m.l) / 2);
    if (x1 - m.l > 0.5)
      g.append(G.el('path', { d: `M${m.l},${y + (rh - h) / 2}H${x1 - rr}Q${x1},${y + (rh - h) / 2} ${x1},${y + (rh - h) / 2 + rr}V${y + (rh + h) / 2 - rr}Q${x1},${y + (rh + h) / 2} ${x1 - rr},${y + (rh + h) / 2}H${m.l}Z`, fill: v.colore }));
    g.append(G.testo(x1 + 6, y + rh / 2 + 4, (opz.formato || G.num)(v.valore), { fill: '#1b1c1d', 'font-weight': 500 }));
    const area = G.el('rect', { x: 0, y, width: W, height: rh, fill: 'transparent' });
    area.addEventListener('mousemove', ev => { G.tip.mostra(ev, `<b>${v.etichetta}</b><div>${v.dettaglio || (opz.formato || G.num)(v.valore)}</div>`); g.style.opacity = .78; });
    area.addEventListener('mouseleave', () => { G.tip.nascondi(); g.style.opacity = 1; });
    s.append(g, area);
  });
  s.append(G.el('line', { x1: m.l, x2: m.l, y1: m.t - 2, y2: H - m.b, stroke: '#b4b7b9', 'stroke-width': 1 }));
  if (opz.riferimento) {
    const xr = X(opz.riferimento.valore);
    s.append(G.el('line', { x1: xr, x2: xr, y1: m.t - 4, y2: H - m.b, stroke: '#1b1c1d', 'stroke-width': 1, 'stroke-dasharray': '3 2' }));
    s.append(G.testo(xr, m.t - 6, opz.riferimento.testo, { 'text-anchor': 'middle', fill: '#1b1c1d', 'font-size': 11 }));
  }
  el.append(s);
};

/* ---------------------------------------------------------------- barra segmentata (un intero diviso in parti) */
G.segmenti = (el, parti, formato = G.num) => {
  el.innerHTML = '';
  const tot = parti.reduce((a, p) => a + p.valore, 0) || 1;
  const { W, s } = G.svg(el);
  const H = 28;
  s.setAttribute('viewBox', `0 0 ${W} ${H + 4}`);
  let x = 0;
  for (const p of parti) {
    if (!p.valore) continue;
    const w = p.valore / tot * W - 2;
    const r = G.el('rect', { x, y: 2, width: Math.max(1, w), height: H, rx: 4, fill: p.colore });
    r.addEventListener('mousemove', ev => G.tip.mostra(ev, `<b>${p.nome}</b><div>${formato(p.valore)}, ${G.pct(p.valore / tot, 1)}</div>`));
    r.addEventListener('mouseleave', () => G.tip.nascondi());
    s.append(r);
    const et = G.pct(p.valore / tot, 0);
    if (w > et.length * 7.5 + 12) s.append(G.testo(x + 8, H / 2 + 6, et, { fill: p.chiaro ? '#1b1c1d' : '#fff', 'font-weight': 600, 'font-size': 12, 'pointer-events': 'none' }));
    x += w + 2;
  }
  el.append(s);
  G.legenda(el, parti.map(p => ({ nome: p.nome, colore: p.colore })));
};

window.G = G;
