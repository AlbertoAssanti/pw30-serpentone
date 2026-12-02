"""D1 – Architettura del sistema disegnata come una mappa schematica delle linee dei dati.

Grammatica delle mappe dei trasporti (Beck, 1933; Vignelli, 1972): ogni percorso dei dati è una linea con il suo colore,
i componenti sono fermate, i componenti attraversati da più linee sono interscambi; tratti solo a 0°, 45° e 90°.
Le quattro zone sono le unità del modello di Von Neumann.
"""
import os
os.environ.setdefault('STILE', 'linee')
from kit import *

W, H = 640, 500
d = Disegno(W, H, 'D1 – Architettura del sistema')

LW = 4.6                                   # spessore delle linee
L = {   # colore e nome delle linee
    'rap': ('#1f6fb2', 'Linea 1', 'Rapportino'),
    'rea': ('#5b8a1f', 'Linea 2', 'Dati reali'),
    'pro': ('#c98a00', 'Linea 3', 'Proiezione'),
    'kpi': ('#b5432f', 'Linea 4', 'Ricalcolo (circolare)'),
    'con': ('#7a3f96', 'Linea 5', 'Consultazione'),
}


def linea(pts, k, dash=None):
    col = L[k][0] if k in L else k
    p = ' '.join(f'{x:.1f},{y:.1f}' for x, y in pts)
    da = f' stroke-dasharray="{dash}"' if dash else ''
    d.add(f'<polyline points="{p}" fill="none" stroke="{col}" stroke-width="{LW}" stroke-linecap="round" '
          f'stroke-linejoin="round"{da}/>')


def fermata(x, y, k, verso):
    """tacca della fermata, sporgente dal lato del nome (verso = (dx, dy))."""
    col = L[k][0]
    dx, dy = verso
    d.add(f'<line x1="{x:.1f}" y1="{y:.1f}" x2="{x + dx * 6:.1f}" y2="{y + dy * 6:.1f}" stroke="{col}" '
          f'stroke-width="{LW}" stroke-linecap="butt"/>')


def capolinea(x, y, k, orizzontale=True):
    col = L[k][0]
    if orizzontale:
        d.add(f'<line x1="{x:.1f}" y1="{y - 6:.1f}" x2="{x:.1f}" y2="{y + 6:.1f}" stroke="{col}" stroke-width="{LW}"/>')
    else:
        d.add(f'<line x1="{x - 6:.1f}" y1="{y:.1f}" x2="{x + 6:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="{LW}"/>')


def interscambio(x, y, w, h):
    r = min(w, h) / 2
    d.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r:.1f}" fill="#ffffff" '
          f'stroke="{INK}" stroke-width="2.4"/>')


def nome(x, y, titolo, righe=(), anchor='start', size=10.2):
    d.text(x, y, titolo, size, 700, INK, anchor)
    for i, r in enumerate(righe):
        d.text(x, y + 11 + i * 10.2, r, 8.6, 400, GREY, anchor)


# ------------------------------------------------------------------ zone (unità di Von Neumann)
ZONE = [  # x, y, w, h, nome, sottotitolo, tinta
    (14, 50, 178, 362, 'Ingresso', '', '#f1f3f5'),
    (198, 50, 262, 186, 'Elaborazione', 'server Flask', '#f6f3ec'),
    (198, 242, 262, 170, 'Memoria', '', '#eef3ee'),
    (466, 50, 160, 362, 'Uscita', 'browser', '#f4eff5'),
]
for x, y, w, h, n, s, c in ZONE:
    d.rect(x, y, w, h, fill=c, stroke='none', sw=0)
    d.text(x + 9, y + 18, n, 13, 700, INK)
    if s:
        d.text(x + 9 + larghezza(n, 13, 700) + 6, y + 18, s, 8.4, 400, GREY, italic=True)

d.text(14, 26, 'Le linee dei dati', 16, 700, INK)


# ------------------------------------------------------------------ coordinate principali
XS = 36                       # capolinea a sinistra
YR, YT, YI, YG = 128, 206, 322, 388
API = (276, YR - 11, 52, 22)      # interscambio API (x, y, w, h)
DB = (268, 316, 96, 26)       # interscambio database
x1, x5, x4 = 290, 312, 344    # verticali: linea 1 (scende), linea 5 (sale), ritorno della linea 4
XK = 424                      # verticale della linea 4 (andata)
XD = 492                      # verticale della linea 5 nella zona di uscita

# Linea 1 – rapportino: modulo → API (controlli) → database
linea([(XS, YR), (x1, YR), (x1, DB[1] + 4)], 'rap')
# Telematica (linea in costruzione) → API
linea([(XS, YT), (246, YT), (276, YT - 30), (276, API[1] + 14)], '#9a9da0', dash='6 5')
# Linea 2 – dati reali: importatore → database
linea([(XS, YI), (DB[0] + 4, YI)], 'rea')
# Linea 3 – proiezione: generatore → database
linea([(XS, YG), (220, YG), (272, YG - 52), (DB[0] + 4, YG - 52)], 'pro')
# Linea 4 – ricalcolo circolare: database → KPI e semafori → anomalie → storico nel database
linea([(DB[0] + DB[2] - 4, 329), (XK, 329), (XK, 184), (XK - 20, 164), (x4 + 20, 164), (x4, 184), (x4, DB[1] + 4)], 'kpi')
# Linea 5 – consultazione: database → API → dashboard → schede
YS = [YR + 54, YR + 94, YR + 134, YR + 174]
linea([(x5, DB[1] + 4), (x5, YR), (XD, YR), (XD, YS[-1])], 'con')

