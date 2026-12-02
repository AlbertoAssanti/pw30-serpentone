"""
Kit grafico dei diagrammi della tesi PW 30.

Convenzioni: 1 unità SVG = 0,25 mm sulla pagina stampata.
  - figure in verticale: larghezza 640 unità = 16 cm (larghezza utile del template);
  - figure in orizzontale: larghezza 960 unità = 24 cm.
Testo a 11 unità ≈ 7,8 pt sulla pagina: leggibile in stampa.
Palette sobria, pensata anche per la stampa in bianco e nero (le tinte servono solo a raggruppare;
ogni informazione è comunque scritta).
"""
from PIL import ImageFont
import os, subprocess
from xml.sax.saxutils import escape

# ----------------------------------------------------------------- stili
# Ogni stile definisce due famiglie di caratteri (display: titoli e nomi; testo: descrizioni),
# la palette e alcuni trattamenti tipografici. Si sceglie con la variabile d'ambiente STILE.
G = '/usr/share/fonts/truetype/google-fonts/ofl/'
ADF = '/usr/share/fonts/truetype/adf/'
TEX = '/usr/share/texmf/fonts/opentype/public/tex-gyre/'
STILI = {
    'fira': dict(
        display=('Fira Sans', {400: G + 'firasans/FiraSans-Regular.ttf', 500: G + 'firasans/FiraSans-Medium.ttf',
                               600: G + 'firasans/FiraSans-SemiBold.ttf', 700: G + 'firasans/FiraSans-Bold.ttf'}, None),
        testo=('Fira Sans', {400: G + 'firasans/FiraSans-Regular.ttf', 'i': G + 'firasans/FiraSans-Italic.ttf'}, None),
        INK='#1d2a33', GREY='#5f6b73', RULE='#9aa4ab', BRICK='#a4472a', PETROL='#2c5b69',
        TINT={'anagrafiche': '#e8edf0', 'rilevazioni': '#f1eadc', 'economia': '#e5eee6', 'risultati': '#f2e5df', 'neutro': '#f4f5f6'},
        TINT_EDGE={'anagrafiche': '#b9c5cc', 'rilevazioni': '#d4c6a8', 'economia': '#b7cbb9', 'risultati': '#d6b9ad', 'neutro': '#c9ced2'},
        maiuscole=True, sep=' · ', rx=1.0),
    # A – segnaletica di cantiere: grotesco umanista condensato (cartelli stradali e di cantiere)
    'segnaletica': dict(
        display=('Gillius ADF Cond', {400: ADF + 'GilliusADF-Cond.otf', 700: ADF + 'GilliusADF-BoldCond.otf'}, None),
        testo=('Gillius ADF', {400: ADF + 'GilliusADF-Regular.otf', 700: ADF + 'GilliusADF-Bold.otf', 'i': ADF + 'GilliusADF-Italic.otf'}, None),
        INK='#202427', GREY='#50575c', RULE='#a2a8ac', BRICK='#a86a00', PETROL='#16664a',
        TINT={'anagrafiche': '#eceff1', 'rilevazioni': '#fbf0c9', 'economia': '#dfeee6', 'risultati': '#f6e2d3', 'neutro': '#f2f3f4'},
        TINT_EDGE={'anagrafiche': '#b8c0c5', 'rilevazioni': '#dcc57a', 'economia': '#9fc4b0', 'risultati': '#d9b096', 'neutro': '#c7cbce'},
        maiuscole=False, sep=', ', rx=0.0),
    # B – tufo e mare: slab serif per i nomi (lettering tecnico robusto), umanista per il testo; colori dell'isola
    'tufo': dict(
        display=('Bitter', {400: G + 'bitter/Bitter[wght].ttf'}, 'var'),
        testo=('Gillius ADF', {400: ADF + 'GilliusADF-Regular.otf', 700: ADF + 'GilliusADF-Bold.otf', 'i': ADF + 'GilliusADF-Italic.otf'}, None),
        INK='#2a2927', GREY='#625e57', RULE='#aba69c', BRICK='#5e6b34', PETROL='#1d5b78',
        TINT={'anagrafiche': '#eceee4', 'rilevazioni': '#f2eadb', 'economia': '#e2edf1', 'risultati': '#efe3da', 'neutro': '#f3f2ee'},
        TINT_EDGE={'anagrafiche': '#bcc2a6', 'rilevazioni': '#d2c3a2', 'economia': '#a9c4cf', 'risultati': '#cfb3a0', 'neutro': '#cbc8bf'},
        maiuscole=False, sep=', ', rx=2.0),
    # C – relazione tecnica: serif calligrafico per i nomi, grotesco condensato per il testo
    'relazione': dict(
        display=('Lora', {400: '/usr/share/fonts/truetype/google-fonts/Lora-Variable.ttf'}, 'var'),
        testo=('TeX Gyre Heros Cn', {400: TEX + 'texgyreheroscn-regular.otf', 700: TEX + 'texgyreheroscn-bold.otf', 'i': TEX + 'texgyreheroscn-italic.otf'}, None),
        INK='#1c2433', GREY='#556072', RULE='#a5acb8', BRICK='#8a2f3b', PETROL='#2d5a8a',
        TINT={'anagrafiche': '#e9edf3', 'rilevazioni': '#f3ece1', 'economia': '#e4efe9', 'risultati': '#f3e4e6', 'neutro': '#f3f4f7'},
        TINT_EDGE={'anagrafiche': '#b5c0d0', 'rilevazioni': '#d3c2a5', 'economia': '#a8c7b6', 'risultati': '#d4aeb4', 'neutro': '#c8ccd4'},
        maiuscole=False, sep=', ', rx=0.0),
    # D – linee: grammatica delle mappe schematiche dei trasporti (Beck 1933, Vignelli 1972); carattere umanista
    # nella tradizione Johnston/Gill; linee a 45° e 90°, un colore per linea, interscambi bianchi bordati
    'linee': dict(
        display=('Gillius ADF', {400: ADF + 'GilliusADF-Regular.otf', 700: ADF + 'GilliusADF-Bold.otf'}, None),
        testo=('Gillius ADF', {400: ADF + 'GilliusADF-Regular.otf', 700: ADF + 'GilliusADF-Bold.otf', 'i': ADF + 'GilliusADF-Italic.otf'}, None),
        INK='#1b1c1d', GREY='#55595c', RULE='#b4b7b9', BRICK='#b5432f', PETROL='#1f6fb2',
        TINT={'anagrafiche': '#eef1f4', 'rilevazioni': '#f6f1e6', 'economia': '#eaf2ea', 'risultati': '#f5ebe8', 'neutro': '#f3f3f1'},
        TINT_EDGE={'anagrafiche': '#c3ccd5', 'rilevazioni': '#dccfb3', 'economia': '#b9cfb9', 'risultati': '#d9bdb5', 'neutro': '#cfcfca'},
        titolo=('TeX Gyre Adventor', {400: TEX + 'texgyreadventor-regular.otf', 700: TEX + 'texgyreadventor-bold.otf'}, None),
        piede_linea=False, piede_progetto=False,
        maiuscole=False, sep=', ', rx=0.0),
}
STILE = os.environ.get('STILE', 'linee')
S = STILI[STILE]
INK, GREY, RULE, BRICK, PETROL = S['INK'], S['GREY'], S['RULE'], S['BRICK'], S['PETROL']
PAPER = '#ffffff'
TINT, TINT_EDGE = S['TINT'], S['TINT_EDGE']
_cache = {}


