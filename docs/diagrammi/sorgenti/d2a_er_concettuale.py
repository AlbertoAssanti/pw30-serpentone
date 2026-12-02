"""D2a – Schema concettuale E-R (notazione: entità = rettangoli, associazioni = rombi, cardinalità (min,max))."""
import math, os
os.environ.setdefault('STILE', 'linee')
from kit import *
COL = {'anagrafiche': '#1f6fb2', 'rilevazioni': '#c98a00', 'economia': '#5b8a1f', 'risultati': '#b5432f'}

W, H = 960, 650
d = Disegno(W, H, 'D2a – Schema concettuale')
d.text(18, 30, 'Schema concettuale', 16, 700, INK)

EW, EH = 106, 32
ENT = {
    'CANTIERE': (300, 330), 'ATTIVITÀ': (300, 110), 'VOCE DI COMPUTO': (560, 110), 'RIFIUTO': (70, 110),
    'ANOMALIA': (70, 330), 'SOSPENSIONE': (70, 550), 'SAL': (300, 550), 'COSTO': (430, 550),
    'RAPPORTINO': (560, 330), 'OPERAIO': (880, 220), 'EVENTO DI SICUREZZA': (880, 110), 'MEZZO': (560, 550),
    'FERMO': (880, 550), 'CAUSALE DI FERMO': (880, 330), 'CONSEGNA DI MATERIALE': (70, 440),
}
GRUPPO = {'CANTIERE': 'anagrafiche', 'ATTIVITÀ': 'anagrafiche', 'VOCE DI COMPUTO': 'anagrafiche', 'OPERAIO': 'anagrafiche',
          'MEZZO': 'anagrafiche', 'CAUSALE DI FERMO': 'anagrafiche', 'RAPPORTINO': 'rilevazioni', 'FERMO': 'rilevazioni',
          'EVENTO DI SICUREZZA': 'rilevazioni', 'SOSPENSIONE': 'rilevazioni', 'SAL': 'economia', 'COSTO': 'economia',
          'RIFIUTO': 'economia', 'ANOMALIA': 'risultati',
          'CONSEGNA DI MATERIALE': 'economia'}
# associazione: (nome, centro, entità1, card1, entità2, card2, attributi, lato_attributi)
ASS = [
    ('PIANIFICA', (300, 220), 'CANTIERE', '(1,N)', 'ATTIVITÀ', '(1,1)', [], None),
    ('ARTICOLA', (430, 110), 'ATTIVITÀ', '(0,N)', 'VOCE DI COMPUTO', '(0,1)', [], None),
    ('COMPRENDE', (430, 220), 'CANTIERE', '(1,N)', 'VOCE DI COMPUTO', '(1,1)', [], None),
    ('PRODUCE', (185, 220), 'CANTIERE', '(0,N)', 'RIFIUTO', '(1,1)', [], None),
    ('GENERA', (185, 330), 'CANTIERE', '(0,N)', 'ANOMALIA', '(1,1)', [], None),
    ('SUBISCE', (185, 440), 'CANTIERE', '(0,N)', 'SOSPENSIONE', '(1,1)', [], None),
    ('RICEVE', (185, 383), 'CANTIERE', '(0,N)', 'CONSEGNA DI MATERIALE', '(1,1)', [], None),
    ('CONTABILIZZA', (300, 440), 'CANTIERE', '(0,N)', 'SAL', '(1,1)', [], None),
    ('SOSTIENE', (430, 440), 'CANTIERE', '(0,N)', 'COSTO', '(1,1)', [], None),
    ('REGISTRA', (430, 330), 'CANTIERE', '(0,N)', 'RAPPORTINO', '(1,1)', [], None),
    ('PRODUZIONE', (540, 220), 'RAPPORTINO', '(0,N)', 'VOCE DI COMPUTO', '(0,N)', ['quantità', 'quantità rilavorata', 'ore-uomo'], 'sx'),
    ('PRESENZA', (720, 220), 'RAPPORTINO', '(0,N)', 'OPERAIO', '(0,N)', ['ore'], 'su'),
    ('SEGNALA', (720, 110), 'RAPPORTINO', '(0,N)', 'EVENTO DI SICUREZZA', '(1,1)', [], None),
    ('UTILIZZO', (540, 440), 'RAPPORTINO', '(0,N)', 'MEZZO', '(0,N)', ['ore disponibili', 'ore di lavoro', 'litri'], 'dx'),
    ('RILEVA', (720, 440), 'RAPPORTINO', '(0,N)', 'FERMO', '(1,1)', [], None),
    ('CAUSA', (880, 440), 'CAUSALE DI FERMO', '(0,N)', 'FERMO', '(1,1)', [], None),
    ('RIGUARDA', (720, 556), 'MEZZO', '(0,N)', 'FERMO', '(0,1)', [], None),
]
# punti di attacco sulle entità (scostamento dal centro), per non far partire più linee dallo stesso punto
PORTA = {
    ('PRODUCE', 'CANTIERE'): (-34, -16), ('PIANIFICA', 'CANTIERE'): (0, -16), ('COMPRENDE', 'CANTIERE'): (34, -16),
    ('SUBISCE', 'CANTIERE'): (-18, 16), ('RICEVE', 'CANTIERE'): (-53, 10), ('RICEVE', 'CONSEGNA DI MATERIALE'): (40, -16), ('CONTABILIZZA', 'CANTIERE'): (0, 16), ('SOSTIENE', 'CANTIERE'): (34, 16),
    ('PRODUZIONE', 'RAPPORTINO'): (-20, -16), ('SEGNALA', 'RAPPORTINO'): (22, -16), ('PRESENZA', 'RAPPORTINO'): (53, 6),
    ('UTILIZZO', 'RAPPORTINO'): (-20, 16), ('RILEVA', 'RAPPORTINO'): (36, 16),
    ('PRODUZIONE', 'VOCE DI COMPUTO'): (-20, 16), ('COMPRENDE', 'VOCE DI COMPUTO'): (-46, 16),
    ('UTILIZZO', 'MEZZO'): (-20, -16), ('RILEVA', 'FERMO'): (-30, -16), ('RIGUARDA', 'FERMO'): (-53, 6), ('RIGUARDA', 'MEZZO'): (53, 6),
}


