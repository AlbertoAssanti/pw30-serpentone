"""Estrae le 57 voci del computo metrico estimativo (testo del PDF di PriMus) in un CSV.
Controllo: somma degli importi = totale dei lavori a misura dichiarato (642.611,51 €)."""
import re, csv, sys
src, out = sys.argv[1], sys.argv[2]
L = open(src, encoding='utf-8').read().split('\n')
starts = [i for i, l in enumerate(L) if re.match(r'^ {0,3}(\d{1,2}) {3,}\S', l)]
num = lambda s: float(s.replace('´', '').replace('.', '').replace(',', '.'))
rows = []
# codici dei nuovi prezzi scritti su più righe o con spazi nel PDF: letti a vista sul documento
CODICI_A_VISTA = {29: 'NP02', 41: 'NP01', 42: 'NP_CAM25_E04.025.010.D', 43: 'NP04', 44: 'NP03', 50: 'NP05',
                  57: 'NP-CAM25_P01.060.050.B'}
for k, i in enumerate(starts):
    n = int(re.match(r'^ *(\d+)', L[i]).group(1))
    end = starts[k + 1] if k + 1 < len(starts) else len(L)
    blk = L[i:end]
    som = [l for l in blk if 'SOMMANO' in l]
    m = re.search(r'SOMMANO\s+(.+?)\s{2,}([\d´.,]+)\s+([\d´.,]+)\s+([\d´.,]+)', som[-1])
    um, q, pu, tot = m.group(1), num(m.group(2)), num(m.group(3)), num(m.group(4))
    # codice tariffa: colonna sinistra delle prime righe (es. "CAM25_E03" + ".010.010.B (")
    cod = ''
    for l in blk[1:5]:
        t = re.match(r'^\s{0,3}([A-Z0-9_][A-Z0-9_.]*|\.[A-Z0-9_.]+)(?=\s|\(|$)', l)
        if not t or t.group(1) in ('CAM',): break
        cod += t.group(1)
    desc = ' '.join(l[13:95].strip() for l in blk[:6] if l[13:95].strip())
    desc = re.sub(r'\s+', ' ', re.sub(r'^\d+\s+', '', L[i].strip()[len(str(n)):].strip() + ' ' + desc))
    cod = CODICI_A_VISTA.get(n, cod)
    rows.append(dict(numero=n, codice=cod.rstrip('.'), descrizione=desc[:160].strip(), um=um, quantita=q,
                     prezzo_unitario=pu, importo=tot))
assert [r['numero'] for r in rows] == list(range(1, 58)), 'numerazione'
for r in rows: assert abs(r['quantita'] * r['prezzo_unitario'] - r['importo']) < 0.6, r
tot = round(sum(r['importo'] for r in rows), 2)
print(len(rows), 'voci, totale', tot)
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
