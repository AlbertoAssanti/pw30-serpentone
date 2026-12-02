/* Dashboard PW 30: legge le API REST e disegna KPI, semafori e andamenti. */
const S = { al: null, giorni: '', mezzo: '', voce: '', scheda: 'produzione', cantiere: null };
const C = { s1: '#1f6fb2', s2: '#b5432f', s3: '#c98a00', s4: '#7a3f96', s5: '#5b8a1f', s6: '#d0558f',
            reale: '#1f6fb2', simulato: '#a9c6e3', grigio: '#8f8f8a' };
const CAT = [['manodopera', 'Manodopera', C.s1], ['mezzi', 'Mezzi', C.s2], ['materiali', 'Materiali', C.s3],
             ['subappalto', 'Subappalto', C.s4], ['logistica_insulare', 'Logistica insulare', C.s5], ['altro', 'Noleggi e altro', C.s6]];
const $ = id => document.getElementById(id);
const api = async (u, opz) => { const r = await fetch(u, opz); const j = await r.json(); if (!r.ok) throw new Error(j.errore || r.status); return j; };
const qs = o => new URLSearchParams(Object.entries(o).filter(([, v]) => v !== '' && v != null)).toString();
const SEM = { verde: 'nella soglia', giallo: 'da tenere d\'occhio', rosso: 'fuori soglia', 'n.d.': 'senza soglia' };
const stato = (s, testo = SEM[s] || '') => `<span class="stato ${s === 'n.d.' ? 'nd' : s}" title="${testo}"><i></i>${testo}</span>`;
const pillFonte = f => `<span class="pill ${f === 'simulato' ? 'sim' : ''}">${f}</span>`;

function periodo() {
  const a = S.al, rip = S.cantiere.ripresa;
  if (!S.giorni) return { da: rip, a };
  const d = new Date(a); d.setDate(d.getDate() - (+S.giorni - 1));
  const da = d.toISOString().slice(0, 10);
  return { da: da < rip ? rip : da, a };
}

function tessera(id, o) {
  $(id).classList.remove('sem-verde', 'sem-giallo', 'sem-rosso', 'sem-nd');
  if (o.semaforo) $(id).classList.add('sem-' + (o.semaforo === 'n.d.' ? 'nd' : o.semaforo));
  $(id).innerHTML = `${o.kpi ? `<span class="kpi-codice">${o.kpi}</span>` : ''}${o.semaforo ? stato(o.semaforo, o.testoSemaforo) : ''}
    <div class="valore ${o.eroe ? 'eroe' : ''}">${o.valore}</div><span class="etichetta">${o.etichetta}</span><div class="nota">${o.nota || ''}</div>`;
}