def ruolo(size, weight):
    if 'titolo' in S and size >= 12.5:
        return 'titolo'
    return 'display' if weight >= 500 else 'testo'


def _file(ruolo_, weight, italic):
    fam, files, tipo = S[ruolo_]
    if italic and 'i' in files:
        return fam, files['i'], tipo, 400
    if tipo == 'var':
        return fam, files[400], tipo, weight
    pesi = sorted(k for k in files if k != 'i')
    w = min(pesi, key=lambda k: abs(k - weight))
    return fam, files[w], tipo, w


def font(size, weight=400, italic=False):
    key = (size, weight, italic)
    if key not in _cache:
        fam, f, tipo, w = _file(ruolo(size, weight), weight, italic)
        ft = ImageFont.truetype(f, size=int(size * 10))
        if tipo == 'var':
            try:
                ft.set_variation_by_axes([w])
            except Exception:
                pass
        _cache[key] = ft
    return _cache[key]


def testo_stile(s):
    s = s.replace(' · ', S['sep'])
    if 'Gillius' in S['testo'][0]:          # Gillius unisce 'oe' in 'œ': lo si impedisce con un separatore invisibile
        s = s.replace('oe', 'o\u200ce')
    return s


def larghezza(testo, size=11, weight=400, italic=False, spacing=0.0):
    """Larghezza del testo in unità SVG (misurata sul font reale)."""
    testo = testo_stile(testo)
    if spacing and not S['maiuscole']:
        spacing = 0
    w = font(size, weight, italic).getlength(testo) / 10
    return w + spacing * max(0, len(testo) - 1)


