"""
PW 30 – Verifica di progettazione (Fase 4, schema rev. 4 del 25/11/2026: consegne dei materiali, voci di variante, margine e costo
unitario per voce; rev. 3.1: costi calcolati per qualifica, con la composizione reale
della squadra, e a costo orario effettivo dei mezzi).

Per ogni KPI della Fase 2 lo script:
  1. esegue l'interrogazione SQL che userà il back-end;
  2. ricalcola lo stesso valore in Python puro, in modo indipendente, sugli stessi dati di prova;
  3. confronta i due risultati.
Verifica inoltre che i vincoli del database rifiutino i dati incoerenti.
Esecuzione:  python test/verifica_schema.py   (dalla cartella principale del progetto)
"""
import os
import sqlite3
from datetime import date
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])          # cartella principale del progetto, da qualunque punto si lanci
DB = 'test/prova.db'
if os.path.exists(DB):
    os.remove(DB)
c = sqlite3.connect(DB)
c.execute('PRAGMA foreign_keys=ON')
c.executescript(open('database/schema.sql', encoding='utf-8').read())
x = c.execute

# ------------------------------------------------------------------ dati di prova
RIPRESA, FINE = '2026-11-04', '2027-07-14'
LAV, RIB, NETTO, VAR, CONTAB = 642611.51, 0.10, 587350.68, 100000.0, 150000.0
x("INSERT INTO cantiere VALUES (1,'CD-BI-3-032','Serpentone','Comune di Barano d''Ischia',?,?,?,?,?,?,?,1.0,0.10)",
  (RIPRESA, FINE, LAV, RIB, NETTO, VAR, CONTAB))
ATT = {1: ('2026-11-04', '2026-11-24'), 2: ('2026-11-14', '2026-12-04')}
x("INSERT INTO attivita VALUES (1,1,2,'B','Demolizioni',?,?)", ATT[1])
x("INSERT INTO attivita VALUES (2,1,8,'H','Pulizia fondo canale',?,?)", ATT[2])
# voce: id, attivita, numero, codice, descr, um, q prevista, prezzo, manodopera €/u, tipo, esecutore, MMC
VOCI = {   # attività, quantità prevista, prezzo, manodopera €/u, tipo, MMC   (+ quantità già contabilizzata in RIP)
    32: (1, 553.11, 12.55, 9.75, 'manuale', 0),
    31: (1, 142.01, 336.59, 150.0, 'meccanizzata', 0),
    56: (2, 200.0, 53.21, 45.0, 'manuale', 1),
    101: (1, 3.0, 557.06, 200.0, 'manuale', 0),     # voce di variante (prezzo stimato)
}
RIP = {31: 100.0}                                   # parte della voce 31 già contabilizzata prima della sospensione
for vid, (att, qp, pu, mo, tipo, mmc) in VOCI.items():
    x("INSERT INTO voce_computo VALUES (?,1,?,?,NULL,'voce di prova','u',?,?,?,?,?,'coget',?,?,?)",
      (vid, att, vid, qp, RIP.get(vid, 0.0), pu, mo, tipo, mmc, 'variante' if vid > 100 else 'contratto', 'stima' if vid > 100 else 'computo'))
# mezzo: codice, costo orario della macchina in funzione senza conducente (prezzario), consumo di riferimento l/h
MEZZI = {1: ('MEZ-JCB48Z', 32.54, 4.5), 2: ('MEZ-DAILY', 36.71, 1.5)}
for mid, (cod, ch, cons) in MEZZI.items():
    x("INSERT INTO mezzo VALUES (?,?,'mezzo di prova','tipo','proprieta',?,'prezzario di prova',?,0)", (mid, cod, ch, cons))
