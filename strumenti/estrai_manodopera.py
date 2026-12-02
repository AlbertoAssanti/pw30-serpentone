"""Associa a ogni voce del computo la quota di manodopera della "Stima d'incidenza della manodopera".
La stima ha 50 righe perché raggruppa le voci con lo stesso prezzo: l'associazione si fa per prezzo unitario
e somma delle quantità; la percentuale di incidenza vale per tutte le voci del gruppo."""
import re, csv, sys, itertools
stima_txt, computo_csv, out = sys.argv[1:4]
num = lambda s: float(s.replace('´', '').replace('.', '').replace(',', '.'))
T = open(stima_txt, encoding='utf-8').read()
T = T[:T.index('Parziale LAVORI A MISURA')]          # solo la parte sulla manodopera
N = r'(\d[\d´.]*,\d+)'
righe = [tuple(num(x) for x in m.groups()[1:]) for m in re.finditer(
    r'SOMMANO\s+(.+?)\s{2,}' + r'\s+'.join([N] * 5), T)]
# righe senza manodopera (importo 0,00 e nessuna percentuale): incidenza nulla
zero = [tuple(num(x) for x in m.groups()[1:]) + (0.0,) for m in re.finditer(
    r'SOMMANO\s+(.+?)\s{2,}' + r'\s+'.join([N] * 3) + r'\s+(0,00)[ \t]*$', T, flags=re.M)]
lav = righe + zero
C = list(csv.DictReader(open(computo_csv, encoding='utf-8')))
for c in C: c['quantita'] = float(c['quantita']); c['prezzo_unitario'] = float(c['prezzo_unitario'])
assegnata = {}
for q, p, tot, mo, pct in lav:
    cand = [c for c in C if abs(c['prezzo_unitario'] - p) < 0.005 and int(c['numero']) not in assegnata]
    trovato = None
    for k in range(1, len(cand) + 1):
        for comb in itertools.combinations(cand, k):
            if abs(sum(c['quantita'] for c in comb) - q) < 0.02: trovato = comb; break
        if trovato: break
    if not trovato: print('NON ASSOCIATA', q, p, tot); continue
    for c in trovato: assegnata[int(c['numero'])] = pct / 100
print(len(lav), 'righe nella stima;', len(assegnata), 'voci associate su', len(C))
mancano = [c['numero'] for c in C if int(c['numero']) not in assegnata]
print('voci senza incidenza:', mancano)
mo_tot = 0
for c in C:
    f = assegnata.get(int(c['numero']))
    c['incidenza_manodopera'] = '' if f is None else round(f, 5)
    c['manodopera_unitaria'] = '' if f is None else round(c['prezzo_unitario'] * f, 4)
    if f is not None: mo_tot += c['quantita'] * c['prezzo_unitario'] * f
print('manodopera totale ricostruita', round(mo_tot, 2), '(documento: 165.123,40)')
with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(C[0])); w.writeheader(); w.writerows(C)