/* ================================================================ PRODUZIONE E MEZZI */
async function produzioneEMezzi() {
  const p = periodo();
  const [pr, mz] = await Promise.all([api('/api/kpi/produzione?' + qs({ ...p, voce: S.voce })), api('/api/kpi/mezzi?' + qs({ ...p, mezzo: S.mezzo }))]);
  tessera('t-k01', { kpi: 'KPI 1', etichetta: 'Valore prodotto nel periodo', valore: G.euro(pr.valore_prodotto), semaforo: pr.k01.semaforo,
    nota: `pianificato ${G.euro(pr.valore_pianificato)}, ${G.pct(pr.k01.valore)} del piano` });
  const o = mz.k04;
  tessera('t-k04', { kpi: 'KPI 4', etichetta: 'Efficienza della squadra (OEE)', valore: o ? G.pct(o.valore) : '–', semaforo: o?.semaforo,
    nota: o ? `disponibilità ${G.pct(o.disponibilita)}, prestazione ${G.pct(o.prestazione)}, qualità ${G.pct(o.qualita, 1)}` : '' });
  tessera('t-k05', { kpi: 'KPI 5', etichetta: 'Costo stimato dei fermi', valore: G.euro(mz.k05.totale), semaforo: mz.k05.semaforo,
    nota: `${G.pct(mz.k05.quota_costi, 1)} dei costi diretti del periodo` });
  tessera('t-k06', { kpi: 'KPI 6, 7', etichetta: 'Gasolio consumato', valore: G.num(mz.k06.litri) + ' l',
    nota: `${G.num(mz.k06.litri_per_1000, 1)} l ogni 1.000 € prodotti, ${G.num(mz.k06.co2_kg / 1000, 1)} t di CO₂, rilavorazioni ${G.pct(pr.k07.valore, 1)}` });
  // produzione giornaliera: reale e simulata
  const giorni = pr.k01.giorni;
  const valori = {}; giorni.forEach(g => valori[g.data] = { [g.fonte]: g.valore });
  G.colonne($('g-produzione'), { categorie: giorni.map(g => g.data), valori, altezza: 240,
    serie: [{ chiave: 'reale', nome: 'Giornate reali (rapportini)', colore: C.reale }, { chiave: 'simulato', nome: 'Proiezione (scenario)', colore: C.simulato }],
    etichettaX: G.dataBreve, etichettaTip: G.data,
    marcatore: S.cantiere.ultimo_reale >= p.da && S.cantiere.ultimo_reale < p.a ? { dopo: S.cantiere.ultimo_reale, testo: 'fine dei dati reali, poi proiezione' } : null });
  // fermi
  const cf = mz.k05.causali;
  $('fermi-sotto').textContent = cf.length ? `${G.num(cf.reduce((a, c) => a + c.ore, 0))} ore di fermo, ${cf.reduce((a, c) => a + c.eventi, 0)} eventi` : '';
  if (cf.length) G.barre($('g-fermi'), { margineSx: 128, formato: v => G.euro(v),
    voci: cf.map(c => ({ etichetta: c.descrizione.replace('Interferenza con la stagione turistica', 'Stagione turistica').replace('Attesa di disposizioni o di contabilità', 'Attesa di disposizioni').replace('Collegamento marittimo sospeso', 'Traghetto sospeso').replace('Maltempo o allerta meteo', 'Maltempo').replace('Manutenzione programmata', 'Manutenzione').replace('Mancanza dell\'operatore', 'Manca l\'operatore'),
      valore: c.costo, colore: c.ambito === 'cantiere' ? C.s1 : C.s2, dettaglio: `${G.num(c.ore)} ore, ${c.eventi} eventi, fermo di ${c.ambito}` })) });
  else $('g-fermi').innerHTML = '<div class="vuoto">Nessun fermo nel periodo</div>';
  // voci
  const v = pr.k02;
  $('tab-voci').innerHTML = v.length ? `<table><thead><tr><th>Voce</th><th>Descrizione</th><th class="n">Quantità</th><th class="n">Ore-uomo</th>
    <th class="n">Produttività</th><th style="width:170px">Indice (1 = standard)</th><th class="n">Costo unitario</th><th class="n">Prezzo di contratto</th><th class="n" title="costo unitario rispetto al prezzo di contratto">Scostamento</th></tr></thead><tbody>
    ${v.map(r => {
      const sc = r.costo_unitario && r.prezzo_netto ? r.costo_unitario / r.prezzo_netto - 1 : null;
      const w = Math.min(100, (r.indice || 0) / 2.2 * 100), col = r.semaforo === 'verde' ? '#2e7d45' : r.semaforo === 'giallo' ? '#b07a00' : '#b3261e';
      return `<tr><td>${r.voce > 100 ? 'V' + (r.voce - 100) : r.voce}${r.origine === 'variante' ? ' <span class="pill sim" title="voce di variante con prezzo stimato dall\'autore">variante, prezzo stimato</span>' : ''}</td>
        <td title="${r.descrizione}">${r.descrizione.slice(0, 62)}${r.descrizione.length > 62 ? '…' : ''}</td>
        <td class="n">${r.um === 'a corpo' && r.quantita <= 1 ? G.pct(r.quantita) + ' del corpo' : G.num(r.quantita, r.quantita < 10 ? 2 : 0) + ' ' + r.um}</td><td class="n">${G.num(r.ore_uomo)}</td>
        <td class="n">${r.um === 'a corpo' ? '–' : G.num(r.produttivita, 2) + ' ' + r.um + '/h'}</td>
        <td><div class="barretta" title="indice ${G.num(r.indice, 2)}"><b style="width:${w}%;background:${col}"></b><span class="rif" style="left:${100 / 2.2}%"></span></div>
            <small>${G.num(r.indice, 2)}, ${SEM[r.semaforo]}</small></td>
        <td class="n">${G.euro(r.costo_unitario, 2)}</td><td class="n">${G.euro(r.prezzo_netto, 2)}</td>
        <td class="n" style="color:${sc > 0 ? '#b3261e' : '#2e7d45'}">${sc == null ? '–' : (sc > 0 ? '+' : '') + G.pct(sc)}</td></tr>`;
    }).join('')}</tbody></table>
    <p class="sotto" style="margin-top:8px">Costo unitario = manodopera al costo orario della qualifica + quota dei mezzi del giorno + materiali collegati alla voce. Scostamento positivo: la voce costa più di quanto viene pagata. È la base dati per le offerte di gara.</p>`
    : '<div class="vuoto">Nessuna lavorazione della squadra Coget nel periodo</div>';
  // mezzi
  $('tab-mezzi').innerHTML = `<table><thead><tr><th>Mezzo</th><th class="n">Ore lavoro / disponibili</th><th style="width:150px">Saturazione</th>
    <th class="n">Consumo l/h</th><th class="n">Riferimento</th><th class="n">Costo orario</th><th class="n">Costo nel periodo</th><th>Fonte del costo</th></tr></thead><tbody>
    ${mz.mezzi.map(m => `<tr><td><b>${m.descrizione}</b><br><small style="color:#55595c">${m.tipo}${m.telematica ? ', telematica già installata' : ''}</small></td>
      <td class="n">${G.num(m.ore_lavoro)} / ${G.num(m.ore_disponibili)}</td>
      <td><div class="barretta"><b style="width:${(m.saturazione || 0) * 100}%;background:${C.s1}"></b><span class="rif" style="left:70%"></span></div>
        <small>${G.pct(m.saturazione)}${m.semaforo_saturazione === 'n.d.' ? ', mezzo di servizio' : ', ' + SEM[m.semaforo_saturazione]}</small></td>
      <td class="n">${G.num(m.consumo_orario, 1)}${m.scostamento_consumo > .15 ? ' <span style="color:#b3261e">▲</span>' : ''}</td><td class="n">${G.num(m.consumo_scheda, 1)}</td>
      <td class="n">${G.euro(m.k11_costo_orario, 2)}/h</td><td class="n">${G.euro(m.k11_costo_periodo)}</td>
      <td><small style="color:#55595c">${m.fonte_costo.replace(/\s*\(.*\)$/, '')}</small></td></tr>`).join('')}
    </tbody></table>`;
  $('k11-sintesi').textContent = mz.k11.ogni_100 ? `${G.euro(mz.k11.costo)} nel periodo, ${G.num(mz.k11.ogni_100, 1)} € ogni 100 € prodotti` : '';
}