# costo orario per qualifica (non la tariffa unica del gestionale)
# Prezzario Campania 2025 (CAM25_RU.E.001.001-003); il tecnico di cantiere è una stima dichiarata
QUAL = {'comune': 25.68, 'qualificato': 28.62, 'specializzato': 30.81, 'tecnico': 33.00}
# composizione reale della squadra di Barano (qualifiche dal gestionale, pseudonimi)
Q_OP = {1: 'specializzato', 2: 'specializzato', 3: 'tecnico', 4: 'comune', 5: 'qualificato', 6: 'specializzato'}
OPERAI = {i: QUAL[q] for i, q in Q_OP.items()}
for oid, q in Q_OP.items():
    x("INSERT INTO operaio(id,codice,qualifica,costo_orario,fonte_costo) VALUES (?,?,?,?,?)",
      (oid, f'Operaio {oid}', q, QUAL[q], 'stima' if q == 'tecnico' else 'prezzario'))
x("INSERT INTO causale_fermo VALUES (1,'GUASTO','Guasto','mezzo'),(2,'METEO','Maltempo','cantiere')")
PAR = {'co2_kg_l': 2.65, 'prezzo_gasolio': 1.80, 'costo_orario_standard': 28.37}
for k, v in PAR.items():
    x("INSERT INTO parametro VALUES (?,?,'prova')", (k, v))
RAPP = {1: '2026-11-05', 2: '2026-11-06', 3: '2026-11-13'}   # il 13/11: giornata persa per maltempo, nessuno in cantiere
for rid, d in RAPP.items():
    x("INSERT INTO rapportino VALUES (?,1,?,?,'reale',NULL)", (rid, d, 'maltempo' if rid == 3 else 'sereno'))
PRES = [(r, o, 8.0) for r in (1, 2) for o in OPERAI]          # nessuna presenza il 13/11
x_many = c.executemany
x_many("INSERT INTO presenza(rapportino_id,operaio_id,ore) VALUES (?,?,?)", PRES)
# produzione: rapportino, voce, quantità, rilavorata, ore-uomo
PROD = [(1, 32, 280.0, 5.0, 46.0), (1, 56, 2.0, 0.0, 2.0), (2, 32, 273.11, 0.0, 40.0), (2, 31, 1.0, 0.0, 2.0),
        (2, 101, 0.9, 0.0, 6.0)]
x_many("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,?,?,?,?)", PROD)
# utilizzo: rapportino, mezzo, ore disponibili, ore lavoro, litri
UTIL = [(1, 1, 8, 6, 25), (1, 2, 8, 1, 0), (2, 1, 8, 8, 30), (3, 1, 0, 0, 0)]   # 13/11: JCB in cantiere, non disponibile
x_many("INSERT INTO utilizzo_mezzo(rapportino_id,mezzo_id,ore_disponibili,ore_lavoro,litri_rifornimento) VALUES (?,?,?,?,?)", UTIL)
FERMI = [(1, 1, 1, 2.0), (2, None, 2, 1.0), (3, None, 2, 8.0)]   # guasto JCB; maltempo 1 h; maltempo giornata intera
x_many("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,?,?,?)", FERMI)
x("INSERT INTO evento_sicurezza VALUES (1,1,'quasi_incidente','Caduta di materiale da una rampa')")
x("INSERT INTO evento_sicurezza VALUES (2,2,'incidente','Contusione lieve durante la movimentazione (dato di prova)')")
# costi: data, categoria, importo, mezzo
# costi importati dal gestionale: data, categoria, importo, mezzo, fonte
COSTI = [('2026-05-28', 'subappalto', 30000.0, None, 'impresus'), ('2026-11-05', 'manodopera', 1104.0, None, 'impresus'),
         ('2026-11-05', 'mezzi', 135.0, 1, 'impresus'), ('2026-11-05', 'mezzi', 29.0, 2, 'impresus'),
         ('2026-11-05', 'logistica_insulare', 54.8, None, 'impresus'), ('2026-11-06', 'manodopera', 1104.0, None, 'impresus'),
         ('2026-11-20', 'generali', 1000.0, None, 'impresus')]
