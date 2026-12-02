"""Crea il database del prototipo e carica la baseline e i dati reali (pseudonimizzati).
Uso: python database/crea_database.py   (dalla cartella principale del progetto) -> database/pw30.db
I dati simulati si aggiungono dopo, con generatore/genera.py."""
import csv, os, sqlite3, sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
DB = BASE / 'pw30.db'
leggi = lambda nome: list(csv.DictReader(open(nome, encoding='utf-8')))
num = lambda s: None if s in ('', None) else float(s)

PARAMETRI = [  # chiave, valore, descrizione (fonte)
    ('prezzo_gasolio', 1.80, 'gasolio, €/l IVA esclusa: prezzo medio self MIMIT del 19/11/2026 (2,202 €/l) / 1,22'),
    ('co2_kg_l', 2.65, 'kg di CO2 per litro di gasolio (MASE-ISPRA, parametri standard nazionali)'),
    ('costo_orario_standard', 28.37, 'media delle tre qualifiche del Prezzario Campania 2025, solo per le ore standard'),
    ('ore_turno', 8, 'ore di turno pianificate per giorno lavorativo'),
    ('stagione_inizio', 601, 'inizio della stagione balneare (MMGG)'),
    ('stagione_fine', 930, 'fine della stagione balneare (MMGG)'),
    ('quota_subappalto', 0.80, 'costo del subappalto in rapporto al valore di contratto delle voci affidate (stima)'),
    ('soglia_consumo', 0.15, 'scostamento del consumo orario dalla scheda oltre cui si apre un\'anomalia'),
    ('ore_manutenzione', 250, 'ore di lavoro di un mezzo tra due manutenzioni programmate (promemoria tra le anomalie)'),
    ('maggiorazione_straordinario', 0.35, 'maggiorazione delle ore di sabato (straordinario diurno, CCNL Edilizia Industria), '
     'applicata per prudenza all\'intero costo orario'),
    ('scenario_stress', 0, '1 = scenario di stress (ipotetico), 0 = scenario principale'),
]
CAUSALI = [('GUASTO', 'Guasto del mezzo', 'mezzo'), ('MANUTENZIONE', 'Manutenzione programmata', 'mezzo'),
           ('OPERATORE', 'Mancanza dell\'operatore', 'mezzo'), ('METEO', 'Maltempo o allerta meteo', 'cantiere'),
           ('TURISMO', 'Interferenza con la stagione turistica', 'cantiere'), ('TRAGHETTO', 'Collegamento marittimo sospeso', 'cantiere'),
           ('RIFIUTI', 'Impossibilità di allontanare i rifiuti', 'cantiere'), ('DISPOSIZIONI', 'Attesa di disposizioni o di contabilità', 'cantiere')]


def categoria_costo(r):
    """Normalizza le categorie del gestionale (Fase 3, tabella delle regole dell'importatore)."""
    tf, cat, ris = r['tipo_fornitore'], r['categoria_gestionale'], r['risorsa']
    if tf == 'subappalto': return 'subappalto'
    if tf == 'costi generali': return 'generali'
    if tf in ('trasporto marittimo', 'struttura ricettiva (isola)', 'noleggio veicoli (isola)', 'vitto in trasferta') \
            or ris == 'gasolio per auto a noleggio': return 'logistica_insulare'
    if tf == 'personale proprio': return 'manodopera'
    if tf in ('mezzi propri', 'distributore di carburante (isola)', 'ricambi e lubrificanti (isola)') or 'gasolio' in ris: return 'mezzi'
    if tf == 'noleggio servizi igienici': return 'noleggi'
    if tf in ('garanzie e assicurazioni', 'utenze', 'laboratorio di analisi'): return 'altro'
    if cat == 'Materiali': return 'materiali'
    raise ValueError(r)


def svuota(c):
    """Elimina tutte le viste, i trigger e le tabelle di un database esistente, lasciando il file al suo posto."""
    c.execute('PRAGMA foreign_keys=OFF')
    oggetti = c.execute("""SELECT type, name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'
                            AND type IN ('view', 'trigger', 'table') ORDER BY CASE type WHEN 'view' THEN 0 WHEN 'trigger' THEN 1 ELSE 2 END""").fetchall()
    for tipo, nome in oggetti:
        c.execute(f'DROP {tipo.upper()} IF EXISTS "{nome}"')
    c.commit()