/* ================================================================ COMMESSA */
async function commessa() {
  const [k, pv, ev, ac, spi, cpi] = await Promise.all([api('/api/kpi/commessa?al=' + S.al),
    ...['K09_PV', 'K09_EV', 'K09_AC', 'K09_SPI', 'K09_CPI'].map(n => api('/api/kpi/andamento?' + qs({ kpi: n, al: S.al })))]);
  const e = k.k09, f = k.k10;
  tessera('t-spi', { kpi: 'KPI 9', etichetta: 'Indice di tempo (SPI)', valore: G.num(e.spi, 2), eroe: true, semaforo: e.semaforo_spi,
    nota: `avanzamento ${G.pct(e.avanzamento, 1)} dei lavori residui, indice di costo (CPI) ${G.num(e.cpi, 2)}` });
  tessera('t-margine', { kpi: 'KPI 9', etichetta: 'Margine di contribuzione dalla ripresa', valore: G.euro(e.margine), semaforo: e.semaforo_cpi,
    testoSemaforo: e.in_avvio ? 'in avvio' : undefined,
    nota: `${G.pct(e.margine_pct, 1)} del valore prodotto (${G.euro(e.ev)}), costi effettivi ${G.euro(e.ac)}`
        + (e.in_avvio ? '. Sotto il 20% di avanzamento il costo non si giudica ancora: pesano impianto e prime forniture' : '') });
  // previsione dei costi: EAC = AC + (BAC − EV) / CPI; non si dà finché il CPI non è stabile (sotto il 20% di avanzamento)
  tessera('t-finire', { kpi: 'KPI 10', etichetta: 'Margine stimato a fine lavori', valore: f.margine_finale == null ? '–' : G.euro(f.margine_finale),
    semaforo: f.semaforo_costo, testoSemaforo: e.in_avvio ? 'in avvio' : undefined,
    nota: e.in_avvio ? 'la previsione si dà dal 20% di avanzamento, quando l\'indice di costo diventa stabile'
                     : `se il margine resta al ${G.pct(f.margine_finale_pct, 1)} del valore prodotto anche sui lavori residui: costo stimato a finire ${G.euro(f.costo_a_finire)}, di cui ${G.euro(f.costo_residuo)} ancora da spendere` });
  tessera('t-fine', { kpi: 'KPI 10', etichetta: 'Fine dei lavori stimata', valore: f.fine_stimata ? dataLunga(f.fine_stimata) : '–', semaforo: f.semaforo,
    nota: f.ritardo_giorni ? `${f.ritardo_giorni} giorni oltre il termine del ${dataLunga(f.fine_contrattuale)}, rischio penale ${G.euro(f.penale)} se non recuperato${f.in_stagione ? ', in stagione balneare' : ''}`
                          : `${giorni(f.fine_stimata, f.fine_contrattuale)} giorni prima del termine del ${dataLunga(f.fine_contrattuale)}, nessuna penale` });
  lineaTempo($('g-tempo'), k);
  scalinata($('g-scala'), k.attivita);
  // lo storico è settimanale (venerdì): si aggiunge il punto della data di analisi, così le serie arrivano fino a quel giorno (D20)
  if (pv.length && pv[pv.length - 1].data < S.al)
    [[pv, e.pv], [ev, e.ev], [ac, e.ac], [spi, e.spi], [cpi, e.cpi]].forEach(([serie, v]) => serie.push({ data: S.al, valore: v }));
  const x = pv.map(r => r.data);
  const mk = S.cantiere.ultimo_reale < S.al ? { x: S.cantiere.ultimo_reale, testo: 'fine dei dati reali, poi proiezione' } : null;
  G.linee($('g-ev'), { x, formato: v => G.euro(v), formatoAsse: G.compatto, altezza: 260, marcatore: mk, serie: [
    { nome: 'Valore pianificato (PV)', colore: C.grigio, valori: pv.map(r => r.valore), tratteggio: true },
    { nome: 'Valore prodotto (EV)', colore: C.s1, valori: ev.map(r => r.valore), area: true },
    { nome: 'Costi effettivi (AC)', colore: C.s2, valori: ac.map(r => r.valore) }] });
  G.linee($('g-indici'), { x, formato: v => G.num(v, 2), formatoAsse: v => G.num(v, 1), altezza: 260, min: 0, marcatore: mk,
    riferimento: { valore: 1, testo: '' },          // il valore 1 è già sull'asse: nessuna etichetta che si sovrapponga (D19)
    serie: [{ nome: 'SPI (tempi)', colore: C.s1, valori: spi.map(r => r.valore) }, { nome: 'CPI (costi)', colore: C.s3, valori: cpi.map(r => r.valore) }] });
  // costi per mese
  const mesi = [...new Set(k.k08.map(r => r.mese))];
  const valori = {};
  k.k08.forEach(r => { const c = ['noleggi', 'altro'].includes(r.categoria) ? 'altro' : r.categoria; (valori[r.mese] ??= {})[c] = (valori[r.mese][c] || 0) + r.importo; });
  const nomeMese = m => ['gen','feb','mar','apr','mag','giu','lug','ago','set','ott','nov','dic'][+m.slice(5) - 1] + ' ' + m.slice(2, 4);
  G.colonne($('g-costi'), { categorie: mesi, valori, altezza: 250, etichettaX: nomeMese, serie: CAT.map(([k, n, c]) => ({ chiave: k, nome: n, colore: c })) });
  $('tab-costi').innerHTML = `<table><thead><tr><th>Mese</th>${CAT.map(c => `<th class="n">${c[1]}</th>`).join('')}<th class="n">Totale</th></tr></thead><tbody>
    ${mesi.map(m => `<tr><td>${nomeMese(m)}</td>${CAT.map(c => `<td class="n">${G.euro(valori[m][c[0]] || 0)}</td>`).join('')}
    <td class="n"><b>${G.euro(Object.values(valori[m]).reduce((a, b) => a + b, 0))}</b></td></tr>`).join('')}</tbody></table>`;
}

/* ================================================================ LINEA DEL TEMPO E SCALINATA (scheda Commessa)
   Grafica "tavola di progetto": la linea del tempo è disegnata come una quota, la scalinata richiama la scala del Serpentone. */
const dataLunga = s => { const [a, m, g] = s.split('-'); return `${g}/${m}/${a}`; };
const giorni = (a, b) => Math.round((new Date(b) - new Date(a)) / 864e5);
const TUFO = '#c98a00';
const NOMI_ATT = { 1: 'Installazione', 2: 'Demolizioni', 3: 'Scavi', 4: 'Sottoservizi', 5: 'Impianti', 6: 'Vasca di monte', 7: 'Ripristini',
  8: 'Pulizia del canale', 9: 'Soletta del canale', 10: 'Finiture', 11: 'Opere in ferro', 12: 'Scogli', 13: 'Smobilizzo', 14: 'Variante' };