x_many("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,mezzo_id,fonte) VALUES (1,?,?,'prova',?,?,?)", COSTI)
# costi calcolati dalla piattaforma a partire dai rapportini (come farà il back-end)
x("""INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte)
     SELECT 1, r.data, 'manodopera', 'ore per qualifica', SUM(p.ore*o.costo_orario), 'calcolato'
     FROM presenza p JOIN operaio o ON o.id=p.operaio_id JOIN rapportino r ON r.id=p.rapportino_id GROUP BY r.data""")
x("""INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,mezzo_id,fonte)
     SELECT 1, r.data, 'mezzi', 'ore effettive',
            u.ore_lavoro*(m.costo_orario_riferimento - m.consumo_orario_scheda*(SELECT valore FROM parametro WHERE chiave='prezzo_gasolio'))
            + u.litri_rifornimento*(SELECT valore FROM parametro WHERE chiave='prezzo_gasolio'), m.id, 'calcolato'
     FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id JOIN rapportino r ON r.id=u.rapportino_id
     WHERE u.ore_lavoro>0 OR u.litri_rifornimento>0""")
# consegne dei materiali: data, documento, voce, quantità, prezzo, rapportino d'uso, costo già registrato
CONS = [('2026-11-04', 'D1', 31, 5.0, 2.30, 2, 1), ('2026-11-05', 'D2', 101, 85.0, 18.0, 2, 0),
        ('2026-11-05', 'D2', 32, 30.0, None, 1, 0), ('2026-11-06', 'D3', None, 2.0, 5.62, None, 1)]
x_many("""INSERT INTO consegna_materiale(cantiere_id,data,fornitore,tipo_documento,documento,articolo,categoria,unita_misura,
          quantita,prezzo_unitario,voce_id,rapportino_id,costo_registrato) VALUES (1,?,'Fornitore A','DDT',?,'prova','materiale','u',?,?,?,?,?)""",
       [(d, doc, q, p, v, r, reg) for d, doc, v, q, p, r, reg in CONS])
# il costo dei materiali già registrati arriva dal gestionale (una sola volta)
x_many("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?, 'materiali','prova',?, 'impresus')",
       [('2026-11-04', 11.5), ('2026-11-06', 11.24)])
COSTI += [('2026-11-04', 'materiali', 11.5, None, 'impresus'), ('2026-11-06', 'materiali', 11.24, None, 'impresus')]
x("INSERT INTO sal VALUES (1,1,1,'2026-05-28',50000)")
RIF = [('17 09 04', 15, 'R13'), ('17 05 04', 10, 'D1'), ('17 04 05', 1, 'R13'), ('17 09 04', 5, 'D1')]
x_many("INSERT INTO rifiuto(cantiere_id,data,codice_eer,tonnellate,operazione,destinazione,fonte) VALUES (1,'2026-11-06',?,?,?,'isola','reale')", RIF)
c.commit()

