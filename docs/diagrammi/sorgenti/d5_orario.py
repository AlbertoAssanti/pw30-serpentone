"""D5 – Sequenza del rapportino disegnata come un orario grafico ferroviario.

Riferimento: il grafico della marcia dei treni di Charles Ibry (anni Quaranta dell'Ottocento), pubblicato da
É.-J. Marey in "La méthode graphique" (1878; 2a ed. 1885). Le stazioni sono le righe, il tempo scorre da
sinistra a destra, ogni treno è una linea obliqua perché viaggiare richiede tempo, la sosta in stazione è un
tratto lungo la riga. Qui le stazioni sono le linee di vita UML, i treni sono i messaggi (obliqui: UML ammette
messaggi inclinati quando la trasmissione richiede tempo), le soste sono le attivazioni; il frammento «alt»
è una fascia di tempo divisa nelle sue due alternative. Notazione UML ruotata di 90°, come negli orari grafici.
"""
import subprocess
from xml.sax.saxutils import escape
from PIL import ImageFont

TEX = '/usr/share/texmf/fonts/opentype/public/tex-gyre/'
F = {(400, False): TEX + 'texgyreschola-regular.otf', (700, False): TEX + 'texgyreschola-bold.otf',
     (400, True): TEX + 'texgyreschola-italic.otf', (700, True): TEX + 'texgyreschola-bolditalic.otf'}
FAM = 'TeX Gyre Schola'
NERO, GRIGIO, FILO, ROSSO, CARTA = '#141414', '#5c5c5c', '#cfcfcf', '#b0201a', '#ffffff'
_c = {}


def lw(s, size, weight=400, it=False):
    k = (size, weight, it)
    if k not in _c:
        _c[k] = ImageFont.truetype(F[(weight, it)], int(size * 10))
    return _c[k].getlength(s) / 10


el = []
def add(s): el.append(s)


def t(x, y, s, size=8.6, weight=400, it=False, col=NERO, anchor='start', alone=False):
    if alone:          # alone bianco sotto la scritta, come negli orari stampati sopra la griglia
        w = lw(s, size, weight, it)
        x0 = {'start': x, 'middle': x - w / 2, 'end': x - w}[anchor]
        add(f'<rect x="{x0 - 2:.1f}" y="{y - size * 0.8:.1f}" width="{w + 4:.1f}" height="{size * 1.1:.1f}" fill="{CARTA}"/>')
    st = ' font-style="italic"' if it else ''
    add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{FAM}" font-size="{size}" font-weight="{weight}"{st} '
        f'fill="{col}" text-anchor="{anchor}">{escape(s)}</text>')


def linea(x1, y1, x2, y2, col=NERO, sw=1.0, dash=None, freccia=None):
    d = f' stroke-dasharray="{dash}"' if dash else ''
    m = f' marker-end="url(#{freccia})"' if freccia else ''
    add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}"{d}{m}/>')


# ---------------------------------------------------------------- impianto
W = 640
X0, X1 = 128, 626                        # area del grafico
STAZ = [('cc', 'Capocantiere', 'attore'), ('mw', 'Browser', 'modulo rapportino'), ('api', 'Server', 'API REST'),
        ('kpi', 'Modulo KPI', 'kpi.py'), ('an', 'Modulo anomalie', 'anomalie.py'), ('db', 'Database', 'SQLite')]
N = 17                                   # intervalli di tempo
DX = (X1 - X0) / N
X = lambda i: X0 + i * DX
YT = 196                                 # base delle intestazioni ruotate delle colonne
Y0, PASSO_Y = YT + 30, 36
Y = {k: Y0 + i * PASSO_Y for i, (k, *_ ) in enumerate(STAZ)}
YB = Y['db'] + 16
H = YB + 52

add(f'''<defs>
<marker id="pn" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto" markerUnits="userSpaceOnUse"><path d="M0,1 L10,5 L0,9 z" fill="{NERO}"/></marker>
<marker id="ag" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="7" markerHeight="7" orient="auto" markerUnits="userSpaceOnUse"><path d="M1,1 L9.5,5 L1,9" fill="none" stroke="{GRIGIO}" stroke-width="1.2"/></marker>
<marker id="ar" viewBox="0 0 10 10" refX="9.5" refY="5" markerWidth="7" markerHeight="7" orient="auto" markerUnits="userSpaceOnUse"><path d="M1,1 L9.5,5 L1,9" fill="none" stroke="{ROSSO}" stroke-width="1.2"/></marker>
</defs>''')

# intestazione centrata, come nelle tavole ottocentesche
t(W / 2, 28, 'Orario grafico di un rapportino', 15, 400, True, NERO, 'middle')
t(W / 2, 43, 'diagramma di sequenza UML tracciato come il grafico della marcia dei treni di Ibry', 8.4, 400, False, GRIGIO, 'middle')

# griglia del tempo
for i in range(N + 1):
    linea(X(i), YT + 6, X(i), YB, FILO, 0.45)
linea(X0, YT + 6, X1, YT + 6, NERO, 0.9)
linea(X0, YB, X1, YB, NERO, 0.9)

# stazioni (linee di vita)
for k, nome, sotto in STAZ:
    y = Y[k]
    linea(X0, y, X1, y, NERO, 0.6, '1 2.2')
    t(X0 - 9, y - 0.5, nome, 9.2, 700, False, NERO, 'end')
    t(X0 - 9, y + 9.5, sotto, 7.9, 400, True, GRIGIO, 'end')