def crea(percorso=DB):
    c = sqlite3.connect(percorso)
    svuota(c)            # non si cancella il file: su Windows fallirebbe se un'altra connessione lo tiene aperto
    c.execute('PRAGMA foreign_keys=ON')
    c.executescript(open(BASE / 'schema.sql', encoding='utf-8').read())
    x = c.execute
    # ---------------------------------------------------------------- anagrafiche
    x("""INSERT INTO cantiere VALUES (1,'CD-BI-3-032','Serpentone – messa in sicurezza della scala di accesso alla spiaggia dei Maronti',
         'Comune di Barano d''Ischia','2026-11-04','2027-07-14',642611.51,0.10,587350.68,100000,138000,1.0,0.10)""")
    for a in leggi(BASE / 'baseline' / 'attivita.csv'):
        x("INSERT INTO attivita VALUES (?,1,?,?,?,?,?)", (int(a['numero']), int(a['numero']), a['codice'], a['descrizione'],
                                                          a['inizio_previsto'], a['fine_prevista']))
    for v in leggi(BASE / 'baseline' / 'voci.csv'):
        x("""INSERT INTO voce_computo(id,cantiere_id,attivita_id,numero,codice_prezzario,descrizione,unita_misura,quantita_prevista,
             quantita_ripresa,prezzo_unitario,manodopera_unitaria,tipo_lavorazione,esecutore,movimentazione_manuale,origine,fonte_prezzo)
             VALUES (?,1,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
          (int(v['numero']), int(v['attivita']), int(v['numero']), v['codice'], v['descrizione'], v['um'], float(v['quantita_prevista']),
           float(v['quantita_ripresa']), float(v['prezzo_unitario']), float(v['manodopera_unitaria']), v['tipo_lavorazione'],
           v['esecutore'], int(v['movimentazione_manuale']), v['origine'], v['fonte_prezzo']))
    MEZZO = {}
    for i, m in enumerate(leggi(BASE / 'baseline' / 'mezzi.csv'), 1):
        MEZZO[m['codice']] = i
        x("INSERT INTO mezzo VALUES (?,?,?,?,?,?,?,?,?)",
          (i, m['codice'], m['descrizione'], m['tipo'], m['titolo'], float(m['costo_orario_riferimento']), m['fonte_costo'],
           float(m['consumo_orario_scheda']), int(m['telematica'])))
    OPERAIO = {}
    for i, o in enumerate(leggi(BASE / 'dati_reali' / 'operai.csv'), 1):
        OPERAIO[o['codice']] = i
        x("INSERT INTO operaio(id,codice,qualifica,mansione,costo_orario,fonte_costo) VALUES (?,?,?,?,?,?)",
          (i, o['codice'], o['qualifica'], o['mansione'], float(o['costo_orario']), o['fonte_costo']))
    for i, (cod, d, amb) in enumerate(CAUSALI, 1):
        x("INSERT INTO causale_fermo VALUES (?,?,?,?)", (i, cod, d, amb))
    CAUSALE = {cod: i for i, (cod, _, _) in enumerate(CAUSALI, 1)}
    c.executemany("INSERT INTO parametro VALUES (?,?,?)", PARAMETRI)
    x("INSERT INTO sospensione VALUES (1,1,'2026-08-04','2026-11-03','interferenze con gli stabilimenti balneari (verbale del 04/08/2026)')")
    # SAL reali emessi prima della ripresa (registro di contabilità), importi dei singoli SAL netti del ribasso:
    # cumulati 68.000 / 119.000 / 138.000 €. I SAL successivi rientrano nella proiezione (generatore).
    c.executemany("INSERT INTO sal VALUES (?,1,?,?,?)", [(1, 1, '2026-06-09', 68000), (2, 2, '2026-07-07', 51000), (3, 3, '2026-09-10', 19000)])
    # ---------------------------------------------------------------- rapportini reali
    RAPP = {}
    for i, r in enumerate(leggi(BASE / 'dati_reali' / 'rapportini_reali.csv'), 1):
        RAPP[r['data']] = i
        x("INSERT INTO rapportino VALUES (?,1,?,?,'reale',?)", (i, r['data'], r['meteo'], r['note'] or None))
        if int(r['n_operai']) == 0:          # giornata persa: fermo di cantiere di 8 ore con la sua causale
            x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,NULL,?,8)", (i, CAUSALE['METEO']))
    for p in leggi(BASE / 'dati_reali' / 'presenze_reali.csv'):
        x("INSERT INTO presenza(rapportino_id,operaio_id,ore) VALUES (?,?,?)", (RAPP[p['data']], OPERAIO[p['operaio']], float(p['ore'])))
    for p in leggi(BASE / 'dati_reali' / 'produzione_reale.csv'):
        x("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,?,?,0,?)",
          (RAPP[p['data']], int(p['voce']), float(p['quantita']), float(p['ore_uomo'])))
    for m in leggi(BASE / 'dati_reali' / 'mezzi_reali.csv'):
        x("INSERT INTO utilizzo_mezzo(rapportino_id,mezzo_id,ore_disponibili,ore_lavoro,litri_rifornimento) VALUES (?,?,?,?,?)",
          (RAPP[m['data']], MEZZO[m['mezzo']], float(m['ore_disponibili']), float(m['ore_lavoro']), float(m['litri'])))
    # ---------------------------------------------------------------- costi dal gestionale
    for r in leggi(BASE / 'dati_reali' / 'movimenti_gestionale.csv'):
        cat = categoria_costo(r)
        mezzo = {'autocarro Iveco Stralis 26 t con gru': 'MEZ-STRALIS', 'autocarro Iveco Daily (1)': 'MEZ-DAILY',
                 'autocarro Iveco Daily (2)': 'MEZ-DAILYGRU', 'miniescavatore JCB 48Z': 'MEZ-JCB48Z', 'minipala Gehl': 'MEZ-GEHL'}.get(r['risorsa'])
        x("""INSERT INTO costo(cantiere_id,data,categoria,categoria_origine,descrizione,quantita,unita_misura,importo,mezzo_id,operaio_id,fonte)
             VALUES (1,?,?,?,?,?,?,?,?,?,'impresus')""",
          (r['data'], cat, r['categoria_gestionale'], r['risorsa'], float(r['quantita']), r['um'], float(r['importo']),
           MEZZO.get(mezzo), OPERAIO.get(r['codice_risorsa'])))
    # ---------------------------------------------------------------- consegne dei materiali
    VOCE_DA_TESTO = {'risanamento cls (voce 47)': 47, 'intonaco (V2 variante)': 102, 'intonaco rustico (V2 variante)': 102,
                     'rinforzo piani di riposo (V1 variante)': 101, 'casseratura piani di riposo': 101, 'solaio (voce 42)': 42}
    USO = {'D1': '2026-11-11', 'D2': None, 'D3': '2026-11-19', 'D6': '2026-11-20', 'D7': '2026-11-23', 'D8': '2026-11-04'}
    TIPO = {'DDT': 'DDT', 'fattura': 'fattura', 'proforma': 'proforma'}
    for d in leggi(BASE / 'dati_reali' / 'ddt_materiali.csv'):
        uso = USO.get(d['documento'])
        x("""INSERT INTO consegna_materiale(cantiere_id,data,fornitore,tipo_documento,documento,articolo,categoria,unita_misura,quantita,
             prezzo_unitario,voce_id,rapportino_id,costo_registrato) VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?)""",
          (d['data_documento'], d['fornitore'], TIPO[d['tipo_documento']], d['documento'], d['articolo'], d['categoria'], d['um'],
           float(d['quantita']), num(d['prezzo_unitario']), VOCE_DA_TESTO.get(d['lavorazione_collegata']),
           RAPP.get(uso) if uso else None, 1 if d['costo_nel_gestionale'] == 'si' else 0))
    # ---------------------------------------------------------------- trasferta: pernottamenti e vitto dal registro dell'ufficio
    # (dati aggregati per giorno, senza nomi: 20 € a notte per operaio dal lunedì al giovedì, 50 € di vitto al giorno)
    for t in leggi(BASE / 'dati_reali' / 'trasferta_reale.csv'):
        x("""INSERT INTO costo(cantiere_id,data,categoria,categoria_origine,descrizione,quantita,unita_misura,importo,fonte)
             VALUES (1,?,'logistica_insulare','registro trasferta','pernottamenti della squadra sull''isola',?,'notti',?,'registro')""",
          (t['data'], int(t['presenti']), float(t['pernottamenti'])))
        x("""INSERT INTO costo(cantiere_id,data,categoria,categoria_origine,descrizione,importo,fonte)
             VALUES (1,?,'logistica_insulare','registro trasferta','vitto della squadra in trasferta',?,'registro')""", (t['data'], float(t['vitto'])))
    # ---------------------------------------------------------------- rifiuti (formulari)
    for f in leggi(BASE / 'dati_reali' / 'rifiuti_fir.csv'):
        x("INSERT INTO rifiuto(cantiere_id,data,numero_fir,codice_eer,tonnellate,operazione,destinazione,mezzo_id,fonte) VALUES (1,?,?,?,?,?,?,?,'reale')",
          (f['data'], f['formulario'], f['codice_eer'], float(f['tonnellate']), f['operazione'], f['destinazione'], MEZZO[f['mezzo']]))
    c.commit()
    return c


def costi_calcolati(c, giorno=None):
    """Genera le righe di costo 'calcolato' dai rapportini: manodopera per qualifica sulle ore di presenza (il sabato con la
    maggiorazione dello straordinario); mezzi alle ore
    di lavoro × quota oraria senza carburante (costo orario da prezzario − consumo di riferimento × prezzo del gasolio)
    + litri effettivamente riforniti × prezzo del gasolio. A consumo di riferimento coincide con il costo orario del prezzario.
    Senza argomenti ricalcola tutto; con giorno='AAAA-MM-GG' solo quel giorno (nuovo rapportino)."""
    da = giorno
    filtro = "AND r.data = :da" if da else ""
    c.execute(f"DELETE FROM costo WHERE fonte='calcolato' {'AND data = :da' if da else ''}", {'da': da})
    c.execute(f"""INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,operaio_id,fonte)
        SELECT 1, r.data, 'manodopera', 'ore per qualifica',
               SUM(p.ore*o.costo_orario*(CASE WHEN strftime('%w', r.data) IN ('0','6') THEN 1+s.m ELSE 1 END)), NULL, 'calcolato'
        FROM presenza p JOIN operaio o ON o.id=p.operaio_id JOIN rapportino r ON r.id=p.rapportino_id,
             (SELECT valore m FROM parametro WHERE chiave='maggiorazione_straordinario') s
        WHERE 1=1 {filtro} GROUP BY r.data""", {'da': da})
    c.execute(f"""INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,mezzo_id,fonte)
        SELECT 1, r.data, 'mezzi', 'ore effettive', u.ore_lavoro*(m.costo_orario_riferimento - m.consumo_orario_scheda*g.p)
               + u.litri_rifornimento*g.p, m.id, 'calcolato'
        FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id JOIN rapportino r ON r.id=u.rapportino_id,
             (SELECT valore p FROM parametro WHERE chiave='prezzo_gasolio') g
        WHERE (u.ore_lavoro>0 OR u.litri_rifornimento>0) {filtro}""", {'da': da})
    c.commit()


if __name__ == '__main__':
    c = crea()
    costi_calcolati(c)
    for t in ('voce_computo', 'attivita', 'mezzo', 'operaio', 'rapportino', 'presenza', 'produzione', 'utilizzo_mezzo', 'fermo',
              'costo', 'consegna_materiale', 'rifiuto', 'sal'):
        print(f"{t:20}{c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:6}")
    print('costi del gestionale', c.execute("SELECT ROUND(SUM(importo),2) FROM costo WHERE fonte='impresus'").fetchone()[0])
    for r in c.execute("SELECT categoria, ROUND(SUM(importo),2) FROM costo WHERE fonte='impresus' GROUP BY categoria"): print('  ', r)
    print('costi calcolati', c.execute("SELECT categoria, ROUND(SUM(importo),2) FROM costo WHERE fonte='calcolato' GROUP BY categoria").fetchall())