# ------------------------------------------------------------------ calcolo indipendente in Python
P = {v: VOCI[v][2] for v in VOCI}
k = 1 - RIB
val = lambda q, v: q * P[v] * k
exp = {}
exp['K01_giorno1'] = sum(val(q, v) for r, v, q, rl, h in PROD if r == 1)
exp['K02_voce32_indice'] = (sum(q for r, v, q, rl, h in PROD if v == 32) / sum(h for r, v, q, rl, h in PROD if v == 32)) / (PAR['costo_orario_standard'] / VOCI[32][3])
exp['K03_JCB'] = sum(u[3] for u in UTIL if u[1] == 1) / sum(u[2] for u in UTIL if u[1] == 1)
ore_pres = sum(h for _, _, h in PRES)
ore_fermo_sq = sum(f[3] * sum(1 for p in PRES if p[0] == f[0]) for f in FERMI if f[1] is None)
# disponibilità di cantiere: ore di turno pianificate (8 h per giorno lavorativo con rapportino) meno ore di fermo di cantiere
ore_turno = 8 * len(RAPP)
A = (ore_turno - sum(f[3] for f in FERMI if f[1] is None)) / ore_turno
ore_std = sum(q * VOCI[v][3] / PAR['costo_orario_standard'] for r, v, q, rl, h in PROD)
Pr = min(1.0, ore_std / (ore_pres - ore_fermo_sq))
Q = sum((q - rl) * P[v] for r, v, q, rl, h in PROD) / sum(q * P[v] for r, v, q, rl, h in PROD)
exp['K04_OEE'] = A * Pr * Q
costo_h_mezzo = {m: MEZZI[m][1] - MEZZI[m][2] * PAR['prezzo_gasolio'] for m in MEZZI}   # macchina ferma: senza carburante
exp['K05_GUASTO'] = sum(f[3] * costo_h_mezzo[f[1]] for f in FERMI if f[2] == 1)
exp['K05_METEO'] = sum(f[3] * (sum(OPERAI[p[1]] for p in PRES if p[0] == f[0]) + sum(costo_h_mezzo[u[1]] for u in UTIL if u[0] == f[0])) for f in FERMI if f[2] == 2)
litri = sum(u[4] for u in UTIL)
exp['K06_l_per_1000'] = litri / (sum(val(q, v) for r, v, q, rl, h in PROD) / 1000)
exp['K06_CO2'] = litri * PAR['co2_kg_l']
exp['K07'] = sum(rl for *_, rl, h in [(p[0], p[1], p[2], p[3], p[4]) for p in PROD]) / sum(p[2] for p in PROD)
BAC = LAV * k + VAR - CONTAB
d = lambda s: date.fromisoformat(s)
oggi = d('2026-11-12')
frac = lambda a: max(0.0, min(1.0, (oggi - d(ATT[a][0])).days / (d(ATT[a][1]) - d(ATT[a][0])).days))
resid = lambda v: (VOCI[v][1] - RIP.get(v, 0.0)) * VOCI[v][2]          # valore residuo della voce alla ripresa
exp['K09_PV'] = BAC * sum(resid(v) * frac(VOCI[v][0]) for v in VOCI) / sum(resid(v) for v in VOCI)
exp['K09_EV'] = sum((q - rl) * P[v] * k for r, v, q, rl, h in PROD)
# costi calcolati, ricostruiti in Python in modo indipendente
CALC = []
for r, d_ in RAPP.items():
    imp = sum(h * OPERAI[o] for rr, o, h in PRES if rr == r)
    if imp:
        CALC.append((d_, 'manodopera', imp, None, 'calcolato'))
for r, m, hd, hl, l in UTIL:
    if hl > 0 or l > 0:
        CALC.append((RAPP[r], 'mezzi', hl * (MEZZI[m][1] - MEZZI[m][2] * PAR['prezzo_gasolio']) + l * PAR['prezzo_gasolio'], m, 'calcolato'))
TUTTI = COSTI + CALC
effettivo = lambda c: c[1] != 'generali' and not (c[4] == 'impresus' and c[1] in ('manodopera', 'mezzi'))
exp['K09_AC'] = sum(c[2] for c in TUTTI if effettivo(c) and c[0] >= RIPRESA)
exp['K09_MARGINE'] = exp['K09_EV'] - exp['K09_AC']
exp['K09_MARGINE_PCT'] = exp['K09_MARGINE'] / exp['K09_EV']
# costo unitario della voce 32: manodopera al costo medio della squadra del giorno, quota dei mezzi del giorno
# in proporzione alle ore-uomo della voce, materiali collegati alla voce con prezzo noto
def cu(voce):
    tot = 0.0
    for r, v, q, rl, h in PROD:
        if v != voce: continue
        pres = [(o, hh) for rr, o, hh in PRES if rr == r]
        ore_g = sum(hh for _, hh in pres)
        medio = sum(hh * OPERAI[o] for o, hh in pres) / ore_g
        mezzi_g = sum(c[2] for c in CALC if c[1] == 'mezzi' and c[0] == RAPP[r])
        tot += h * medio + mezzi_g * h / ore_g
    tot += sum(q * p for d, doc, vv, q, p, rr, reg in CONS if vv == voce and p is not None)
    return tot / sum(q for r, v, q, rl, h in PROD if v == voce)