# posizioni di cardinalità fissate a mano dove lo spazio è stretto
ETICHETTA = {('RILEVA', 'FERMO'): (812, 520, 'end'), ('RICEVE', 'CANTIERE'): (236, 362, 'end')}


def bordo_rett(c, verso, w=EW, h=EH):
    cx, cy = c
    dx, dy = verso
    if dx == 0 and dy == 0:
        return c
    tx = (w / 2) / abs(dx) if dx else float('inf')
    ty = (h / 2) / abs(dy) if dy else float('inf')
    t = min(tx, ty)
    return (cx + dx * t, cy + dy * t)


def dim_rombo(nome):
    a = larghezza(nome, 8.6, 600, spacing=0.4) / 2 + 15
    return a, 16


def bordo_rombo(c, verso, a, b):
    cx, cy = c
    dx, dy = verso
    t = 1 / (abs(dx) / a + abs(dy) / b)
    return (cx + dx * t, cy + dy * t)


# --------------------------------------------------------------- linee e cardinalità
for nome, c, e1, k1, e2, k2, attr, lato in ASS:
    a, b = dim_rombo(nome)
    for e, k in ((e1, k1), (e2, k2)):
        ce = ENT[e]
        if (nome, e) in PORTA:
            ox, oy = PORTA[(nome, e)]
            p2 = (ce[0] + ox, ce[1] + oy)
            v = (p2[0] - c[0], p2[1] - c[1])
        else:
            v = (ce[0] - c[0], ce[1] - c[1])
            p2 = bordo_rett(ce, (-v[0], -v[1]))
            ox, oy = 0, 0
        p1 = bordo_rombo(c, v, a, b)
        d.line(p1[0], p1[1], p2[0], p2[1], stroke=INK, sw=1.1)
        # cardinalità vicino all'entità, di lato rispetto alla linea
        L = math.hypot(p1[0] - p2[0], p1[1] - p2[1])
        ux, uy = (p1[0] - p2[0]) / L, (p1[1] - p2[1]) / L
        px, py = -uy, ux
        rif = (ox, oy) if (ox, oy) != (0, 0) else (0, 0)
        if px * rif[0] + py * rif[1] < 0 or (rif == (0, 0) and (py > 0 or (py == 0 and px < 0))):
            px, py = -px, -py
        if rif != (0, 0) and abs(px * rif[0] + py * rif[1]) < 1e-6 and (py > 0 or (py == 0 and px < 0)):
            px, py = -px, -py
        qx, qy = p2[0] + ux * 17 + px * 8, p2[1] + uy * 17 + py * 8
        anchor = 'middle' if abs(px) < 0.45 else ('start' if px > 0 else 'end')
        if (nome, e) in ETICHETTA:
            qx, qy, anchor = ETICHETTA[(nome, e)]
        d.text(qx, qy + 3.2, k, 8.6, 700, GREY, anchor)

