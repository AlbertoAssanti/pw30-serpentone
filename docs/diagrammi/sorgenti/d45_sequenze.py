"""D4 – Diagramma di sequenza (UML 2.5) nel linguaggio delle linee dei dati di D1 (la D5 è in d5_orario.py).

Restano gli elementi della notazione UML (linee di vita, attivazioni, messaggi sincroni con freccia piena,
risposte tratteggiate con freccia aperta, frammento combinato «alt» con le guardie), ma disegnati con la
grammatica della mappa di D1: le colonne stanno nelle zone del modello di Von Neumann (Ingresso, Uscita,
Elaborazione, Memoria) con le stesse tinte, i messaggi hanno il colore della linea dei dati che percorrono
(Linea 1 Rapportino, Linea 4 Ricalcolo, Linea 5 Consultazione), i passi numerati sono fermate e le scritture
nel database sono interscambi bianchi bordati.
"""
import os
os.environ.setdefault('STILE', 'linee')
from kit import *

LINEE = {'rap': ('#1f6fb2', 'Linea 1', 'Rapportino'),
         'kpi': ('#b5432f', 'Linea 4', 'Ricalcolo'),
         'con': ('#7a3f96', 'Linea 5', 'Consultazione')}
ZONE = {'Ingresso': ('#eef0f3', ''), 'Uscita': ('#f3eef5', 'browser'),
        'Elaborazione': ('#f5f1e8', 'server Flask'), 'Memoria': ('#ecf2eb', '')}