exp['K02_costo_unitario_32'] = cu(32)
exp['K02_costo_unitario_101'] = cu(101)
exp['K09_SPI'] = exp['K09_EV'] / exp['K09_PV']
exp['K09_CPI'] = exp['K09_EV'] / exp['K09_AC']
durata = (d(FINE) - d(RIPRESA)).days
ritardo = max(0, round(durata / exp['K09_SPI']) - durata)
exp['K10_giorni_contrattuali'] = durata
exp['K10_penale'] = min(ritardo * (NETTO + VAR) / 1000, 0.10 * (NETTO + VAR))
# KPI 10 – previsione dei costi, in forma algebrica diversa da quella del back-end: costo a finire = BAC × AC / EV
# (il residuo costa quanto è costato finora ogni euro prodotto); margine stimato a fine lavori = BAC − costo a finire
exp['K10_costo_a_finire'] = BAC * exp['K09_AC'] / exp['K09_EV']
exp['K10_margine_finale'] = BAC - exp['K10_costo_a_finire']
exp['K11_costo_mezzi'] = sum(c[2] for c in CALC if c[1] == 'mezzi')
exp['K11_ogni_100'] = exp['K11_costo_mezzi'] / sum(val(q, v) for r, v, q, rl, h in PROD) * 100
exp['K12'] = sum(t for e, t, o in RIF if e != '17 05 04' and o.startswith('R')) / sum(t for e, t, o in RIF if e != '17 05 04')
exp['K13'] = sum(c[2] for c in TUTTI if c[1] == 'logistica_insulare') / sum(c[2] for c in TUTTI if effettivo(c))
giorni_lavorati = {r for r, o, h in PRES}                     # giornate con la squadra presente
exp['K14'] = len(giorni_lavorati - {2}) / len(giorni_lavorati)  # il rapportino 2 ha un infortunio (dato di prova)
exp['K15'] = sum(h for r, v, q, rl, h in PROD if VOCI[v][5] == 1) / ore_pres