# --------------------------------------------------------------- rombi
for nome, c, e1, k1, e2, k2, attr, lato in ASS:
    a, b = dim_rombo(nome)
    x, y = c
    d.add(f'<polygon points="{x - a},{y} {x},{y - b} {x + a},{y} {x},{y + b}" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>')
    d.text(x, y + 3.1, nome, 8.6, 600, INK, 'middle', spacing=0.4)
    # attributi dell'associazione (pallini vuoti)
    for i, at in enumerate(attr):
        if lato == 'dx':
            sx, sy = x + a * 0.5, y - b * 0.5
            ex, ey = sx + 16, sy - 10 - i * 12
            d.line(sx, sy, ex - 2.6, ey, stroke=INK, sw=0.7)
            d.circle(ex, ey, 2.6, fill=PAPER, stroke=INK, sw=0.75)
            d.text(ex + 5, ey + 3, at, 8.4, 400, INK)
        elif lato == 'sx':
            sx, sy = x - a * 0.5, y + b * 0.5
            ex, ey = sx - 16, sy + 10 + i * 12
            d.line(sx, sy, ex + 2.6, ey, stroke=INK, sw=0.7)
            d.circle(ex, ey, 2.6, fill=PAPER, stroke=INK, sw=0.75)
            d.text(ex - 5, ey + 3, at, 8.4, 400, INK, 'end')
        else:  # su
            sx, sy = x, y - b
            ex, ey = x, y - b - 14
            d.line(sx, sy, ex, ey + 2.6, stroke=INK, sw=0.7)
            d.circle(ex, ey, 2.6, fill=PAPER, stroke=INK, sw=0.75)
            d.text(ex + 5, ey + 3, at, 8.4, 400, INK)

# --------------------------------------------------------------- entità
for e, (x, y) in ENT.items():
    g = GRUPPO[e]
    d.rect(x - EW / 2, y - EH / 2, EW, EH, fill=PAPER, stroke=INK, sw=1.8, rx=0)
    d.rect(x - EW / 2 + 0.9, y - EH / 2 + 0.9, EW - 1.8, 5, fill=COL[g], stroke='none', sw=0)
    righe = [e] if larghezza(e, 8.8, 600, spacing=0.4) < EW - 10 else e.split(' ', 1)
    if len(righe) == 2 and righe[0] == 'EVENTO':
        righe = ['EVENTO DI', 'SICUREZZA']
    if len(righe) == 2 and righe[0] == 'CAUSALE':
        righe = ['CAUSALE', 'DI FERMO']
    if e == 'CONSEGNA DI MATERIALE':
        righe = ['CONSEGNA DI', 'MATERIALE']
    if len(righe) == 2 and righe[0] == 'VOCE':
        righe = ['VOCE DI', 'COMPUTO']
    for i, r in enumerate(righe):
        d.text(x, y + 5.2 - (len(righe) - 1) * 5.2 + i * 10.4, r, 8.8, 700, INK, 'middle')

# --------------------------------------------------------------- legenda e note
ly = 598
d.rect(18, ly - 10, 30, 14, fill=PAPER, stroke=INK, sw=1.6)
d.rect(18.8, ly - 9.2, 28.4, 3.5, fill=COL['anagrafiche'], stroke='none', sw=0)
d.text(54, ly, 'entità', 8.6, 400, INK)
d.add(f'<polygon points="96,{ly - 3} 111,{ly - 10} 126,{ly - 3} 111,{ly + 4}" fill="{PAPER}" stroke="{INK}" stroke-width="1.3"/>')
d.text(132, ly, 'associazione', 8.6, 400, INK)
d.circle(204, ly - 3, 2.6, fill=PAPER, stroke=INK, sw=0.75)
d.text(211, ly, 'attributo', 8.6, 400, INK)
d.text(262, ly, '(1,N)', 8.6, 700, GREY)
d.text(288, ly, 'partecipazione minima e massima', 8.6, 400, INK)
x = 470
for g, nm in (('anagrafiche', 'anagrafiche'), ('rilevazioni', 'rilevazioni'), ('economia', 'economia'), ('risultati', 'risultati')):
    d.rect(x, ly - 7, 14, 5, fill=COL[g], stroke='none', sw=0)
    d.text(x + 18, ly, nm, 8.6, 400, INK)
    x += 22 + larghezza(nm, 8.6) + 12
d.text(18, ly + 16, 'PRODUZIONE, PRESENZA e UTILIZZO, associazioni molti a molti con attributi, diventano tabelle nello schema logico.',
       8.4, 400, GREY)
d.text(18, ly + 27, 'I collegamenti facoltativi, i parametri e lo storico dei KPI compaiono solo nello schema logico (D2).', 8.4, 400, GREY)
d.h = H + 6
d.piede('D2a', 'Schema concettuale')
d.salva('../D2a_schema_concettuale', scala=3.2)