class Viaggio:
    def __init__(self, W, titolo, partecipanti, zone, codice, didascalia):
        """partecipanti: (chiave, nome, sottotitolo, tipo); zone: (nome, [chiavi])"""
        self.d = d = Disegno(W, 2000, titolo)
        self.W, self.codice, self.didascalia = W, codice, didascalia
        d.add('<defs>' + ''.join(
            f'<marker id="p_{k}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7.5" markerHeight="7.5" '
            f'orient="auto-start-reverse" markerUnits="userSpaceOnUse"><path d="M0,0.6 L10,5 L0,9.4 z" fill="{c}"/></marker>'
            for k, (c, _, _) in LINEE.items()) + '</defs>')
        d.text(14, 30, titolo, 17, 700, INK)
        n = len(partecipanti)
        marg = 64
        passo = (W - 2 * marg) / (n - 1)
        self.x = {k: marg + i * passo for i, (k, *_ ) in enumerate(partecipanti)}
        self.zone = zone
        self.ztop = 52
        self.nomi_y = self.ztop + 62
        self.part = partecipanti
        self.y0 = self.nomi_y + 34
        self.y = self.y0
        self.att = []          # (chiave, y1, y2, linea o 'db')
        self.sotto = []        # elementi da disegnare sotto i messaggi (zone, linee di vita, attivazioni)

    # ------------------------------------------------------------------ messaggi
    def _numero(self, x, y, num, col):
        d = self.d
        w = max(13, larghezza(num, 7.6, 700) + 8)
        d.rect(x - w / 2, y - 6.5, w, 13, fill=PAPER, stroke=INK, sw=1.3, rx=6.5)
        d.text(x, y + 2.7, num, 7.6, 700, INK, 'middle')
        return w

    def msg(self, da, a, testo, num='', linea='rap', passo=26, nota=None, nota_x=None, nota_anchor='start'):
        d = self.d
        self.y += passo
        y = self.y
        x1, x2 = self.x[da], self.x[a]
        if da == a:                                   # messaggio a sé stesso: un piccolo anello della linea
            col = LINEE[linea][0]
            xa = x1 + 5
            d.add(f'<path d="M{xa:.1f},{y - 7:.1f} H{xa + 22:.1f} a4,4 0 0 1 4,4 V{y + 3:.1f} a4,4 0 0 1 -4,4 H{xa + 6:.1f}" '
                  f'fill="none" stroke="{col}" stroke-width="1.6" marker-end="url(#p_{linea})"/>')
            if num:
                self._numero(xa + 26, y - 7, num, col)
            righe = testo.split('\n')
            for j, r in enumerate(righe):
                d.text(xa + 40, y - 3.5 + j * 11, r, 9, 400, INK)
            self.y += 4 + 11 * (len(righe) - 1)
            return y
        dz = 1 if x2 > x1 else -1
        xs, xe = x1 + dz * 5, x2 - dz * 7
        righe = testo.split('\n')
        if linea == 'risposta':
            d.line(xs, y, xe, y, stroke=GREY, sw=0.9, dash='3.5 2.5', end='aperta_g')
            for j, r in enumerate(righe):
                d.etichetta_su_linea((x1 + x2) / 2, y - 4.5 - (len(righe) - 1 - j) * 10.5, r, 8.8, GREY, 'middle', italic=True)
        else:
            col = LINEE[linea][0]
            d.add(f'<line x1="{xs:.1f}" y1="{y:.1f}" x2="{xe:.1f}" y2="{y:.1f}" stroke="{col}" stroke-width="1.7" '
                  f'marker-end="url(#p_{linea})"/>')
            xt = (x1 + x2) / 2
            if num:
                w = self._numero(xs + dz * 15, y, num, col)
                xt = (xs + dz * (21 + w / 2) + xe) / 2
            lw = max(larghezza(r, 9) for r in righe) / 2 + 3
            if dz > 0 and xt + lw > xe - 8:
                xt = xe - 8 - lw
            if dz < 0 and xt - lw < xe + 8:
                xt = xe + 8 + lw
            base = y - (10 if num else 5)
            for j, r in enumerate(righe):
                d.etichetta_su_linea(xt, base - (len(righe) - 1 - j) * 10.5, r, 9, INK, 'middle', italic=False)
        if nota:
            if nota_x is None:
                d.etichetta_su_linea((x1 + x2) / 2, y + 11, nota, 8.3, GREY, 'middle', italic=True)
            else:
                d.etichetta_su_linea(nota_x, y + 12, nota, 8.3, GREY, nota_anchor, italic=True)
            self.y += 8
        return y

    def attivazione(self, k, y1, y2, linea='rap'):
        self.att.append((k, y1, y2, linea))

    def frammento(self, k1, k2, y1, y2, guardie):
        d = self.d
        x1, x2 = self.x[k1] - 36, self.x[k2] + 34
        self.sotto.append(f'<rect x="{x1:.1f}" y="{y1:.1f}" width="{x2 - x1:.1f}" height="{y2 - y1:.1f}" fill="none" '
                          f'stroke="{INK}" stroke-width="0.8"/>')
        w = larghezza('alt', 8.8, 700) + 12
        d.add(f'<path d="M{x1},{y1} H{x1 + w} V{y1 + 9} L{x1 + w - 5},{y1 + 14} H{x1} Z" fill="{INK}"/>')
        d.text(x1 + 5.5, y1 + 10.3, 'alt', 8.8, 700, PAPER)
        xg = self.x[k1] + 10
        for ys, g in guardie:
            if ys is None:
                d.text(xg, y1 + 10.3, g, 8.8, 700, BRICK)
            else:
                self.sotto.append(f'<line x1="{x1:.1f}" y1="{ys:.1f}" x2="{x2:.1f}" y2="{ys:.1f}" stroke="{INK}" '
                                  f'stroke-width="0.8" stroke-dasharray="5 3"/>')
                d.text(xg, ys + 11, g, 8.8, 700, BRICK)

    # ------------------------------------------------------------------ chiusura
    def chiudi(self, base, legenda):
        d = self.d
        yf = self.y + 24
        # zone con le tinte di D1, separate da corridoi bianchi
        xs = sorted(self.x.values())
        bordi = {}
        for nome, chiavi in self.zone:
            a = min(self.x[k] for k in chiavi); b = max(self.x[k] for k in chiavi)
            i_a, i_b = xs.index(a), xs.index(b)
            sx = 14 if i_a == 0 else (xs[i_a - 1] + a) / 2 + 3
            dx = self.W - 14 if i_b == len(xs) - 1 else (b + xs[i_b + 1]) / 2 - 3
            bordi[nome] = (sx, dx)
        zone = []
        for nome, (sx, dx) in bordi.items():
            zone.append(f'<rect x="{sx:.1f}" y="{self.ztop}" width="{dx - sx:.1f}" height="{yf - self.ztop:.1f}" fill="{ZONE[nome][0]}"/>')
        testi_zone = Disegno(1, 1)
        for nome, (sx, dx) in bordi.items():
            testi_zone.text(sx + 8, self.ztop + 17, nome, 12.5, 700, INK)
            if ZONE[nome][1]:
                testi_zone.text(sx + 12 + larghezza(nome, 12.5, 700), self.ztop + 17, ZONE[nome][1], 8.5, 400, GREY, italic=True)
        # nomi dei partecipanti e linee di vita
        nomi = Disegno(1, 1)
        linee = []
        for k, nome, sotto, tipo in self.part:
            x = self.x[k]
            if tipo == 'attore':
                y = self.nomi_y - 14
                c = f'stroke="{INK}" stroke-width="1.3" stroke-linecap="round" fill="none"'
                nomi.add(f'<circle cx="{x}" cy="{y - 10}" r="4.2" {c}/><path d="M{x},{y - 5.8} V{y + 5} M{x - 7},{y - 2} H{x + 7} '
                         f'M{x},{y + 5} L{x - 5.5},{y + 12.5} M{x},{y + 5} L{x + 5.5},{y + 12.5}" {c}/>')
                nomi.text(x, self.nomi_y + 12, nome, 9.4, 700, INK, 'middle')
            else:
                nomi.text(x, self.nomi_y + 2, nome, 9.4, 700, INK, 'middle')
                if sotto:
                    nomi.text(x, self.nomi_y + 13, sotto, 8.5, 400, GREY, 'middle')
            linee.append(f'<line x1="{x:.1f}" y1="{self.nomi_y + 20:.1f}" x2="{x:.1f}" y2="{yf - 6:.1f}" stroke="{RULE}" '
                         f'stroke-width="0.8" stroke-dasharray="3 3"/>')
        # attivazioni: barre del colore della linea; nel database, interscambi bianchi bordati
        att = []
        for k, y1, y2, linea in self.att:
            x = self.x[k]
            if linea == 'db':
                if y2 - y1 < 18:
                    c = (y1 + y2) / 2; y1, y2 = c - 9, c + 9
                att.append(f'<rect x="{x - 5.5:.1f}" y="{y1:.1f}" width="11" height="{y2 - y1:.1f}" rx="5.5" fill="{PAPER}" '
                           f'stroke="{INK}" stroke-width="1.7"/>')
            else:
                att.append(f'<rect x="{x - 3.5:.1f}" y="{y1:.1f}" width="7" height="{y2 - y1:.1f}" rx="3.5" '
                           f'fill="{LINEE[linea][0]}"/>')
        d.el = d.el[:1] + zone + testi_zone.el + self.sotto + linee + att + nomi.el + d.el[1:]
        # legenda, come in D1
        yl = yf + 26
        x = 14
        for tipo, testo1, testo2 in legenda:
            if tipo in LINEE:
                d.add(f'<line x1="{x}" y1="{yl - 3}" x2="{x + 26}" y2="{yl - 3}" stroke="{LINEE[tipo][0]}" stroke-width="4.6" stroke-linecap="round"/>')
                x0 = x + 34
            elif tipo == 'risposta':
                d.line(x, yl - 3, x + 24, yl - 3, stroke=GREY, sw=0.9, dash='3.5 2.5', end='aperta_g'); x0 = x + 34
            elif tipo == 'passo':
                self._numero(x + 8, yl - 3, '2.1', INK); x0 = x + 24
            elif tipo == 'db':
                d.rect(x + 2, yl - 9, 22, 11, fill=PAPER, stroke=INK, sw=1.7, rx=5.5); x0 = x + 32
            d.text(x0, yl - 4.5 + (0 if testo2 else 3), testo1, 9, 700 if testo2 else 400, INK)
            if testo2:
                d.text(x0, yl + 6.5, testo2, 9, 400, GREY)
            x = x0 + max(larghezza(testo1, 9, 700), larghezza(testo2 or '', 9)) + 22
        d.h = yl + 44
        d.piede(self.codice, self.didascalia)
        d.salva(base)


