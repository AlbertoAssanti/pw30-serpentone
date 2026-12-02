"""D2 – Modello dei dati (diagramma entità-relazioni, notazione a zampa di gallina)."""
from kit import *
COL = {'anagrafiche': '#1f6fb2', 'rilevazioni': '#c98a00', 'economia': '#5b8a1f', 'risultati': '#b5432f'}

W, H = 960, 660
d = Disegno(W, H, 'D2 – Modello dei dati')
FS, RH, HH = 9.0, 11.6, 18        # font dei campi, altezza riga, altezza intestazione

T = {   # nome: (gruppo, [(campo, tipo, chiave)])   chiave: PK, FK (obbligatoria), FK0 (facoltativa)
 'cantiere': ('anagrafiche', [('id', 'int', 'PK'), ('codice', 'text', ''), ('data_ripresa', 'date', ''),
              ('data_fine_contrattuale', 'date', ''), ('importo_netto_contrattuale', 'real', ''),
              ('importo_variante_netto', 'real', ''),
              ('valore_contabilizzato_ripresa', 'real', '')]),
 'attivita': ('anagrafiche', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('numero', 'int', ''),
              ('inizio_previsto', 'date', ''), ('fine_prevista', 'date', '')]),
 'voce_computo': ('anagrafiche', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('attivita_id', 'int', 'FK0'),
              ('numero', 'int', ''), ('quantita_prevista', 'real', ''), ('quantita_ripresa', 'real', ''),
              ('prezzo_unitario', 'real', ''), ('manodopera_unitaria', 'real', ''), ('esecutore', 'text', ''), ('movimentazione_manuale', 'bool', ''), ('origine', 'text', '')]),
 'parametro': ('anagrafiche', [('chiave', 'text', 'PK'), ('valore', 'real', ''), ('descrizione', 'text', '')]),
 'operaio': ('anagrafiche', [('id', 'int', 'PK'), ('codice (pseudonimo)', 'text', ''), ('qualifica', 'text', ''),
              ('costo_orario', 'real', ''), ('fonte_costo', 'text', '')]),
 'sospensione': ('rilevazioni', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('data_inizio', 'date', ''),
              ('data_fine', 'date', ''), ('motivo', 'text', '')]),
 'produzione': ('rilevazioni', [('id', 'int', 'PK'), ('rapportino_id', 'int', 'FK'), ('voce_id', 'int', 'FK'),
              ('quantita', 'real', ''), ('quantita_rilavorata', 'real', ''), ('ore_uomo', 'real', '')]),
 'rapportino': ('rilevazioni', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('data', 'date', ''),
              ('meteo', 'text', ''), ('fonte', 'text', '')]),
 'presenza': ('rilevazioni', [('id', 'int', 'PK'), ('rapportino_id', 'int', 'FK'), ('operaio_id', 'int', 'FK'),
              ('ore', 'real', '')]),
 'mezzo': ('anagrafiche', [('id', 'int', 'PK'), ('codice', 'text', ''), ('tipo', 'text', ''),
              ('costo_orario_riferimento', 'real', ''), ('fonte_costo', 'text', ''),
              ('consumo_orario_scheda', 'real', ''), ('telematica', 'bool', '')]),
 'sal': ('economia', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('numero', 'int', ''), ('data', 'date', ''),
              ('importo', 'real', '')]),
 'anomalia': ('risultati', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('data', 'date', ''), ('tipo', 'text', ''),
              ('gravita', 'text', ''), ('stato', 'text', '')]),
 'evento_sicurezza': ('rilevazioni', [('id', 'int', 'PK'), ('rapportino_id', 'int', 'FK'), ('tipo', 'text', ''),
              ('descrizione', 'text', '')]),
 'utilizzo_mezzo': ('rilevazioni', [('id', 'int', 'PK'), ('rapportino_id', 'int', 'FK'), ('mezzo_id', 'int', 'FK'),
              ('ore_disponibili', 'real', ''), ('ore_lavoro', 'real', ''), ('litri_rifornimento', 'real', '')]),
 'costo': ('economia', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('mezzo_id', 'int', 'FK0'),
              ('operaio_id', 'int', 'FK0'), ('data', 'date', ''), ('categoria', 'text', ''),
              ('categoria_origine', 'text', ''), ('importo', 'real', ''), ('fonte', 'text', '')]),
 'kpi_valore': ('risultati', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('data', 'date', ''),
              ('periodo', 'text', ''), ('kpi', 'text', ''), ('ambito', 'text', ''), ('valore', 'real', ''),
              ('semaforo', 'text', '')]),
 'rifiuto': ('economia', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('mezzo_id', 'int', 'FK0'),
              ('data', 'date', ''), ('codice_eer', 'text', ''), ('tonnellate', 'real', ''), ('operazione', 'text', '')]),
 'fermo': ('rilevazioni', [('id', 'int', 'PK'), ('rapportino_id', 'int', 'FK'), ('mezzo_id', 'int', 'FK0'),
              ('causale_id', 'int', 'FK'), ('ore', 'real', '')]),
 'consegna_materiale': ('economia', [('id', 'int', 'PK'), ('cantiere_id', 'int', 'FK'), ('voce_id', 'int', 'FK0'),
              ('rapportino_id', 'int', 'FK0'), ('data', 'date', ''), ('quantita', 'real', ''),
              ('prezzo_unitario', 'real', ''), ('costo_registrato', 'bool', '')]),
 'causale_fermo': ('anagrafiche', [('id', 'int', 'PK'), ('codice', 'text', ''), ('descrizione', 'text', ''),
              ('ambito', 'text', '')]),
}
GRIGLIA = [['cantiere', 'attivita', 'voce_computo', 'parametro', 'operaio'],
           ['sospensione', 'produzione', 'rapportino', 'presenza', 'mezzo'],
           ['sal', 'anomalia', 'evento_sicurezza', 'utilizzo_mezzo', 'costo'],
           ['kpi_valore', 'consegna_materiale', 'causale_fermo', 'fermo', 'rifiuto']]