# ------------------------------------------------------------------ interrogazioni SQL del back-end
par = "(SELECT valore FROM parametro WHERE chiave='{}')".format
K = "(1-(SELECT ribasso FROM cantiere WHERE id=1))"
SQL = {
'K01_giorno1': f"""SELECT SUM(p.quantita*v.prezzo_unitario)*{K} FROM produzione p JOIN voce_computo v ON v.id=p.voce_id
    JOIN rapportino r ON r.id=p.rapportino_id WHERE r.data='2026-11-05'""",
'K02_voce32_indice': f"""SELECT (SUM(p.quantita)/SUM(p.ore_uomo)) / ({par('costo_orario_standard')}/v.manodopera_unitaria)
    FROM produzione p JOIN voce_computo v ON v.id=p.voce_id WHERE v.numero=32""",
'K03_JCB': """SELECT SUM(u.ore_lavoro)/SUM(u.ore_disponibili) FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id
    WHERE m.codice='MEZ-JCB48Z'""",
'K04_OEE': f"""WITH turno AS (SELECT 8.0*COUNT(*) h FROM rapportino),
    fc AS (SELECT IFNULL(SUM(ore),0) h FROM fermo WHERE mezzo_id IS NULL),
    pres AS (SELECT SUM(ore) h FROM presenza),
    fs AS (SELECT IFNULL(SUM(f.ore*(SELECT COUNT(*) FROM presenza p WHERE p.rapportino_id=f.rapportino_id)),0) h
           FROM fermo f WHERE f.mezzo_id IS NULL),
    pr AS (SELECT SUM(p.quantita*v.manodopera_unitaria/{par('costo_orario_standard')}) hstd,
                  SUM((p.quantita-p.quantita_rilavorata)*v.prezzo_unitario) vok, SUM(p.quantita*v.prezzo_unitario) vtot
           FROM produzione p JOIN voce_computo v ON v.id=p.voce_id)
    SELECT ((turno.h-fc.h)/turno.h) * MIN(1.0, pr.hstd/(pres.h-fs.h)) * (pr.vok/pr.vtot) FROM turno, fc, pres, fs, pr""",
'K05_GUASTO': f"""SELECT SUM(f.ore*(m.costo_orario_riferimento - m.consumo_orario_scheda*{par('prezzo_gasolio')})) FROM fermo f
    JOIN causale_fermo cf ON cf.id=f.causale_id JOIN mezzo m ON m.id=f.mezzo_id WHERE cf.codice='GUASTO'""",
'K05_METEO': f"""SELECT SUM(f.ore*(
      (SELECT IFNULL(SUM(o.costo_orario),0) FROM presenza p JOIN operaio o ON o.id=p.operaio_id WHERE p.rapportino_id=f.rapportino_id)
    + (SELECT IFNULL(SUM(m.costo_orario_riferimento - m.consumo_orario_scheda*{par('prezzo_gasolio')}),0) FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id
       WHERE u.rapportino_id=f.rapportino_id)))
    FROM fermo f JOIN causale_fermo cf ON cf.id=f.causale_id WHERE cf.codice='METEO'""",
'K06_l_per_1000': f"""SELECT (SELECT SUM(litri_rifornimento) FROM utilizzo_mezzo) /
    ((SELECT SUM(p.quantita*v.prezzo_unitario)*{K} FROM produzione p JOIN voce_computo v ON v.id=p.voce_id)/1000)""",
'K06_CO2': f"SELECT SUM(litri_rifornimento)*{par('co2_kg_l')} FROM utilizzo_mezzo",
'K07': "SELECT SUM(quantita_rilavorata)/SUM(quantita) FROM produzione",
'K09_PV': f"""WITH c AS (SELECT importo_lavori_computo*(1-ribasso)+importo_variante_netto-valore_contabilizzato_ripresa bac FROM cantiere WHERE id=1),
    f AS (SELECT SUM((v.quantita_prevista-v.quantita_ripresa)*v.prezzo_unitario*MAX(0.0,MIN(1.0,
              (julianday('2026-11-12')-julianday(a.inizio_previsto))/(julianday(a.fine_prevista)-julianday(a.inizio_previsto)))))
              / SUM((v.quantita_prevista-v.quantita_ripresa)*v.prezzo_unitario) frac
          FROM voce_computo v JOIN attivita a ON a.id=v.attivita_id)
    SELECT c.bac*f.frac FROM c, f""",
'K09_EV': f"""SELECT SUM((p.quantita-p.quantita_rilavorata)*v.prezzo_unitario)*{K} FROM produzione p
    JOIN voce_computo v ON v.id=p.voce_id JOIN rapportino r ON r.id=p.rapportino_id
    WHERE r.data >= (SELECT data_ripresa FROM cantiere WHERE id=1)""",
'K09_AC': """SELECT SUM(importo) FROM costo WHERE categoria<>'generali'
    AND NOT (fonte='impresus' AND categoria IN ('manodopera','mezzi'))
    AND data >= (SELECT data_ripresa FROM cantiere WHERE id=1)""",
'K02_costo_unitario_32': None, 'K02_costo_unitario_101': None,
'K11_costo_mezzi': f"""SELECT SUM(u.ore_lavoro*(m.costo_orario_riferimento - m.consumo_orario_scheda*{par('prezzo_gasolio')})
    + u.litri_rifornimento*{par('prezzo_gasolio')}) FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id""",
'K10_giorni_contrattuali': "SELECT julianday(data_fine_contrattuale)-julianday(data_ripresa) FROM cantiere WHERE id=1",
'K11_ogni_100': f"""SELECT (SELECT SUM(u.ore_lavoro*(m.costo_orario_riferimento - m.consumo_orario_scheda*{par('prezzo_gasolio')})
    + u.litri_rifornimento*{par('prezzo_gasolio')}) FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id) * 100
    / (SELECT SUM(p.quantita*v.prezzo_unitario)*{K} FROM produzione p JOIN voce_computo v ON v.id=p.voce_id)""",
'K12': """SELECT SUM(CASE WHEN operazione LIKE 'R%' THEN tonnellate ELSE 0 END)/SUM(tonnellate)
    FROM rifiuto WHERE codice_eer<>'17 05 04'""",
'K13': """SELECT SUM(CASE WHEN categoria='logistica_insulare' THEN importo ELSE 0 END)
    / SUM(CASE WHEN categoria<>'generali' AND NOT (fonte='impresus' AND categoria IN ('manodopera','mezzi')) THEN importo ELSE 0 END)
    FROM costo""",
'K14': """SELECT 1.0*SUM(NOT EXISTS(SELECT 1 FROM evento_sicurezza e WHERE e.rapportino_id=r.id AND e.tipo='incidente'))/COUNT(*)
    FROM rapportino r WHERE EXISTS(SELECT 1 FROM presenza p WHERE p.rapportino_id=r.id)""",
'K15': """SELECT (SELECT SUM(p.ore_uomo) FROM produzione p JOIN voce_computo v ON v.id=p.voce_id WHERE v.movimentazione_manuale=1)
    / (SELECT SUM(ore) FROM presenza)""",
}
CU = """WITH g AS (SELECT r.id rid, SUM(p.ore) ore, SUM(p.ore*o.costo_orario) mo FROM rapportino r
                JOIN presenza p ON p.rapportino_id=r.id JOIN operaio o ON o.id=p.operaio_id GROUP BY r.id),
     m AS (SELECT r.id rid, IFNULL(SUM(c.importo),0) mezzi FROM rapportino r
           LEFT JOIN costo c ON c.data=r.data AND c.categoria='mezzi' AND c.fonte='calcolato' GROUP BY r.id),
     lav AS (SELECT SUM(pr.ore_uomo*g.mo/g.ore + m.mezzi*pr.ore_uomo/g.ore) eur, SUM(pr.quantita) q
             FROM produzione pr JOIN voce_computo v ON v.id=pr.voce_id JOIN g ON g.rid=pr.rapportino_id
             JOIN m ON m.rid=pr.rapportino_id WHERE v.numero=:n),
     mat AS (SELECT IFNULL(SUM(cm.quantita*cm.prezzo_unitario),0) eur FROM consegna_materiale cm
             JOIN voce_computo v ON v.id=cm.voce_id WHERE v.numero=:n AND cm.prezzo_unitario IS NOT NULL)
     SELECT (lav.eur+mat.eur)/lav.q FROM lav, mat"""