function lineaTempo(el, k) {
  el.innerHTML = '';
  const c = S.cantiere, f = k.k10, W = Math.max(600, el.clientWidth || 1200), H = 132, y = 62, l = 8, r = 8;
  const tardi = (f.fine_stimata || c.fine) > c.fine;          // con la fine oltre il termine serve più spazio per la sua etichetta
  const fineScala = new Date(Math.max(new Date(c.fine), new Date(f.fine_stimata || c.fine)) + (tardi ? 45 : 25) * 864e5);
  const t0 = new Date(c.ripresa), X = d => l + (new Date(d) - t0) / (fineScala - t0) * (W - l - r);
  const s = G.el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': 'Linea del tempo della commessa' });
  const defs = G.el('defs'), pat = G.el('pattern', { id: 'trama', width: 6, height: 6, patternUnits: 'userSpaceOnUse', patternTransform: 'rotate(45)' });
  pat.append(G.el('line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: G.PETROLIO, 'stroke-width': 1.4 })); defs.append(pat); s.append(defs);
  // stagione balneare: il termine e l'eventuale ritardo cadono qui (KPI 10)
  for (const anno of [t0.getFullYear(), t0.getFullYear() + 1]) {
    const a = X(`${anno}-06-01`), b = Math.min(X(`${anno}-09-30`), W - r);
    if (b > l && a < W - r) {
      s.append(G.el('rect', { x: Math.max(l, a), y: y - 44, width: b - Math.max(l, a), height: 54, fill: '#c98a00', opacity: .10 }));
      s.append(G.testo(b - 4, y - 32, 'stagione balneare', { 'font-size': 10.5, fill: '#8a5f00', 'text-anchor': 'end' }));
    }
  }
  for (let d = new Date(t0.getFullYear(), t0.getMonth() + 1, 1); d < fineScala; d.setMonth(d.getMonth() + 1)) {
    const x = X(d), m = d.getMonth();
    s.append(G.el('line', { x1: x, x2: x, y1: y - 12, y2: y + 6, stroke: '#d4d4cf' }));
    s.append(G.testo(x + 3, y - 16, ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic'][m] + (m === 0 ? ' ' + String(d.getFullYear()).slice(2) : ''), { 'font-size': 11 }));
  }
  const reale = S.al < c.ultimo_reale ? S.al : c.ultimo_reale;
  s.append(G.el('rect', { x: X(c.ripresa), y: y - 7, width: X(reale) - X(c.ripresa), height: 12, fill: G.PETROLIO }));
  if (S.al > c.ultimo_reale)
    s.append(G.el('rect', { x: X(c.ultimo_reale), y: y - 7, width: X(S.al) - X(c.ultimo_reale), height: 12, fill: 'url(#trama)', stroke: G.PETROLIO, 'stroke-width': 1 }));
  if (f.fine_stimata && f.fine_stimata > S.al) {
    s.append(G.el('line', { x1: X(S.al), x2: X(f.fine_stimata), y1: y - 1, y2: y - 1, stroke: G.PETROLIO, 'stroke-width': 1.5 }));
  }
  const xa = X(S.al);
  s.append(G.el('line', { x1: xa, x2: xa, y1: y - 40, y2: y + 10, stroke: G.MATTONE, 'stroke-width': 2 }));
  s.append(G.testo(xa + 5, y - 32, 'data di analisi ' + G.data(S.al), { fill: G.MATTONE, 'font-weight': 600, 'font-size': 11.5 }));
  s.append(G.testo(X(c.ripresa), y + 22, 'ripresa ' + G.data(c.ripresa), { 'font-size': 11 }));
  if (f.fine_stimata) {
    // quota tra fine stimata e termine del contratto, come in un disegno tecnico
    const xf = X(f.fine_stimata), xt = X(c.fine), prima = xf <= xt, yq = y + 34;
    for (const x of [xf, xt]) s.append(G.el('line', { x1: x, x2: x, y1: y - 8, y2: yq + 6, stroke: G.INCHIOSTRO, 'stroke-width': 1 }));
    if (Math.abs(xt - xf) > 1) {
      s.append(G.el('line', { x1: Math.min(xf, xt), x2: Math.max(xf, xt), y1: yq, y2: yq, stroke: G.INCHIOSTRO }));
      for (const [x, dir] of [[Math.min(xf, xt), 1], [Math.max(xf, xt), -1]]) s.append(G.el('path', { d: `M${x},${yq}l${7 * dir},-3.5v7z`, fill: G.INCHIOSTRO }));
    }
    const n = Math.abs(giorni(f.fine_stimata, c.fine));
    const testo = n === 0 ? 'fine stimata al termine' : `${n} giorni ${prima ? 'prima del termine' : 'oltre il termine'}`;
    s.append(G.testo((xf + xt) / 2, yq + 17, testo, { 'text-anchor': 'middle', 'font-weight': 600, 'font-size': 12, fill: prima ? G.INCHIOSTRO : '#b3261e' }));
    s.append(G.testo(prima ? xf - 5 : xf + 5, y + 22, 'fine stimata ' + G.data(f.fine_stimata), { 'text-anchor': prima ? 'end' : 'start', 'font-size': 11 }));
    s.append(G.testo(prima ? xt + 5 : xt - 5, y + 22, 'termine ' + G.data(c.fine), { 'text-anchor': prima ? 'start' : 'end', 'font-size': 11 }));
  }
  el.append(s);
  G.legenda(el, [{ nome: 'giornate reali', colore: G.PETROLIO }, { nome: 'proiezione', colore: G.PETROLIO, tipo: 'trama' },
                 { nome: 'stima della fine (indice dei tempi)', colore: G.PETROLIO, tipo: 'linea' }, { nome: 'data di analisi', colore: G.MATTONE, tipo: 'tacca' }]);
}

function scalinata(el, att) {
  el.innerHTML = '';
  if (!att || !att.length) { el.innerHTML = '<div class="vuoto">Nessuna attività</div>'; return; }
  const W = Math.max(600, el.clientWidth || 1200), H = 250, base = H - 40, alto = 18, n = att.length, passo = (base - alto) / n;
  const tot = att.reduce((a, x) => a + x.peso, 0), minimo = 34, spazio = W - 4 - n * 3;
  const extra = att.reduce((a, x) => a + Math.max(0, minimo - x.peso / tot * spazio), 0);
  const larg = att.map(x => Math.max(minimo, x.peso / tot * (spazio - extra)));
  const s = G.el('svg', { viewBox: `0 0 ${W} ${H}`, role: 'img', 'aria-label': "Avanzamento per attività del cronoprogramma" });
  const strette = [];
  let x = 2;
  att.forEach((a, i) => {
    const w = larg[i], yt = base - (i + 1) * passo, h = base - yt, nome = NOMI_ATT[a.numero] || a.descrizione;
    const g = G.el('g');
    g.append(G.el('rect', { x, y: yt, width: w, height: h, fill: '#e6e6e1' }));
    const indietro = a.eseguito < a.previsto - 0.02;                // gradino indietro sul programma: colore tufo
    if (a.eseguito > 0) g.append(G.el('rect', { x, y: yt, width: w * a.eseguito, height: h, fill: indietro ? TUFO : G.PETROLIO }));
    g.append(G.el('rect', { x, y: yt - 1.5, width: w, height: 3, fill: G.INCHIOSTRO }));        // la pedata del gradino
    if (a.previsto > 0) g.append(G.el('rect', { x: x + w * a.previsto - 1.5, y: yt - 7, width: 3, height: h + 7, fill: G.MATTONE }));
    const pct = G.pct(a.eseguito);
    if (w >= 92) {
      g.append(G.testo(x + 3, base + 15, nome.length * 6.3 > w ? nome.slice(0, Math.floor(w / 6.3) - 1) + '…' : nome, { fill: G.INCHIOSTRO, 'font-size': 11.5 }));
      g.append(G.testo(x + 3, base + 29, `${pct} (prev. ${G.pct(a.previsto)})`, { 'font-size': 11 }));
    } else {
      g.append(G.testo(x + w / 2, base + 15, String(a.numero), { 'text-anchor': 'middle', fill: G.INCHIOSTRO, 'font-size': 11.5, 'font-weight': 600 }));
      strette.push(`${a.numero} ${nome} ${pct}`);
    }
    const area = G.el('rect', { x, y: yt - 8, width: w, height: base - yt + 40, fill: 'transparent' });
    area.addEventListener('mousemove', ev => G.tip.mostra(ev, `<b>${a.numero}. ${a.descrizione}</b><div>eseguito ${G.pct(a.eseguito, 1)}, previsto dal programma ${G.pct(a.previsto, 1)}</div><div>peso sui lavori residui ${G.euro(a.peso)}</div>`));
    area.addEventListener('mouseleave', () => G.tip.nascondi());
    s.append(g, area);
    x += w + 3;
  });
  s.append(G.el('line', { x1: 0, x2: W, y1: base + 1, y2: base + 1, stroke: G.INCHIOSTRO, 'stroke-width': 1 }));
  el.append(s);
  G.legenda(el, [{ nome: 'eseguito, in linea o in anticipo', colore: G.PETROLIO }, { nome: 'eseguito, indietro sul programma', colore: TUFO },
                 { nome: 'da eseguire', colore: '#e6e6e1' }, { nome: 'previsto dal programma alla data di analisi', colore: G.MATTONE, tipo: 'tacca' }]);
  if (strette.length) el.insertAdjacentHTML('beforeend', `<p class="nota-scala">Gradini stretti (numero dell'attività): ${strette.join(', ')}.</p>`);
}

function cartiglio() {
  const k = S.cantiere;
  const scenario = !k.proiezione ? 'solo dati reali' : k.scenario === 'stress' ? 'sfavorevole (ipotetico)' : 'centrale';
  $('cartiglio').innerHTML = [['Commessa', k.codice], ['Data di analisi', dataLunga(S.al), 'analisi'], ['Scenario', scenario],
    ['Dati reali', `dal ${G.data(k.ripresa)} al ${G.data(k.ultimo_reale)}`],
    [`Dopo il ${G.data(k.ultimo_reale)}`, k.proiezione ? '<span class="proiezione">proiezione</span>' : 'nessuna proiezione'],
    ['Termine contrattuale', dataLunga(k.fine)]].map(([t, v, cl]) => `<div${cl ? ` class="${cl}"` : ''}><small>${t}</small><b>${v}</b></div>`).join('');
}

/* ================================================================ SOSTENIBILITÀ, PERSONE E DATI */
async function sostenibilita() {
  const p = periodo();
  const [k, coe, mmc] = await Promise.all([api('/api/kpi/sostenibilita?' + qs(p)),
    api('/api/kpi/andamento?' + qs({ kpi: 'K14_SICUREZZA', al: S.al })), api('/api/kpi/andamento?' + qs({ kpi: 'K15_MMC', al: S.al }))]);
  tessera('t-k12', { kpi: 'KPI 12', etichetta: 'Rifiuti avviati a recupero', valore: G.pct(k.k12.valore, 1), semaforo: k.k12.semaforo, nota: 'obiettivo dei Criteri Ambientali Minimi: almeno 70%' });
  tessera('t-k13', { kpi: 'KPI 13', etichetta: 'Incidenza dei costi insulari', valore: G.pct(k.k13.valore, 1), semaforo: 'n.d.',
    nota: `${G.euro(k.k13.importo)} di traghetti, alloggi e mobilità sull'isola` });
  tessera('t-k14', { kpi: 'KPI 14', etichetta: 'Giornate senza infortuni', valore: G.pct(k.k14.valore), semaforo: k.k14.semaforo,
    nota: `${k.k14.giornate} giornate lavorate, ${k.k14.quasi_incidenti} quasi incidenti segnalati (ISO 45001)` });
  tessera('t-k15', { kpi: 'KPI 15', etichetta: 'Movimentazione manuale dei carichi', valore: G.pct(k.k15.valore), semaforo: k.k15.semaforo,
    nota: `${G.num(k.k15.ore_mmc)} ore su ${G.num(k.k15.ore_presenti)} ore presenti (D.Lgs. 81/2008, Titolo VI)` });
  const nr = k.k12.per_codice.filter(r => r.eer !== '17 05 04');
  const rec = nr.reduce((a, r) => a + r.recupero, 0), tot = nr.reduce((a, r) => a + r.t, 0);
  G.segmenti($('g-rifiuti'), [{ nome: 'Avviati a recupero', valore: rec, colore: C.s3 }, { nome: 'Avviati a smaltimento', valore: tot - rec, colore: C.s2 }], v => G.num(v, 1) + ' t');
  const NOMI = { '17 09 04': 'misti da costruzione e demolizione', '17 04 05': 'ferro e acciaio', '17 05 04': 'terre e rocce', '17 03 02': 'miscele bituminose' };
  $('tab-rifiuti').innerHTML = `<table style="margin-top:8px"><thead><tr><th>Codice EER</th><th class="n">Formulari</th><th class="n">Tonnellate</th><th class="n">A recupero</th></tr></thead><tbody>
    ${k.k12.per_codice.map(r => `<tr><td>${r.eer} <small style="color:#55595c">${NOMI[r.eer] || ''}</small></td><td class="n">${r.formulari}</td>
    <td class="n">${G.num(r.t, 1)}</td><td class="n">${G.pct(r.recupero / r.t)}</td></tr>`).join('')}</tbody></table>`;
  G.linee($('g-persone'), { x: coe.map(r => r.data), formato: v => G.pct(v, 1), formatoAsse: v => G.pct(v), min: 0, altezza: 250,
    serie: [{ nome: 'Giornate senza infortuni', colore: C.s3, valori: coe.map(r => r.valore) },
            { nome: 'Quota di movimentazione manuale (cumulata)', colore: C.s2, valori: mmc.map(r => r.valore) }] });
  $('tab-eventi').innerHTML = k.eventi_sicurezza.length ? `<table><thead><tr><th>Data</th><th>Tipo</th><th>Descrizione</th></tr></thead><tbody>
    ${k.eventi_sicurezza.map(e => `<tr><td>${G.data(e.data)}</td><td>${e.tipo.replace('_', ' ')}</td><td>${e.descrizione}</td></tr>`).join('')}</tbody></table>`
    : '<div class="vuoto">Nessun evento nel periodo</div>';
}

/* ================================================================ ANOMALIE */
const TIPI = { guasto: 'Guasto', sicurezza: 'Sicurezza', kpi_rosso: 'KPI in rosso', consumo_fuori_soglia: 'Consumo fuori soglia',
               rapportino_mancante: 'Rapportino mancante', manutenzione_in_scadenza: 'Manutenzione in scadenza' };
async function anomalie() {
  const a = await api('/api/anomalie?' + qs({ stato: 'aperta', al: S.al }));
  $('n-anomalie').textContent = `(${a.length})`;
  if (S.scheda !== 'anomalie') return;
  $('tab-anomalie').innerHTML = a.length ? `<table><thead><tr><th>Data</th><th>Tipo</th><th>Riferimento</th><th>Descrizione</th><th>Gravità</th><th></th></tr></thead><tbody>
    ${a.map(r => `<tr><td>${G.data(r.data)}</td><td>${TIPI[r.tipo]}</td><td>${(r.riferimento || '').replace(/^(mezzo|kpi|voce)=/, '')}</td><td>${r.descrizione}</td>
      <td>${r.gravita}</td><td><button class="azione" data-chiudi="${r.id}">Chiudi</button></td></tr>`).join('')}</tbody></table>`
    : '<div class="vuoto">Nessuna anomalia aperta</div>';
  $('tab-anomalie').querySelectorAll('[data-chiudi]').forEach(b => b.onclick = async () => {
    await api('/api/anomalie/' + b.dataset.chiudi, { method: 'PATCH' }); anomalie();
  });
}

/* ================================================================ NUOVO RAPPORTINO (UC1)
   Pensato per il telefono del capocantiere: righe aggiungibili (più lavorazioni e mezzi nello stesso giorno, come il 23-24/11),
   unità di misura della voce accanto alla quantità, controllo delle ore attribuite, giornata persa con causale (13, 16, 17/11). */
function modulo(voci, mezzi) {
  const op = S.cantiere.operai, cau = S.cantiere.causali;
  const vociCoget = voci.filter(v => v.esecutore === 'coget');
  const um = Object.fromEntries(voci.map(v => [v.numero, v.unita_misura]));
  const optV = vociCoget.map(v => `<option value="${v.numero}">${v.numero > 100 ? 'V' + (v.numero - 100) : v.numero}. ${v.descrizione.slice(0, 46)}</option>`).join('');
  const optM = mezzi.map(m => `<option value="${m.codice}">${m.descrizione}</option>`).join('');
  const optC = cau.map(c => `<option value="${c.codice}" data-ambito="${c.ambito}">${c.descrizione}</option>`).join('');
  const giornoDopo = d => { const x = new Date(d + 'T12:00:00'); x.setDate(x.getDate() + 1); return x.toISOString().slice(0, 10); };
  const via = `<button type="button" class="togli" aria-label="Togli la riga">×</button>`;
  const RIGHE = {
    lav: () => `<div class="riga-mod" data-tipo="lav"><label class="largo">Voce di computo <select name="v" required><option value="">scegli…</option>${optV}</select></label>
      <label>Quantità <span class="con-unita"><input type="number" inputmode="decimal" step="0.01" min="0" name="q" required><em class="unita">–</em></span></label>
      <label>Ore-uomo <input type="number" inputmode="decimal" step="0.5" min="0" name="h" required></label>${via}</div>`,
    mez: () => `<div class="riga-mod" data-tipo="mez"><label class="largo">Mezzo <select name="m" required><option value="">scegli…</option>${optM}</select></label>
      <label>Ore di lavoro <input type="number" inputmode="decimal" step="0.5" min="0" max="8" name="ml" required></label>
      <label>Litri riforniti <input type="number" inputmode="decimal" step="0.1" min="0" name="mc" value="0"></label>${via}</div>`,
    fer: () => `<div class="riga-mod" data-tipo="fer"><label class="largo">Causale <select name="fc" required><option value="">scegli…</option>${optC}</select></label>
      <label>Ore <input type="number" inputmode="decimal" step="0.5" min="0.5" max="8" name="fo" required></label>
      <label class="solo-mezzo" hidden>Mezzo fermo <select name="fm"><option value="">scegli…</option>${optM}</select></label>${via}</div>`,
  };
  $('modulo').innerHTML = `
    <fieldset><legend>Giornata</legend><div class="campi">
      <label>Data <input type="date" name="data" required value="${giornoDopo(S.cantiere.ultimo_rapportino)}"></label>
      <label>Meteo <select name="meteo"><option>sereno</option><option>nuvoloso</option><option>pioggia</option><option>maltempo</option></select></label>
      <label class="spunta largo"><input type="checkbox" name="persa"> Giornata persa: la squadra non ha lavorato</label>
      <label class="largo solo-persa" hidden>Causale della giornata persa <select name="pc">${cau.filter(c => c.ambito === 'cantiere').map(c => `<option value="${c.codice}">${c.descrizione}</option>`).join('')}</select></label>
    </div></fieldset>
    <div class="parte-lavoro">
    <fieldset><legend>Squadra presente</legend>
      <div class="barra-mod"><button type="button" class="azione" data-tutti="8">Tutti presenti 8 h</button><button type="button" class="azione" data-tutti="0">Azzera</button></div>
      <div class="squadra">${op.map(o => `<label><span><b>${o.codice}</b> <small>${o.qualifica}</small></span><input type="number" inputmode="decimal" min="0" max="12" step="0.5" name="op:${o.codice}" placeholder="ore"></label>`).join('')}</div>
    </fieldset>
    <fieldset><legend>Lavorazioni eseguite</legend><div class="righe" id="r-lav"></div>
      <button type="button" class="azione aggiungi" data-agg="lav">+ Aggiungi lavorazione</button>
      <p class="controllo" id="ctrl-ore"></p></fieldset>
    <fieldset><legend>Mezzi impiegati</legend><div class="righe" id="r-mez"></div>
      <button type="button" class="azione aggiungi" data-agg="mez">+ Aggiungi mezzo</button></fieldset>
    <fieldset><legend>Fermi parziali</legend><div class="righe" id="r-fer"></div>
      <button type="button" class="azione aggiungi" data-agg="fer">+ Aggiungi fermo</button></fieldset>
    <fieldset><legend>Sicurezza</legend><div class="campi">
      <label class="largo">Quasi incidente <input name="ev" placeholder="descrizione, senza nomi"></label></div></fieldset>
    </div>
    <fieldset><legend>Note</legend><div class="campi"><label class="largo">Note <input name="note" placeholder="facoltative"></label></div></fieldset>
    <div class="invio"><button class="azione primaria" type="submit">Registra il rapportino</button></div>`;
  const F = $('modulo');
  const aggiungi = t => { $('r-' + t).insertAdjacentHTML('beforeend', RIGHE[t]()); controlla(); };
  const tot = sel => [...F.querySelectorAll(sel)].reduce((s, i) => s + (+i.value || 0), 0);
  function controlla() {
    const pres = tot('.squadra input'), attr = tot('#r-lav input[name=h]');
    const c = $('ctrl-ore');
    c.textContent = `Ore attribuite alle lavorazioni: ${G.num(attr, 1)} su ${G.num(pres, 1)} ore di presenza` + (attr > pres + 0.01 ? ' – troppe ore' : '');
    c.className = 'controllo' + (attr > pres + 0.01 ? ' errore' : '');
  }
  F.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.agg) aggiungi(b.dataset.agg);
    if (b.classList.contains('togli')) { b.closest('.riga-mod').remove(); controlla(); }
    if (b.dataset.tutti !== undefined) { F.querySelectorAll('.squadra input').forEach(i => i.value = b.dataset.tutti === '0' ? '' : b.dataset.tutti); controlla(); }
  });
  F.addEventListener('input', controlla);
  F.addEventListener('change', e => {
    const t = e.target;
    if (t.name === 'v') t.closest('.riga-mod').querySelector('.unita').textContent = um[t.value] || '–';
    if (t.name === 'fc') { const r = t.closest('.riga-mod'), m = t.selectedOptions[0]?.dataset.ambito === 'mezzo';
      r.querySelector('.solo-mezzo').hidden = !m; r.querySelector('[name=fm]').required = m; }
    if (t.name === 'persa') {
      F.querySelector('.parte-lavoro').hidden = t.checked; F.querySelector('.solo-persa').hidden = !t.checked;
      F.querySelectorAll('.parte-lavoro [required]').forEach(i => i.disabled = t.checked);
    }
  });
  aggiungi('lav');
  F.onsubmit = async ev => {
    ev.preventDefault();
    $('esito').className = 'esito'; $('esito').textContent = 'Registrazione in corso…';
    const val = (r, n) => r.querySelector(`[name=${n}]`).value;
    const j = { data: val(F, 'data'), meteo: val(F, 'meteo'), note: val(F, 'note') || null, presenze: [], produzione: [], mezzi: [], fermi: [], eventi: [] };
    if (F.persa.checked) j.fermi.push({ causale: val(F, 'pc'), ore: 8, mezzo: null });
    else {
      F.querySelectorAll('.squadra input').forEach(i => { if (+i.value > 0) j.presenze.push({ operaio: i.name.slice(3), ore: +i.value }); });
      F.querySelectorAll('#r-lav .riga-mod').forEach(r => j.produzione.push({ voce: +val(r, 'v'), quantita: +val(r, 'q'), ore_uomo: +val(r, 'h') }));
      F.querySelectorAll('#r-mez .riga-mod').forEach(r => j.mezzi.push({ mezzo: val(r, 'm'), ore_disponibili: 8, ore_lavoro: +val(r, 'ml'), litri: +val(r, 'mc') || 0 }));
      F.querySelectorAll('#r-fer .riga-mod').forEach(r => j.fermi.push({ causale: val(r, 'fc'), ore: +val(r, 'fo'), mezzo: val(r, 'fm') || null }));
      if (val(F, 'ev')) j.eventi.push({ tipo: 'quasi_incidente', descrizione: val(F, 'ev') });
      if (!j.presenze.length) { $('esito').className = 'esito errore'; $('esito').textContent = 'Indica le ore della squadra, oppure segna la giornata come persa.'; return; }
    }
    try {
      const r = await api('/api/rapportini', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(j) });
      $('esito').className = 'esito ok';
      $('esito').innerHTML = `Rapportino del ${G.data(r.data)} registrato. KPI e costi ricalcolati.` +
        (r.anomalie.length ? `<br>Anomalie rilevate:<ul>${r.anomalie.map(a => `<li>${a.descrizione}${a.riferimento ? ` <small>(${a.riferimento.replace('mezzo=', '').replace('voce=', 'voce ')})</small>` : ''}</li>`).join('')}</ul>` : ' Nessuna anomalia.');
      S.cantiere.ultimo_rapportino = r.data; F.data.value = giornoDopo(r.data);
      anomalie();
    } catch (e) { $('esito').className = 'esito errore'; $('esito').textContent = 'Non registrato: ' + e.message; }
    $('esito').scrollIntoView({ behavior: 'smooth', block: 'center' });
  };
}