class Disegno:
    def __init__(self, w, h, titolo=''):
        self.w, self.h = w, h
        self.el = []
        self.titolo = titolo

    # --------------------------------------------------------- primitive
    def add(self, s):
        self.el.append(s)

    def rect(self, x, y, w, h, fill='none', stroke=INK, sw=0.8, rx=0, dash=None, extra=''):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" '
                 f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d} {extra}/>')

    def line(self, x1, y1, x2, y2, stroke=INK, sw=0.8, dash=None, end=None, start=None):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        m = (f' marker-end="url(#{end})"' if end else '') + (f' marker-start="url(#{start})"' if start else '')
        self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" '
                 f'stroke-width="{sw}" fill="none"{d}{m}/>')

    def poly(self, pts, stroke=INK, sw=0.8, dash=None, end=None, start=None, fill='none'):
        d = f' stroke-dasharray="{dash}"' if dash else ''
        m = (f' marker-end="url(#{end})"' if end else '') + (f' marker-start="url(#{start})"' if start else '')
        p = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
        self.add(f'<polyline points="{p}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" '
                 f'stroke-linejoin="round"{d}{m}/>')

    def path(self, d, stroke=INK, sw=0.8, fill='none', dash=None, end=None):
        da = f' stroke-dasharray="{dash}"' if dash else ''
        m = f' marker-end="url(#{end})"' if end else ''
        self.add(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}"{da}{m}/>')

    def text(self, x, y, s, size=11, weight=400, color=INK, anchor='start', italic=False,
             spacing=0.0, caps=False):
        s = testo_stile(s)
        fam, _, tipo, w = _file(ruolo(size, weight), weight, italic)
        st = ' font-style="italic"' if italic else ''
        if caps and S['maiuscole']:
            s = s.upper()
        elif not S['maiuscole']:
            spacing = 0
        ls = f' letter-spacing="{spacing}"' if spacing else ''
        self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-family="{fam}" font-size="{size}" '
                 f'font-weight="{w}" fill="{color}" text-anchor="{anchor}"{st}{ls} style="font-variant-ligatures:none">{escape(s)}</text>')

    def testo_righe(self, x, y, righe, size=11, weight=400, color=INK, anchor='middle', interlinea=1.25,
                    italic=False):
        """Più righe centrate verticalmente attorno a y."""
        n = len(righe)
        h = size * interlinea
        y0 = y - (n - 1) * h / 2 + size * 0.35
        for i, r in enumerate(righe):
            self.text(x, y0 + i * h, r, size, weight, color, anchor, italic)

    def ellipse(self, cx, cy, rx, ry, fill=PAPER, stroke=INK, sw=0.8):
        self.add(f'<ellipse cx="{cx:.2f}" cy="{cy:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="{fill}" '
                 f'stroke="{stroke}" stroke-width="{sw}"/>')

    def circle(self, cx, cy, r, fill=PAPER, stroke=INK, sw=0.8):
        self.add(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    # --------------------------------------------------------- elementi composti
    def etichetta_su_linea(self, x, y, s, size=9.5, color=GREY, anchor='middle', italic=True, weight=400):
        """Testo con fondo bianco, per scritte sopra le linee."""
        w = larghezza(s, size, weight, italic)
        x0 = {'middle': x - w / 2, 'start': x, 'end': x - w}[anchor]
        self.rect(x0 - 2.5, y - size * 0.82, w + 5, size * 1.15, fill=PAPER, stroke='none', sw=0)
        self.text(x, y, s, size, weight, color, anchor, italic)

    def tag(self, x, y, s, color, size=7.5):
        """Piccola etichetta a pillola (es. PK, FK, client, server)."""
        w = larghezza(s, size, 600) + 6
        self.rect(x, y - size * 0.95, w, size * 1.35, fill=PAPER, stroke=color, sw=0.6, rx=size * 0.6 * S['rx'])
        self.text(x + w / 2, y, s, size, 600, color, 'middle', spacing=0.2)
        return w

    def piede(self, codice, titolo):
        """Riga di identificazione in fondo alla tavola (stile cartiglio, essenziale)."""
        y = self.h - 10
        if S.get('piede_linea', True):
            self.line(14, y - 12, self.w - 14, y - 12, stroke=RULE, sw=0.5)
        self.text(14, y, codice, 8.5, 600, BRICK, spacing=0.6)
        self.text(14 + larghezza(codice, 8.5, 600, spacing=0.6) + 8, y, titolo, 8.5, 400, GREY)
        dx = ('PW 30 · Monitoraggio economico-operativo · Cantiere “Serpentone”, Barano d’Ischia' if S['maiuscole']
              else 'PW 30 – Monitoraggio economico-operativo – Cantiere “Serpentone”, Barano d’Ischia')
        if S.get('piede_progetto', True):
            self.text(self.w - 14, y, dx, 8.5, 400, GREY, 'end')

    # --------------------------------------------------------- uscita
    def svg(self):
        defs = f'''<defs>
  <marker id="freccia" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
    <path d="M0,0.8 L10,5 L0,9.2 z" fill="{INK}"/></marker>
  <marker id="freccia_p" viewBox="0 0 10 10" refX="9.2" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
    <path d="M0,0.8 L10,5 L0,9.2 z" fill="{PETROL}"/></marker>
  <marker id="aperta" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
    <path d="M0.5,0.8 L9.4,5 L0.5,9.2" fill="none" stroke="{INK}" stroke-width="1.1"/></marker>
  <marker id="aperta_g" viewBox="0 0 10 10" refX="9.4" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse" markerUnits="userSpaceOnUse">
    <path d="M0.5,0.8 L9.4,5 L0.5,9.2" fill="none" stroke="{GREY}" stroke-width="1.1"/></marker>
</defs>'''
        corpo = '\n'.join(self.el)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}">\n<title>{escape(self.titolo)}</title>\n{defs}\n'
                f'<rect width="{self.w}" height="{self.h}" fill="{PAPER}"/>\n{corpo}\n</svg>\n')

    def salva(self, base, scala=3.2):
        with open(base + '.svg', 'w', encoding='utf-8') as f:
            f.write(self.svg())
        subprocess.run(['rsvg-convert', '-z', str(scala), '-o', base + '.png', base + '.svg'], check=True)