def colonna(i, righe, col=NERO, it=False, num=None):
    """intestazione ruotata della colonna di partenza, letta dal basso verso l'alto"""
    x = X(i) + 9.5
    fs = ' font-style="italic"' if it else ''
    for j, r in enumerate(righe):
        xx = x + j * 10
        if j == 0 and num:
            add(f'<text transform="translate({xx:.1f},{YT}) rotate(-90)" font-family="{FAM}" font-size="8.3" fill="{col}">'
                f'<tspan font-weight="700">{escape(num)}</tspan><tspan dx="4"{fs}>{escape(r)}</tspan></text>')
        else:
            dx = (lw(num, 8.3, 700) + 4) if (num and j > 0) else 0
            add(f'<text transform="translate({xx:.1f},{YT - dx:.1f}) rotate(-90)" font-family="{FAM}" font-size="8.3" '
                f'fill="{col}"{fs}>{escape(r)}</text>')


def sosta(k, i1, i2, sw=4.2):
    add(f'<line x1="{X(i1):.1f}" y1="{Y[k]}" x2="{X(i2):.1f}" y2="{Y[k]}" stroke="{NERO}" stroke-width="{sw}" stroke-linecap="butt"/>')


def treno(a, i1, b, i2, risposta=False, col=NERO):
    x1, y1, x2, y2 = X(i1), Y[a], X(i2), Y[b]
    if risposta:
        linea(x1, y1, x2, y2, col if col == ROSSO else GRIGIO, 0.95, '3.2 2.2', 'ar' if col == ROSSO else 'ag')
    else:
        linea(x1, y1, x2, y2, NERO, 1.3, None, 'pn')


# frammento alt: una fascia di tempo divisa nelle due alternative
a1, a2, a3 = 2.75, 5.5, 15.45
ya, yb = Y['mw'] - 31, Y['db'] + 9
add(f'<rect x="{X(a1):.1f}" y="{ya:.1f}" width="{X(a3) - X(a1):.1f}" height="{yb - ya:.1f}" fill="none" stroke="{NERO}" stroke-width="0.9"/>')
linea(X(a2), ya, X(a2), yb, NERO, 0.8, '4 2.5')
t(X(a1) + 4, ya + 11, 'alt', 9, 700, True, NERO)
t(X(a1) + 4, ya + 22, '[dati non validi]', 8.2, 400, True, ROSSO)
t(X(a2) + 4, ya + 22, '[dati validi]', 8.2, 400, True, NERO)

# soste (attivazioni)
sosta('mw', 1, 16)
sosta('api', 2, 15)
sosta('db', 7, 7.5, 6.5)
sosta('kpi', 9, 11)
sosta('db', 10, 10.5, 6.5)
sosta('an', 12, 14)
sosta('db', 13, 13.5, 6.5)

# treni (messaggi) e intestazioni delle colonne
treno('cc', 0, 'mw', 1);                colonna(0, ['compila il rapportino'], num='1')
treno('mw', 1, 'api', 2);               colonna(1, ['POST /api/rapportini'], num='2')
x, y = X(2), Y['api']                   # 2.1: il server controlla da sé (un anello sotto la riga)
add(f'<path d="M{x + 2:.1f},{y + 2:.1f} c 3,17 {DX * 0.75:.1f},17 {DX * 0.8:.1f},2" fill="none" stroke="{NERO}" stroke-width="1.15" marker-end="url(#pn)"/>')
colonna(2, ['controlla ore, voci,', 'mezzi e fermi'], num='2.1')
treno('api', 3.6, 'mw', 4.8, True, ROSSO); colonna(3.6, ['400, campo da correggere'], ROSSO, True)
treno('api', 6, 'db', 7);               colonna(6, ['INSERT rapportino, presenze,', 'produzione, mezzi, fermi'], num='2.2')
treno('db', 7.5, 'api', 8.5, True);     colonna(7.5, ['transazione confermata:', 'entra tutto o niente'], GRIGIO, True)
treno('api', 8.5, 'kpi', 9);            colonna(8.5, ['calcola i costi,', 'aggiorna lo storico'], num='2.3')
treno('kpi', 9.5, 'db', 10);            colonna(9.5, ['INSERT costo, kpi_valore'], num='2.3.1')
treno('kpi', 11, 'api', 11.5, True);    colonna(11, ['KPI e semafori'], GRIGIO, True)
treno('api', 11.5, 'an', 12);           colonna(12, ['controlla soglie e coerenze'], num='2.4')
treno('an', 12.5, 'db', 13);            colonna(13, ['INSERT anomalia, solo se', 'un controllo fallisce'], num='2.4.1')
treno('an', 14, 'api', 14.5, True);     colonna(14, ['anomalie rilevate'], GRIGIO, True)
treno('api', 15, 'mw', 15.5, True);     colonna(15, ['201, creato, con le anomalie'], GRIGIO, True)
treno('mw', 16, 'cc', 17, True);        colonna(16, ['conferma e avvisi'], GRIGIO, True)

# avvertenza di lettura, centrata in fondo
t(W / 2, YB + 22, 'Ogni riga è un componente e il tempo scorre verso destra; le linee oblique sono i messaggi, che richiedono tempo;', 8.1, 400, True, GRIGIO, 'middle')
t(W / 2, YB + 33, 'i tratti spessi sono le attivazioni, il tratteggio le risposte. Le colonne riportano i passi nell\'ordine in cui avvengono.', 8.1, 400, True, GRIGIO, 'middle')

svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">\n'
       f'<title>D5 – Sequenza del rapportino</title>\n<rect width="{W}" height="{H}" fill="{CARTA}"/>\n' + '\n'.join(el) + '\n</svg>\n')
base = '../D5_sequenza_rapportino'
open(base + '.svg', 'w', encoding='utf-8').write(svg)
subprocess.run(['rsvg-convert', '-z', '3.2', '-o', base + '.png', base + '.svg'], check=True)