/* ================================================================ AVVIO E FILTRI */
const DISEGNA = { produzione: produzioneEMezzi, commessa, sostenibilita, anomalie, rapportino: async () => {} };
async function aggiorna() {
  $('badge-proiezione').hidden = !(S.al > S.cantiere.ultimo_reale);    // la data scelta è dopo i dati reali: si sta guardando la proiezione
  cartiglio();
  try { await DISEGNA[S.scheda](); anomalie(); }
  catch (e) { console.error(e); }
}

(async function avvio() {
  const [k, mezzi, voci] = await Promise.all([api('/api/cantiere'), api('/api/mezzi'), api('/api/voci')]);
  S.cantiere = k;
  const url = new URLSearchParams(location.search);
  S.al = url.get('al') || k.ultimo_reale;        // si apre sull'ultimo giorno reale; le date successive sono proiezione
  const fAl = $('f-al');
  fAl.min = k.ripresa; fAl.max = k.ultimo_rapportino; fAl.value = S.al;
  $('fonte-dati').innerHTML = !k.proiezione
    ? `<b>Solo dati reali</b>, fino al ${G.data(k.ultimo_reale)}: rapportini, presenze, costi del gestionale e della trasferta, documenti dei fornitori,
       formulari. Nessuna proiezione: i nuovi rapportini continuano dal giorno dopo.`
    : `<b>Dati reali</b> fino al ${G.data(k.ultimo_reale)}: rapportini, presenze, costi del gestionale e della trasferta,
    documenti dei fornitori, formulari. Dal giorno dopo: <b>proiezione</b> fino alla fine dei lavori, costruita su regole tarate sui dati reali.` +
    (k.scenario === 'stress' ? `<br><b class="stress">Scenario sfavorevole (ipotetico)</b>: inverno con il doppio delle giornate perse e rendimenti più bassi.`
                             : `<br>Scenario centrale: l'inverno a metà classifica tra dieci simulati.`);
  $('f-mezzo').innerHTML += mezzi.map(m => `<option value="${m.codice}">${m.descrizione}</option>`).join('');
  $('f-voce').innerHTML += voci.filter(v => v.esecutore === 'coget' && v.manodopera_unitaria > 0)
    .map(v => `<option value="${v.numero}">${v.numero > 100 ? 'V' + (v.numero - 100) : v.numero}. ${v.descrizione.slice(0, 40)}</option>`).join('');
  modulo(voci, mezzi);
  fAl.onchange = () => { if (fAl.value) { S.al = fAl.value; aggiorna(); } };
  $('f-mezzo').onchange = e => { S.mezzo = e.target.value; aggiorna(); };
  $('f-voce').onchange = e => { S.voce = e.target.value; aggiorna(); };
  $('f-periodo').querySelectorAll('button').forEach(b => b.onclick = () => {
    $('f-periodo').querySelectorAll('button').forEach(x => x.setAttribute('aria-pressed', x === b));
    S.giorni = b.dataset.giorni; aggiorna();
  });
  const apri = nome => {
    S.scheda = nome;
    document.querySelectorAll('nav button').forEach(x => x.setAttribute('aria-selected', x.dataset.scheda === nome));
    document.querySelectorAll('.scheda').forEach(s => s.hidden = s.id !== 's-' + nome);
    document.querySelector('.filtri').hidden = nome === 'rapportino';      // i filtri di analisi non servono per registrare
  };
  document.querySelectorAll('nav button').forEach(b => b.onclick = () => { apri(b.dataset.scheda); aggiorna(); });
  if (DISEGNA[url.get('scheda')]) apri(url.get('scheda'));
  let t; addEventListener('resize', () => { clearTimeout(t); t = setTimeout(aggiorna, 200); });
  aggiorna();
})();