got = {key: c.execute(s).fetchone()[0] for key, s in SQL.items() if s}
got['K02_costo_unitario_32'] = c.execute(CU, {'n': 32}).fetchone()[0]
got['K02_costo_unitario_101'] = c.execute(CU, {'n': 101}).fetchone()[0]
# KPI derivati (calcolati nel back-end in Python a partire dai valori SQL)
got['K09_SPI'] = got['K09_EV'] / got['K09_PV']
got['K09_CPI'] = got['K09_EV'] / got['K09_AC']
got['K09_MARGINE'] = got['K09_EV'] - got['K09_AC']
got['K09_MARGINE_PCT'] = got['K09_MARGINE'] / got['K09_EV']
rit = max(0, round(got['K10_giorni_contrattuali'] / got['K09_SPI']) - got['K10_giorni_contrattuali'])
got['K10_penale'] = min(rit * (NETTO + VAR) / 1000, 0.10 * (NETTO + VAR))
bac_sql = c.execute("SELECT importo_lavori_computo*(1-ribasso)+importo_variante_netto-valore_contabilizzato_ripresa FROM cantiere").fetchone()[0]
got['K10_costo_a_finire'] = got['K09_AC'] + (bac_sql - got['K09_EV']) / got['K09_CPI']     # formula del back-end
got['K10_margine_finale'] = bac_sql - got['K10_costo_a_finire']