COLW = [170, 158, 158, 158, 158]
COLX = [18, 217, 404, 591, 778]
CW = 158
ALT = lambda n: HH + len(T[n][1]) * RH + 4
ROWY = []
y = 46
CORR = 22
for riga in GRIGLIA:
    ROWY.append(y)
    y += max(ALT(n) for n in riga if n) + CORR
G = {}  # geometria: nome -> (x, y, w, h)
for r, riga in enumerate(GRIGLIA):
    for c, n in enumerate(riga):
        if n:
            G[n] = (COLX[c], ROWY[r], COLW[c], ALT(n))


def tabella(n):
    x, y, w, h = G[n]
    gruppo, campi = T[n]
    d.rect(x, y, w, h, fill=PAPER, stroke=INK, sw=1.5, rx=0)
    d.rect(x + 0.75, y + 0.75, w - 1.5, 4.2, fill=COL[gruppo], stroke='none', sw=0)
    d.line(x, y + HH, x + w, y + HH, stroke=INK, sw=0.6)
    d.text(x + 7, y + 14.2, n, 9.4, 700, INK)
    for i, (campo, tipo, k) in enumerate(campi):
        yy = y + HH + 9.8 + i * RH
        if k == 'PK':
            d.text(x + 7, yy, 'PK', 6.8, 700, BRICK)
        elif k.startswith('FK'):
            d.text(x + 7, yy, 'FK', 6.8, 700, PETROL)
        peso = 600 if k == 'PK' else 400
        d.text(x + 20, yy, campo, FS, peso, INK)
        d.text(x + w - 6, yy, tipo, 7.8, 400, GREY, 'end', italic=True)
        if k == 'FK0':
            d.text(x + 20 + larghezza(campo, FS) + 3, yy, '(facolt.)', 7.4, 400, GREY, italic=True)


# --------------------------------------------------------------- simboli di cardinalità
def simbolo(p, verso, tipo):
    """p = punto sul bordo della tabella; verso = direzione uscente dalla tabella (dx, dy).
    tipo: 'uno' (esattamente uno), 'zero_uno', 'molti' (zero o più)."""
    x, y = p
    dx, dy = verso
    px, py = -dy, dx          # perpendicolare
    if tipo == 'molti':
        a = (x + dx * 7.5, y + dy * 7.5)
        for s in (-3.8, 0, 3.8):
            d.line(a[0], a[1], x + px * s, y + py * s, stroke=INK, sw=0.75)
        c = (x + dx * 10.6, y + dy * 10.6)
        d.circle(c[0], c[1], 2.3, fill=PAPER, stroke=INK, sw=0.75)
    else:
        b = (x + dx * 3.5, y + dy * 3.5)
        d.line(b[0] + px * 3.8, b[1] + py * 3.8, b[0] - px * 3.8, b[1] - py * 3.8, stroke=INK, sw=0.75)
        if tipo == 'uno':
            b2 = (x + dx * 6.5, y + dy * 6.5)
            d.line(b2[0] + px * 3.8, b2[1] + py * 3.8, b2[0] - px * 3.8, b2[1] - py * 3.8, stroke=INK, sw=0.75)
        else:
            c = (x + dx * 8.8, y + dy * 8.8)
            d.circle(c[0], c[1], 2.3, fill=PAPER, stroke=INK, sw=0.75)