# D5 (sequenza del rapportino) è disegnata in d5_orario.py come orario grafico.

# =====================================================================  D4 – consultazione
P = [('ut', 'Utente', 'ufficio, direzione', 'attore'),
     ('br', 'Browser', 'dashboard', 'box'),
     ('api', 'Server', 'API REST', 'box'),
     ('kpi', 'Modulo KPI', 'kpi.py', 'box'),
     ('db', 'Database', 'SQLite', 'box')]
Z = [('Uscita', ['ut', 'br']), ('Elaborazione', ['api', 'kpi']), ('Memoria', ['db'])]
s = Viaggio(640, 'La consultazione della dashboard', P, Z, 'D4', 'Sequenza della consultazione')
y1 = s.msg('ut', 'br', 'sceglie scheda,\nperiodo e mezzo', '1', linea='con', passo=20)
y2 = s.msg('br', 'api', 'GET /api/kpi/mezzi\n?da=…&a=…&mezzo=…', '2', linea='con', passo=40)
y3 = s.msg('api', 'api', 'valida i parametri', '2.1', linea='con', passo=26)
fa = s.y + 14
s.y += 14
ya = s.msg('api', 'br', '400, messaggio\ndi errore', linea='risposta', passo=40)
sep = s.y + 12
s.y += 12
y4 = s.msg('api', 'kpi', 'calcola KPI 3, 4, 5, 6, 11', '2.2', linea='kpi', passo=36)
y5 = s.msg('kpi', 'db', 'SELECT utilizzi, fermi,\nmezzi, parametri', '2.2.1', linea='kpi', passo=44,
           nota='sola lettura', nota_x=s.x['kpi'] - 12, nota_anchor='end')
