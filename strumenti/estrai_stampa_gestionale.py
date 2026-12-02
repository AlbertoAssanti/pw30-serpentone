"""Estrae i movimenti dalla stampa PDF del gestionale (Impresus, "riepilogo movimenti" di un cantiere).
La stampa è una tabella in cui la descrizione sconfina nelle colonne vicine: le righe si ricostruiscono
seguendo l'ordine in cui i caratteri sono scritti nel PDF (ogni movimento è un blocco contiguo) e la
posizione verticale dei campi rispetto alla data. Uso: python estrai_stampa_gestionale.py stampa.pdf uscita.json"""
import json, re, sys
import pdfplumber

def testo(chs):
    chs = sorted(chs, key=lambda c: c['x0']); s = ''; px = None
    for c in chs:
        if px is not None and c['x0'] - px > 1.5: s += ' '
        s += c['text']; px = c['x1']
    return re.sub(r'\s+', ' ', s).strip()

def estrai(pdf_path):
    recs = []
    with pdfplumber.open(pdf_path) as pdf:
        for pi, p in enumerate(pdf.pages):
            ch = [c for c in p.chars if 70 < c['top'] < 565]           # senza intestazione e piè di pagina
            runs, cur = [], []
            for c in ch:                                                  # tratti continui nell'ordine del flusso
                if cur and (round(c['top'], 1) != round(cur[-1]['top'], 1) or c['x0'] < cur[-1]['x1'] - 0.5
                            or c['x0'] - cur[-1]['x1'] > 3):
                    runs.append(cur); cur = []
                cur.append(c)
            if cur: runs.append(cur)
            fixed = []                                                    # data attaccata alla descrizione
            for r in runs:
                t = ''.join(c['text'] for c in r)
                if len(r) > 10 and re.search(r'\d\d/\d\d/\d{4}$', t) and 76 < r[-10]['x0'] < 90 and r[0]['x0'] < 76:
                    fixed += [r[:-10], r[-10:]]
                else:
                    fixed.append(r)
            runs = fixed
            di = [i for i, r in enumerate(runs)
                  if 76 < r[0]['x0'] < 90 and re.fullmatch(r'\d\d/\d\d/\d{4}', ''.join(c['text'] for c in r))]
            segs = [(di[k - 1] + 1 if k else 0, i) for k, i in enumerate(di)]
            for k, (a, i) in enumerate(segs):
                T = runs[i][0]['top']
                lead = 0
                while lead < i - a and runs[a + lead][0]['x0'] < 140: lead += 1   # coda del movimento precedente
                body = runs[a + lead:i]
                flds = [c for r in body if r[0]['x0'] >= 140 for c in r]
                F = lambda dt, x0, x1: testo([c for c in flds if abs(c['top'] - (T + dt)) < 0.6 and x0 <= c['x0'] < x1])
                rec = dict(pagina=pi + 1, top=round(T, 1), data=''.join(c['text'] for c in runs[i]),
                           cod_risorsa=F(0, 140, 245), cod_carico=F(0, 245, 300), cod_scarico=F(0, 300, 370),
                           des_risorsa=F(14.1, 140, 245), des_carico=F(14.1, 245, 300), des_scarico=F(14.1, 300, 370),
                           um=F(14.1, 370, 430), qt=F(14.1, 430, 520), prezzo=F(14.1, 520, 640), totale=F(14.1, 640, 842),
                           tipo_risorsa=F(28.3, 140, 245), tipo_carico=F(28.3, 245, 300), tipo_scarico=F(28.3, 300, 370),
                           descrizione=re.sub(r'\s+', ' ', ''.join(''.join(c['text'] for c in r) for r in body if r[0]['x0'] < 76)).strip())
                fine = len(runs)
                if k + 1 < len(segs):
                    fine = segs[k + 1][0]
                    while fine < segs[k + 1][1] and runs[fine][0]['x0'] < 140 and runs[fine][0]['top'] > T: fine += 1
                coda = [c for r in runs[i + 1:fine] for c in r]
                rec['tipo_doc'] = testo([c for c in coda if abs(c['top'] - (T + 14.1)) < 0.6])
                rec['nr_doc'] = testo([c for c in coda if abs(c['top'] - (T + 35.5)) < 0.8])
                recs.append(rec)
    return recs

if __name__ == '__main__':
    recs = estrai(sys.argv[1])
    n = lambda s: float(s.replace('´', ''))
    assert all(abs(n(r['qt']) * n(r['prezzo']) - n(r['totale'])) < 0.011 for r in recs), 'quantità × prezzo ≠ importo'
    json.dump(recs, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print(len(recs), 'movimenti, totale', round(sum(n(r['totale']) for r in recs), 2))