def relazione(punti, facoltativa=False):
    """punti: dal genitore (primo) al figlio (ultimo); il primo e l'ultimo punto stanno sui bordi."""
    d.poly(punti, stroke=INK, sw=1.0)
    (x0, y0), (x1, y1) = punti[0], punti[1]
    v = ((x1 > x0) - (x1 < x0), (y1 > y0) - (y1 < y0))
    simbolo(punti[0], v, 'zero_uno' if facoltativa else 'uno')
    (xa, ya), (xb, yb) = punti[-1], punti[-2]
    v = ((xb > xa) - (xb < xa), (yb > ya) - (yb < ya))
    simbolo(punti[-1], v, 'molti')


def L(n):  return G[n][0]
def R(n):  return G[n][0] + G[n][2]
def Tp(n): return G[n][1]
def B(n):  return G[n][1] + G[n][3]
def fy(n, i): return G[n][1] + HH + 6 + i * RH   # y della riga i (per entrare all'altezza del campo FK)

for n in G:
    tabella(n)

rowB = [ROWY[r] + max(ALT(n) for n in GRIGLIA[r] if n) for r in range(4)]   # fondo di ciascuna riga
cAB, cBC, cCD = rowB[0] + 9, rowB[1] + 9, rowB[2] + 9
lane_sx = 9
top = 36

# CANTIERE ---------------------------------------------------------------------
relazione([(R('cantiere'), fy('attivita', 1)), (L('attivita'), fy('attivita', 1))])
xv = L('voce_computo') + 120
relazione([(L('cantiere') + 120, Tp('cantiere')), (L('cantiere') + 120, top), (xv, top), (xv, Tp('voce_computo'))])
# corsia sinistra: sospensione, sal, kpi_valore, anomalia, rapportino
yc = fy('cantiere', 0) + 4
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, fy('sospensione', 1)), (L('sospensione'), fy('sospensione', 1))])
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, fy('sal', 1)), (L('sal'), fy('sal', 1))])
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, fy('kpi_valore', 1)), (L('kpi_valore'), fy('kpi_valore', 1))])
xr = L('rapportino') + 14
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, cBC - 4), (xr, cBC - 4), (xr, B('rapportino'))])
xa = L('anomalia') + 40
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, cBC + 5), (xa, cBC + 5), (xa, Tp('anomalia'))])
# rifiuto e costo: corridoio in basso e corsie a destra
ybot = max(B(n) for n in G) + 15
xrf = L('rifiuto') + 100
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, ybot), (xrf, ybot), (xrf, B('rifiuto'))])
lane_r2 = 953
relazione([(L('cantiere') + 120, Tp('cantiere')), (L('cantiere') + 120, top), (lane_r2, top), (lane_r2, fy('costo', 1)), (R('costo'), fy('costo', 1))])
d.circle(lane_sx, yc, 1.5, fill=INK, stroke=INK)
d.circle(L('cantiere') + 120, top, 1.5, fill=INK, stroke=INK)

# ATTIVITA -> VOCE --------------------------------------------------------------
relazione([(R('attivita'), fy('voce_computo', 2)), (L('voce_computo'), fy('voce_computo', 2))], facoltativa=True)
# VOCE -> PRODUZIONE
xvp = L('voce_computo') + 30
relazione([(xvp, B('voce_computo')), (xvp, cAB), (L('produzione') + 120, cAB), (L('produzione') + 120, Tp('produzione'))])
# RAPPORTINO -> produzione, presenza, evento, utilizzo, fermo
relazione([(L('rapportino'), fy('produzione', 1)), (R('produzione'), fy('produzione', 1))])
relazione([(R('rapportino'), fy('presenza', 1)), (L('presenza'), fy('presenza', 1))])
xe = L('rapportino') + 83
relazione([(xe, B('rapportino')), (xe, Tp('evento_sicurezza'))])
g34 = R('evento_sicurezza') + 16
xs = L('rapportino') + 150
relazione([(xs, B('rapportino')), (xs, cBC - 4), (g34, cBC - 4), (g34, fy('utilizzo_mezzo', 1)), (L('utilizzo_mezzo'), fy('utilizzo_mezzo', 1))])
relazione([(xs, B('rapportino')), (xs, cBC - 4), (g34, cBC - 4), (g34, fy('fermo', 1)), (L('fermo'), fy('fermo', 1))])
d.circle(g34, fy('utilizzo_mezzo', 1), 1.5, fill=INK, stroke=INK)
# OPERAIO -> presenza, costo
xo = L('operaio') + 24
relazione([(xo, B('operaio')), (xo, cAB), (L('presenza') + 120, cAB), (L('presenza') + 120, Tp('presenza'))])
lane_r1 = 945
relazione([(R('operaio'), fy('operaio', 0)), (lane_r1, fy('operaio', 0)), (lane_r1, fy('costo', 3) - 2), (R('costo'), fy('costo', 3) - 2)], facoltativa=True)
# MEZZO -> utilizzo, fermo, rifiuto, costo
relazione([(L('mezzo') + 120, B('mezzo')), (L('mezzo') + 120, Tp('costo'))], facoltativa=True)
g45a, g45b = R('utilizzo_mezzo') + 10, R('utilizzo_mezzo') + 20
xm1, xm2 = L('mezzo') + 14, L('mezzo') + 30
relazione([(xm1, B('mezzo')), (xm1, cBC + 1), (g45a, cBC + 1), (g45a, fy('utilizzo_mezzo', 2)), (R('utilizzo_mezzo'), fy('utilizzo_mezzo', 2))])
relazione([(xm2, B('mezzo')), (xm2, cBC + 9), (g45b, cBC + 9), (g45b, fy('fermo', 2)), (R('fermo'), fy('fermo', 2))], facoltativa=True)
relazione([(xm2, B('mezzo')), (xm2, cBC + 9), (g45b, cBC + 9), (g45b, fy('rifiuto', 2)), (L('rifiuto'), fy('rifiuto', 2))], facoltativa=True)
d.circle(g45b, fy('fermo', 2), 1.5, fill=INK, stroke=INK)
# CAUSALE -> FERMO
relazione([(R('causale_fermo'), fy('fermo', 3)), (L('fermo'), fy('fermo', 3))])

