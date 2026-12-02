"""D3 – Diagramma dei casi d'uso (UML)."""
from kit import *

W, H = 640, 552
d = Disegno(W, H, "D3 – Casi d'uso")
d.text(14, 25, "Casi d'uso", 14, 700, INK)

# confine del sistema
SX, SY, SW, SH = 150, 40, 476, 464
d.rect(SX, SY, SW, SH, fill='#f3f3f1', stroke=INK, sw=1.6, rx=0)
d.text(SX + 12, SY + 18, 'Piattaforma di monitoraggio del Serpentone', 10.5, 700, INK)

UCW, UCH = 186, 36


def caso(cx, cy, cod, testo, w=UCW, h=UCH, accento=False):
    d.ellipse(cx, cy, w / 2, h / 2, fill=PAPER, stroke=BRICK if accento else INK, sw=2.2 if accento else 1.4)
    righe = testo if isinstance(testo, list) else [testo]
    n = len(righe)
    y0 = cy - (n - 1) * 5.6 + 3.6
    d.text(cx, y0 - 0.5 - (6 if n == 1 else 6), cod, 7.6, 700, BRICK, 'middle', spacing=0.5) if False else None
    for i, r in enumerate(righe):
        if i == 0 and ' · ' in r:                      # codice in grassetto, nome normale, sulla stessa riga
            c, s = r.split(' · ', 1)
            wc, ws = larghezza(c, 9.6, 700), larghezza(s, 9.6)
            x0 = cx - (wc + 5 + ws) / 2
            d.text(x0, y0, c, 9.6, 700, BRICK if accento else INK)
            d.text(x0 + wc + 5, y0, s, 9.6, 400, INK)
        else:
            d.text(cx, y0 + i * 11.2, r, 9.6, 400, INK, 'middle')
    return (cx, cy, w / 2, h / 2)


def attore(cx, cy, nome):
    # omino stilizzato: cy = centro della testa
    d.circle(cx, cy, 6.5, fill=PAPER, stroke=INK, sw=0.9)
    d.line(cx, cy + 6.5, cx, cy + 24, stroke=INK, sw=0.9)
    d.line(cx - 11, cy + 13, cx + 11, cy + 13, stroke=INK, sw=0.9)
    d.line(cx, cy + 24, cx - 9, cy + 37, stroke=INK, sw=0.9)
    d.line(cx, cy + 24, cx + 9, cy + 37, stroke=INK, sw=0.9)
    for i, r in enumerate(nome):
        d.text(cx, cy + 50 + i * 11, r, 9.6, 500, INK, 'middle')
    return (cx, cy + 14)


def bordo(u, verso_x, verso_y):
    """punto sul bordo dell'ellisse u nella direzione (verso_x, verso_y)."""
    import math
    cx, cy, a, b = u
    t = math.atan2(verso_y * a, verso_x * b)
    return (cx + a * math.cos(t), cy + b * math.sin(t))


def associazione(att, u):
    # si collega all'estremo sinistro dell'ellisse: le linee non attraversano gli altri casi d'uso
    d.line(att[0] + 13, att[1], u[0] - u[2], u[1], stroke=INK, sw=1.1)


def dipendenza(da, a, etichetta, t=0.5, dy=-4):
    p1 = bordo(da, a[0] - da[0], a[1] - da[1])
    p2 = bordo(a, da[0] - a[0], da[1] - a[1])
    d.line(p1[0], p1[1], p2[0], p2[1], stroke=INK, sw=1.0, dash='4 3', end='aperta')
    mx, my = p1[0] + (p2[0] - p1[0]) * t, p1[1] + (p2[1] - p1[1]) * t
    d.etichetta_su_linea(mx, my + dy, etichetta, 8.3, GREY)


CX1 = 262
uc1 = caso(CX1, 94, 'UC1', ['UC1 · Registrare il', 'rapportino giornaliero'])
uc3 = caso(CX1, 152, 'UC3', ['UC3 · Importare i costi', 'dal gestionale (CSV)'])
uc4 = caso(CX1, 210, 'UC4', ['UC4 · Registrare SAL', 'e formulari rifiuti'])
uc8 = caso(CX1, 268, 'UC8', ['UC8 · Generare lo', 'scenario simulato'])
uc6 = caso(CX1, 342, 'UC6', 'UC6 · Gestire le anomalie')
uc7 = caso(CX1, 400, 'UC7', ['UC7 · Modificare', 'parametri e soglie'])
uc5 = caso(CX1, 458, 'UC5', ['UC5 · Consultare la', 'dashboard e filtrare'])
uc2 = caso(520, 94, 'UC2', ['UC2 · Segnalare un evento', 'di sicurezza'], w=176)
uc9 = caso(520, 210, 'UC9', ['UC9 · Calcolare e', 'storicizzare i KPI', 'e le anomalie'], w=168, h=50, accento=True)

a_cc = attore(70, 76, ['Capocantiere'])
a_uf = attore(70, 280, ['Ufficio', 'gestionale'])
a_di = attore(70, 430, ['Direzione'])

associazione(a_cc, uc1)
for u in (uc3, uc4, uc8, uc6, uc7, uc5):
    associazione(a_uf, u)
associazione(a_di, uc5)

dipendenza(uc2, uc1, '«extend»', 0.5, -4)
for u, t in ((uc1, 0.52), (uc3, 0.5), (uc4, 0.5), (uc8, 0.5)):
    dipendenza(u, uc9, '«include»', t, -3 if u is not uc4 else -4)

# note
nx, ny = 412, 312
d.rect(nx, ny, 200, 82, fill=PAPER, stroke=INK, sw=1.0)
d.path(f'M{nx + 188},{ny} L{nx + 200},{ny + 12}', stroke=INK, sw=1.0)
note = ['UC9 non ha un attore. Lo esegue il', 'sistema ogni volta che entrano dati', 'nuovi (rapportino, costi, SAL,',
        'formulari, scenario simulato).', 'UC2 si apre dal rapportino solo', 'quando c’è un evento.']
for i, r in enumerate(note):
    d.text(nx + 8, ny + 14 + i * 11.2, r, 8.6, 400, GREY)
d.line(nx + 100, ny, uc9[0], uc9[1] + uc9[3], stroke=INK, sw=0.8, dash='2 2')

d.text(SX + 12, SY + SH - 9, 'Il gestionale aziendale non dialoga con la piattaforma: l’ufficio ne esporta i costi in un file CSV (UC3).', 8.4, 400, GREY)
d.piede('D3', "Casi d'uso")
d.salva('../D3_casi_uso')