ok = True
print(f"{'KPI':28}{'SQL':>16}{'Python':>16}  esito")
for key in exp:
    a, b = got[key], exp[key]
    good = abs(a - b) <= 1e-6 * max(1, abs(b))
    ok &= good
    print(f"{key:28}{a:16.4f}{b:16.4f}  {'ok' if good else 'DIVERSO'}")

# ------------------------------------------------------------------ vincoli che devono rifiutare dati incoerenti
print('\nVincoli:')
cattivi = {
    'ore lavoro > ore disponibili': "INSERT INTO utilizzo_mezzo(rapportino_id,mezzo_id,ore_disponibili,ore_lavoro) VALUES (2,2,8,9)",
    'ore operaio > 12': "INSERT INTO presenza(rapportino_id,operaio_id,ore) VALUES (1,1,15)",
    'causale inesistente': "INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (1,1,99,1)",
    'fermo di mezzo senza mezzo': "INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (1,NULL,1,1)",
    'fermo di cantiere con mezzo': "INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (1,1,2,1)",
    'secondo rapportino stesso giorno': "INSERT INTO rapportino VALUES (9,1,'2026-11-05',NULL,'reale',NULL)",
    'categoria di costo non prevista': "INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,'2026-11-05','pranzo','x',1,'impresus')",
    'sospensione con date invertite': "INSERT INTO sospensione VALUES (1,1,'2026-11-04','2026-08-04','prova')",
    'qualifica non prevista': "INSERT INTO operaio(id,codice,qualifica,costo_orario) VALUES (9,'Operaio 9','apprendista',20)",
    'costo orario nullo o negativo': "INSERT INTO operaio(id,codice,qualifica,costo_orario) VALUES (9,'Operaio 9','comune',0)",
    'voce di contratto numerata come variante': "INSERT INTO voce_computo(cantiere_id,numero,descrizione,unita_misura,quantita_prevista,prezzo_unitario) VALUES (1,150,'x','m2',1,1)",
    'consegna con quantità nulla': "INSERT INTO consegna_materiale(cantiere_id,data,fornitore,tipo_documento,documento,articolo,categoria,unita_misura,quantita) VALUES (1,'2026-11-05','Fornitore A','DDT','D9','x','materiale','u',0)",
    'consegna con categoria non prevista': "INSERT INTO consegna_materiale(cantiere_id,data,fornitore,tipo_documento,documento,articolo,categoria,unita_misura,quantita) VALUES (1,'2026-11-05','Fornitore A','DDT','D9','x','vario','u',1)",
    'quantità alla ripresa oltre la prevista': "INSERT INTO voce_computo(cantiere_id,numero,descrizione,unita_misura,quantita_prevista,quantita_ripresa,prezzo_unitario) VALUES (1,40,'x','m2',1,2,1)",
    'stessa voce due volte nel computo': "INSERT INTO voce_computo(cantiere_id,numero,descrizione,unita_misura,quantita_prevista,prezzo_unitario) VALUES (1,32,'x','m2',1,1)",
    'mezzo senza costo orario': "INSERT INTO mezzo VALUES (9,'MEZ-X','x','tipo','proprieta',0,'x',1,0)",
}
for nome, s in cattivi.items():
    try:
        x(s)
        ok = False
        print(f"  NON RIFIUTATO  {nome}")
    except sqlite3.DatabaseError as e:
        print(f"  rifiutato      {nome}  ({str(e)[:55]})")
c.rollback()
n_tab = c.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
print(f'\nTabelle nello schema: {n_tab}')
ok &= n_tab == 20
print('ESITO:', 'TUTTO OK' if ok else 'ERRORI')