y6 = s.msg('db', 'kpi', 'righe del periodo', linea='risposta', passo=24)
y7 = s.msg('kpi', 'kpi', 'formule e semafori', '2.2.2', linea='kpi', passo=26)
y8 = s.msg('kpi', 'api', 'valori e semafori', linea='risposta', passo=26)
y9 = s.msg('api', 'br', '200, JSON', linea='risposta', passo=26)
fb = s.y + 12
s.frammento('br', 'db', fa, fb, [(None, '[parametri non validi]'), (sep, '[parametri validi]')])
s.y += 12
y10 = s.msg('br', 'br', 'disegna grafici SVG\ne semafori', '3', linea='con', passo=26)
y11 = s.msg('br', 'ut', 'dashboard aggiornata', linea='risposta', passo=30)
s.attivazione('br', y1 - 4, y11 + 4, 'con')
s.attivazione('api', y2 - 4, y9 + 4, 'con')
s.attivazione('kpi', y4 - 4, y8 + 4, 'kpi')
s.attivazione('db', y5 - 6, y6 + 6, 'db')
s.chiudi('../D4_sequenza_dashboard',
         [('con', 'Linea 5', 'Consultazione'), ('kpi', 'Linea 4', 'Ricalcolo'), ('risposta', 'risposta', None),
          ('passo', 'passo numerato', None), ('db', 'lettura dal database', None)])