# CONSEGNA_MATERIALE: cantiere (corridoio in basso), voce e rapportino (corsia tra le colonne 1 e 2)
xcm = L('consegna_materiale') + 120
relazione([(L('cantiere'), yc), (lane_sx, yc), (lane_sx, ybot), (xcm, ybot), (xcm, B('consegna_materiale'))])
d.circle(xcm, ybot, 1.5, fill=INK, stroke=INK)
gv, gr = R('anomalia') + 9, R('anomalia') + 19          # due corsie verticali nello spazio tra le colonne
relazione([(L('voce_computo'), fy('voce_computo', 8)), (gv, fy('voce_computo', 8)), (gv, fy('consegna_materiale', 2)),
           (R('consegna_materiale'), fy('consegna_materiale', 2))], facoltativa=True)
xr2 = L('rapportino') + 50
relazione([(xr2, B('rapportino')), (xr2, cBC + 13), (gr, cBC + 13), (gr, fy('consegna_materiale', 3)),
           (R('consegna_materiale'), fy('consegna_materiale', 3))], facoltativa=True)

# --------------------------------------------------------------- titolo e legenda
d.text(18, 25, 'Schema logico', 14, 700, INK)
d.text(18 + larghezza('Schema logico', 14, 700) + 10, 25, 'venti tabelle, con chiavi e campi principali', 8.8, 400, GREY)
lx, ly = L('parametro'), B('parametro') + 6
lw, lh = CW, rowB[0] - ly
d.rect(lx, ly, lw, lh, fill='#f3f3f1', stroke='none', sw=0)
for i, (k, nome) in enumerate((('anagrafiche', 'anagrafiche'), ('rilevazioni', 'rilevazioni'), ('economia', 'economia'), ('risultati', 'risultati'))):
    cx, cy = lx + 7 + (i % 2) * 76, ly + 11 + (i // 2) * 11
    d.rect(cx, cy - 6, 13, 4.5, fill=COL[k], stroke='none', sw=0)
    d.text(cx + 17, cy, nome, 8.0, 400, INK)
yy = ly + 35
d.line(lx + 7, yy - 3, lx + 29, yy - 3, stroke=INK, sw=0.75); simbolo((lx + 7, yy - 3), (1, 0), 'uno'); simbolo((lx + 29, yy - 3), (-1, 0), 'molti')
d.text(lx + 35, yy, 'uno a molti', 8.0, 400, INK)
yy += 11
d.line(lx + 7, yy - 3, lx + 29, yy - 3, stroke=INK, sw=0.75); simbolo((lx + 7, yy - 3), (1, 0), 'zero_uno'); simbolo((lx + 29, yy - 3), (-1, 0), 'molti')
d.text(lx + 35, yy, 'collegamento facoltativo', 8.0, 400, INK)
yy += 11.5
d.text(lx + 7, yy, 'PK', 6.6, 700, BRICK); d.text(lx + 20, yy, 'chiave primaria', 8.0, 400, INK)
d.text(lx + 83, yy, 'FK', 6.6, 700, PETROL); d.text(lx + 96, yy, 'chiave esterna', 8.0, 400, INK)

d.piede('D2', 'Schema logico')
d.salva('../D2_modello_dati', scala=3.2)
print('altezza usata', ybot, 'righe', ROWY, rowB)