# capolinea e fermate
capolinea(XS, YR, 'rap'); capolinea(XS, YI, 'rea'); capolinea(XS, YG, 'pro')
d.add(f'<line x1="{XS}" y1="{YT - 6}" x2="{XS}" y2="{YT + 6}" stroke="#9a9da0" stroke-width="{LW}"/>')
fermata(XK, 214, 'kpi', (-1, 0))
fermata(390, 164, 'kpi', (0, -1))
for y in YS[:-1]:
    fermata(XD, y, 'con', (1, 0))
capolinea(XD, YS[-1], 'con', orizzontale=False)
interscambio(XD - 9, YR - 9, 18, 18)               # dashboard: interscambio puntiforme (fine del tratto orizzontale)
interscambio(*API)
interscambio(*DB)

# ------------------------------------------------------------------ nomi delle fermate
nome(XS - 4, YR - 26, 'Rapportino digitale', ['dal telefono del capocantiere'])
nome(XS - 4, YT - 26, 'Telematica dei mezzi', ['kit Industria 4.0 e satellitari'])
nome(XS - 4, YI - 26, 'Importatore dati reali', ['computo, costi, SAL, formulari, DDT'])
nome(XS - 4, YG - 26, 'Generatore dati simulati', ['proiezione, seme fisso'])

d.text(API[0] + API[2] / 2, API[1] + 15.5, 'API REST', 9.6, 700, INK, 'middle')
d.text(API[0] + API[2] + 8, API[1] - 4, '18 servizi, HTTP e JSON', 8.6, 400, GREY)
d.text(266, YR + 34, 'verifica i dati', 8.4, 400, GREY, 'end', italic=True)
d.text(266, YR + 44, 'prima di salvarli', 8.4, 400, GREY, 'end', italic=True)

d.text(DB[0] + DB[2] / 2, DB[1] + 17, 'Database SQLite', 9.6, 700, INK, 'middle')
d.text(DB[0] + DB[2] / 2 + 22, DB[1] + DB[3] + 13, '20 tabelle: anagrafiche, rilevazioni,', 8.6, 400, GREY, 'middle')
d.text(DB[0] + DB[2] / 2 + 22, DB[1] + DB[3] + 23.5, 'economia e ambiente, risultati', 8.6, 400, GREY, 'middle')

d.text(XK - 10, 210, 'Calcolo dei', 9.4, 700, INK, 'end')
d.text(XK - 10, 220.5, 'KPI e semafori', 9.4, 700, INK, 'end')
d.text(XK - 10, 231, '15 indicatori', 8.4, 400, GREY, 'end')
d.text(390, 150, 'Rilevazione anomalie', 9.4, 700, INK, 'middle')
d.text((x4 + XK) / 2, 282, 'salva lo storico', 8.4, 400, GREY, 'middle', italic=True)
d.text((x4 + XK) / 2, 292, 'e le anomalie', 8.4, 400, GREY, 'middle', italic=True)

nome(XD - 10, YR - 24, 'Dashboard web', [], size=10.2)
d.text(XD + 14, YR + 3.5, 'grafici, filtri, semafori', 8.4, 400, GREY)
d.text(XD + 14, YR + 4, '', 8, 400, GREY)
for y, (t1, t2) in zip(YS, [('Produzione e mezzi', 'KPI 1–8'), ('Commessa', 'KPI 9–11'),
                            ('Sostenibilità e persone', 'KPI 12–15'), ('Anomalie e rapportino', 'schede 4 e 5')]):
    d.text(XD + 12, y + 3.4, t1, 9.4, 700, INK)
    d.text(XD + 12, y + 13.6, t2, 8.4, 400, GREY)

# protocolli sulle linee
d.text(150, YR - 5, 'POST', 8.4, 400, L['rap'][0], 'middle', italic=True)
d.text(400, YR - 5, 'GET, JSON', 8.4, 400, L['con'][0], 'middle', italic=True)

# ------------------------------------------------------------------ legenda delle linee
ly = 432
x = 14
for k in ['rap', 'rea', 'pro', 'kpi', 'con']:
    col, num, nm = L[k]
    d.add(f'<line x1="{x}" y1="{ly}" x2="{x + 22}" y2="{ly}" stroke="{col}" stroke-width="{LW}" stroke-linecap="round"/>')
    d.text(x + 28, ly - 1.5, num, 8.4, 700, INK)
    d.text(x + 28, ly + 8.5, nm, 8.4, 400, GREY)
    x += 28 + max(larghezza(num, 8.4, 700), larghezza(nm, 8.4)) + 16
ly2 = 456
d.add(f'<line x1="14" y1="{ly2}" x2="36" y2="{ly2}" stroke="#9a9da0" stroke-width="{LW}" stroke-dasharray="6 5" stroke-linecap="round"/>')
d.text(42, ly2 + 3, 'in costruzione, non ancora nel prototipo', 8.4, 400, GREY)
interscambio(300, ly2 - 7, 22, 14)
d.text(328, ly2 + 3, 'interscambio, dove passano più linee', 8.4, 400, GREY)

d.piede('D1', 'Architettura del sistema')
d.salva('../D1_architettura')
