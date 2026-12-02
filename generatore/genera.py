"""Generatore dello scenario simulato (rapportino digitale) dal giorno dopo l'ultimo rapportino reale alla fine dei lavori.

Ogni scelta è calibrata sui dati reali di novembre 2026 o è una stima dichiarata:
- squadra di 3-7 operai tra i 7 reali, con le loro qualifiche (operai.csv);
- giornate perse per maltempo con probabilità mensile (novembre reale: 3 su 15 = 0,2);
- produzione = ore assegnate × efficienza / ore standard per unità (manodopera dell'analisi prezzi / costo orario standard);
  efficienza media 1,4 sulle demolizioni (mattonato reale: indice 2,0) e 0,92 sulle altre lavorazioni (risanamento reale ≈ 0,8);
- mezzi: ore di lavoro legate alle lavorazioni, consumi da scheda tecnica con scarto casuale, guasti rari;
- rifiuti accumulati dalle demolizioni e trasportati con l'autocarro (15 t a viaggio), bloccati in stagione balneare;
- costi: materiali in quota del valore prodotto, subappalto a fine mese, logistica insulare; i mezzi non generano righe nel
  gestionale (scelta aziendale: i loro costi si calcolano dalle ore, al costo orario del prezzario).
Due scenari: principale (stime centrali) e di stress (ipotetico: inverno con il doppio delle giornate perse per maltempo
e rendimenti più bassi), per mostrare come la piattaforma segnala in anticipo un rischio di ritardo.
Uso: python generatore/genera.py [--seme 2034] [--fine 2027-09-30] [--stress] [--db percorso]"""
import argparse, datetime as dt, math, random, sqlite3, sys
from collections import defaultdict
from pathlib import Path

RADICE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RADICE / 'database'))
from crea_database import crea, costi_calcolati  # noqa: E402
from calendario import lavorativo                # noqa: E402

P_METEO = {11: .20, 12: .22, 1: .25, 2: .20, 3: .14, 4: .10, 5: .06, 6: .03, 7: .02, 8: .02, 9: .05}
SQUADRA = {11: 6, 12: 6, 1: 6, 2: 7, 3: 7, 4: 7, 5: 6, 6: 6, 7: 6, 8: 5, 9: 5}
T_M3 = {31: 2.4, 30: 1.8, 33: 1.8, 34: 1.8}                                  # t per unità prodotta (stime)
EER = {31: '17 09 04', 30: '17 09 04', 32: '17 09 04', 38: '17 04 05', 33: '17 05 04', 34: '17 05 04', 37: '17 03 02'}
SG_UTILE = 1.265                  # spese generali 15% e utile 10% compresi nei prezzi del Prezzario Campania (1,15 × 1,10)
QUOTA_MATERIALI = 0.60            # materiali acquistati sul costo diretto non di manodopera: tarato sul preventivo reale del solaio (≈ 0,53), arrotondato per prudenza
SENZA_MATERIALI = {30, 31, 32, 33, 34, 36, 37, 38, 39, 40, 41, 56}   # demolizioni, scavi, trasporti, traghettamento, scarriolatura
NOTE_NON_A_COMPUTO = 0.06                                                    # ore per pulizie e logistica interna
EFF_DEMOLIZIONI, EFF_ALTRE = 1.4, 0.92                                       # rendimento medio rispetto allo standard del prezzario
# Scenario principale: l'inverno "centrale" tra dieci simulati (semi 2026-2035), cioè quello a metà classifica per l'indice dei
# tempi più basso dopo il 15/12 (sesto valore in ordine crescente, mediana superiore); la distribuzione dei dieci è riportata nella documentazione (robustezza del risultato)
SEME_PRINCIPALE = 2034
PERNOTTAMENTO, VITTO = 20, 50    # €/notte per operaio e €/giorno di vitto: regola reale del registro pernottamenti dell'ufficio
QUOTA_SMALTIMENTO = 0.12          # rifiuti non da scavo avviati a smaltimento (stima: inerti misti con terra o non separabili)
VARIANTE = 14                     # attività che raccoglie le lavorazioni di variante senza dettaglio (V3)
ANTICIPO = 30                     # giorni di anticipo con cui una squadra libera può avviare l'attività successiva


def in_stagione(g):
    return 601 <= g.month * 100 + g.day <= 930


def genera(seme=SEME_PRINCIPALE, fine=dt.date(2027, 9, 30), percorso=None, stress=False):
    R = random.Random(seme)
    RM = random.Random(seme * 7 + 1)        # flusso separato per i mezzi: cambiare una regola sui mezzi non altera la produzione
    c = crea(percorso) if percorso else crea()
    x = c.execute
    x("UPDATE parametro SET valore=? WHERE chiave='scenario_stress'", (1 if stress else 0,))
    p_meteo = {m: p * (2.0 if stress and m in (12, 1, 2, 3) else 1) for m, p in P_METEO.items()}
    k_eff = 0.88 if stress else 1.0
    par = dict(x("SELECT chiave, valore FROM parametro"))
    STD = par['costo_orario_standard']
    voci = {r[0]: dict(zip(('id', 'att', 'q', 'rip', 'pu', 'mo', 'tipo', 'esec', 'mmc', 'um'), r)) for r in x(
        "SELECT id, attivita_id, quantita_prevista, quantita_ripresa, prezzo_unitario, manodopera_unitaria, tipo_lavorazione, esecutore,"
        " movimentazione_manuale, unita_misura FROM voce_computo")}
    att = {r[0]: (dt.date.fromisoformat(r[1]), dt.date.fromisoformat(r[2])) for r in x("SELECT id, inizio_previsto, fine_prevista FROM attivita")}
    residuo = {v: d['q'] - d['rip'] for v, d in voci.items()}
    for v, q in x("SELECT voce_id, SUM(quantita - quantita_rilavorata) FROM produzione GROUP BY voce_id"):
        residuo[v] -= q
    mezzi = {r[1]: dict(id=r[0], cons=r[2]) for r in x("SELECT id, codice, consumo_orario_scheda FROM mezzo")}
    operai = [dict(id=r[0], qual=r[1]) for r in x("SELECT id, qualifica FROM operaio")]
    causale = dict(x("SELECT codice, id FROM causale_fermo"))
    ultimo = dt.date.fromisoformat(x("SELECT MAX(data) FROM rapportino").fetchone()[0])
    rid = x("SELECT MAX(id) FROM rapportino").fetchone()[0]

    # rifiuti già accantonati dai lavori reali di novembre (demolizioni del mattonato, degli angolari e della soletta)
    scorta = defaultdict(float)
    for v, q in x("SELECT voce_id, SUM(quantita) FROM produzione GROUP BY voce_id"):
        scorta_t = q * T_M3.get(v, 0.27 if v == 32 else 0.001 if v == 38 else 0)
        if v in EER: scorta[EER[v]] += scorta_t
    ore_mezzo = defaultdict(float)
    nfir = x("SELECT COUNT(*) FROM rifiuto").fetchone()[0]
    valore_mese = defaultdict(float)          # valore prodotto in subappalto per mese
    consegne_sett = defaultdict(float)        # (settimana, voce) -> valore materiali
    fornitori = ['Fornitore A', 'Fornitore B', 'Fornitore C']
    g = ultimo + dt.timedelta(days=1)
    minimezzi = False
    rif_tot, rif_d = x("""SELECT IFNULL(SUM(tonnellate),0), IFNULL(SUM(CASE WHEN operazione LIKE 'D%' THEN tonnellate END),0)
                         FROM rifiuto WHERE codice_eer<>'17 05 04'""").fetchone()
    pendenti = lambda: any(residuo[v] > 1e-6 for v in voci)      # il cantiere finisce quando sono finite tutte le opere
    while g <= fine and pendenti():
        if not lavorativo(g):
            g += dt.timedelta(days=1); continue
        rid += 1
        mese = g.month
        meteo = 'sereno'
        perso = None
        if R.random() < p_meteo.get(mese, .05):
            perso, meteo = 'METEO', 'maltempo'
        elif mese in (12, 1, 2) and R.random() < .03:
            perso, meteo = 'TRAGHETTO', 'mare mosso'
        x("INSERT INTO rapportino VALUES (?,1,?,?,'simulato',NULL)", (rid, g.isoformat(), meteo))
        # ------------------------------------------------ voci su cui lavorare (attività avviate o anticipabili)
        for v in voci:                       # residui inferiori a un quarto d'ora di lavoro: arrotondamento della misura, voce chiusa
            if voci[v]['esec'] == 'coget' and voci[v]['mo'] > 0 and 0 < residuo[v] * voci[v]['mo'] / STD < 0.25:
                residuo[v] = 0.0
        attive = sorted({voci[v]['att'] for v in voci if residuo[v] > 1e-6 and voci[v]['esec'] == 'coget' and voci[v]['mo'] > 0
                         and voci[v]['att'] != VARIANTE and att[voci[v]['att']][0] <= g + dt.timedelta(days=ANTICIPO)},
                        key=lambda a: att[a][1])[:3]
        # lavorazioni di variante senza dettaglio: distribuite su tutto il periodo, si lavorano in parallelo al passo del programma
        # (ore standard residue / giorni lavorativi residui fino al termine), mai più del 40% delle ore utili della giornata
        giorni_residui = max(1.0, (att[VARIANTE][1] - g).days * 5 / 7 * 0.85)
        passo = {v: residuo[v] * voci[v]['mo'] / STD / EFF_ALTRE / giorni_residui for v in voci
                 if voci[v]['att'] == VARIANTE and residuo[v] > 1e-6 and voci[v]['esec'] == 'coget' and voci[v]['mo'] > 0}
        # mezzi stazionati in cantiere (per il costo dei fermi di cantiere); minipala e miniescavatore piccolo restano in cantiere
        # dal giorno in cui si lavora a scavi o pulizia del canale (attività 3 e 8) e ripartono quando quel lavoro si ferma
        stazionati = ['MEZ-DAILY', 'MEZ-GE8'] + (['MEZ-JCB48Z'] if g < dt.date(2027, 4, 15) else []) + \
                     (['MEZ-GEHL', 'MEZ-ES12'] if minimezzi else [])
        if perso:
            x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,NULL,?,8)", (rid, causale[perso]))
            for m in stazionati:
                x("INSERT INTO utilizzo_mezzo(rapportino_id,mezzo_id,ore_disponibili,ore_lavoro,litri_rifornimento) VALUES (?,?,0,0,0)",
                  (rid, mezzi[m]['id']))
            g += dt.timedelta(days=1); continue
        std_h = {v: residuo[v] * voci[v]['mo'] / STD for v in voci if voci[v]['att'] in attive and residuo[v] > 1e-6
                 and voci[v]['esec'] == 'coget' and voci[v]['mo'] > 0}
        tot_std = sum(std_h.values()) + sum(passo.values())
        # ------------------------------------------------ squadra
        n = max(3, min(7, SQUADRA.get(mese, 5) + R.choice((-1, 0, 0, 0, 1))))
        # squadra proporzionata al lavoro disponibile (come nei rapportini reali: 3 operai nei lavori di dettaglio)
        n = max(3, min(n, math.ceil(tot_std / (8 * (1 - NOTE_NON_A_COMPUTO)) / 1.2))) if tot_std else 3
        candidati = [o for o in operai if R.random() > (0.4 if o['qual'] == 'tecnico' else 0.04)]
        R.shuffle(candidati)
        squadra = candidati[:n]
        ore_p = 8
        if not tot_std:               # lavorazioni Coget finite: l'assistente tecnico segue il subappaltatore a mezza giornata
            squadra, ore_p = [o for o in operai if o['qual'] == 'tecnico'][:1] or squadra[:1], 4
        for o in squadra:
            x("INSERT INTO presenza(rapportino_id,operaio_id,ore) VALUES (?,?,?)", (rid, o['id'], ore_p))
        ore_squadra = float(ore_p) * len(squadra)
        # fermi parziali di cantiere
        ore_ferme = 0.0
        if mese in (11, 12, 1, 2, 3) and R.random() < .08:
            ore_ferme = R.choice((1, 2, 3)); x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,NULL,?,?)", (rid, causale['METEO'], ore_ferme))
        elif in_stagione(g) and R.random() < .40:
            ore_ferme = 2; x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,NULL,?,2)", (rid, causale['TURISMO']))
        elif R.random() < .012:
            ore_ferme = 4; x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,NULL,?,4)", (rid, causale['DISPOSIZIONI']))
        if R.random() < .01:
            x("INSERT INTO evento_sicurezza(rapportino_id,tipo,descrizione) VALUES (?,'quasi_incidente',?)",
              (rid, R.choice(('Inciampo su materiale accantonato lungo la scalinata', 'Caduta di attrezzo da una rampa',
                              'Carico manuale oltre il limite raccomandato durante la scarriolatura'))))
        ore_utili = (ore_squadra - ore_ferme * len(squadra)) * (1 - NOTE_NON_A_COMPUTO)
        ore_mecc = 0.0
        prodotto = defaultdict(float)
        quota_v = {v: min(0.4 * ore_utili, p) if std_h else ore_utili * p / sum(passo.values()) for v, p in passo.items()}
        resto, tot_alt = ore_utili - sum(quota_v.values()), sum(std_h.values())
        ore_voce = {**{v: resto * h / tot_alt for v, h in std_h.items()}, **quota_v}
        for v in ore_voce:
            ore = round(ore_voce[v], 1)
            if ore < 0.5: continue
            eff = max(0.55, k_eff * R.gauss(EFF_DEMOLIZIONI if voci[v]['att'] == 2 else EFF_ALTRE, 0.12))
            q = ore * eff / (voci[v]['mo'] / STD)
            if q > residuo[v]:                                   # fine della voce: si contano solo le ore che servono
                q = residuo[v]; ore = max(0.5, round(q * (voci[v]['mo'] / STD) / eff, 1))
            ril = round(q * R.uniform(.02, .08), 3) if R.random() < .015 else 0.0
            x("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,?,?,?,?)",
              (rid, v, round(q, 3), ril, ore))
            residuo[v] -= q - ril
            prodotto[v] += q
            if voci[v]['tipo'] in ('meccanizzata', 'mista'): ore_mecc += ore
            if v in EER: scorta[EER[v]] += q * T_M3.get(v, 0.27 if v == 32 else 0.001 if v == 38 else 0)
            # materiali: costo diretto della voce (prezzo senza spese generali e utile) meno la manodopera, per la quota materiali;
            # nessun materiale per demolizioni, scavi e trasporti (i noli sono i mezzi dell'impresa, il traghetto è logistica)
            if v not in SENZA_MATERIALI:                       # (id della voce = numero del computo)
                consegne_sett[(g.isocalendar()[1], g.year, v)] += q * max(0.0, voci[v]['pu'] / SG_UTILE - voci[v]['mo']) * QUOTA_MATERIALI
        # subappalto: avanzamento delle voci affidate nella finestra della loro attività
        for v, d in voci.items():
            if d['esec'] == 'subappalto' and residuo[v] > 1e-6 and att[d['att']][0] <= g:
                giorni = (att[d['att']][1] - g).days * 5 / 7
                q = min(residuo[v], (d['q'] - d['rip']) / giorni * R.uniform(.7, 1.3) if giorni > 3 else residuo[v] / 3 + 1e-9)
                x("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,?,?,0,0)", (rid, v, round(q, 3)))
                residuo[v] -= q
                valore_mese[(g.year, g.month)] += q * d['pu'] * 0.9
        # ------------------------------------------------ mezzi
        def usa(cod, disp, lav):
            m = mezzi[cod]
            k = RM.gauss(1.04, .07) * (1.3 if RM.random() < .02 else 1)
            litri = round(lav * m['cons'] * k, 1)
            x("INSERT INTO utilizzo_mezzo(rapportino_id,mezzo_id,ore_disponibili,ore_lavoro,litri_rifornimento) VALUES (?,?,?,?,?)",
              (rid, m['id'], disp, lav, litri))
            ore_mezzo[cod] += lav
        guasto = None
        minimezzi = any(voci[v]['att'] in (3, 8) for v in prodotto)     # aggiornato a ogni giornata lavorata
        stazionati = [m for m in stazionati if m not in ('MEZ-GEHL', 'MEZ-ES12')] + (['MEZ-GEHL', 'MEZ-ES12'] if minimezzi else [])
        for cod in stazionati:
            if cod == 'MEZ-DAILY':
                usa(cod, 8, round(RM.uniform(1, 2), 1)); continue
            if cod == 'MEZ-GE8':                                # solo nei giorni con attrezzi elettrici (i rapportini reali non lo citano)
                usa(cod, 8, round(RM.uniform(1, 3), 1) if RM.random() < .35 else 0); continue
            disp = 8 - ore_ferme
            lav = 0.0
            if cod == 'MEZ-JCB48Z' and ore_mecc > 0:
                lav = min(disp, round(ore_mecc * RM.uniform(.25, .4), 1))
            elif cod in ('MEZ-GEHL', 'MEZ-ES12') and any(voci[v]['att'] in (3, 8) for v in prodotto):
                lav = min(disp, round(RM.uniform(3, 6.5), 1))
            if lav > 0 and RM.random() < .02:                      # guasto: ore perse sul mezzo
                fermo_h = RM.choice((2, 3, 4, 6))
                x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,?,?,?)", (rid, mezzi[cod]['id'], causale['GUASTO'], fermo_h))
                lav = max(0, min(lav, disp - fermo_h)); guasto = cod
            elif ore_mezzo[cod] > 250 and RM.random() < .3:          # manutenzione programmata ogni 250 ore circa
                x("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,?,?,4)", (rid, mezzi[cod]['id'], causale['MANUTENZIONE']))
                lav = max(0, min(lav, disp - 4)); ore_mezzo[cod] = 0
            usa(cod, disp, lav)
        # ------------------------------------------------ rifiuti: un viaggio dell'autocarro con 15 t, fuori stagione
        if not in_stagione(g):
            for eer in sorted(scorta, key=lambda e: -scorta[e]):
                if scorta[eer] >= 15 or (eer == '17 04 05' and scorta[eer] >= 1):
                    t = min(15.0, round(scorta[eer], 1))
                    scorta[eer] -= t
                    nfir += 1
                    if eer == '17 05 04':
                        op = 'R5'
                    else:   # misti: a smaltimento quando avvicina la quota stimata sul totale (formulari reali compresi)
                        op = 'D15' if eer == '17 09 04' and rif_d + t / 2 <= QUOTA_SMALTIMENTO * (rif_tot + t) else 'R13'
                        rif_tot += t; rif_d += t if op == 'D15' else 0
                    x("INSERT INTO rifiuto(cantiere_id,data,numero_fir,codice_eer,tonnellate,operazione,destinazione,mezzo_id,fonte) VALUES (1,?,?,?,?,?,?,?,'simulato')",
                      (g.isoformat(), f'FIR-{nfir:02d}', eer, t, op, 'isola' if R.random() < .8 else 'terraferma', mezzi['MEZ-STRALIS']['id']))
                    usa('MEZ-STRALIS', 8, round(R.uniform(5, 7), 1))
                    x("""INSERT INTO costo(cantiere_id,data,categoria,categoria_origine,descrizione,importo,fonte)
                         VALUES (1,?,'logistica_insulare','Macchine','traghetto: imbarco autocarro e autista',145.05,'simulato')""", (g.isoformat(),))
                    vol = t / 1.6                                       # m3 trasportati: voci 39 (trasporto), 40 (per 5 km), 41 (traghettamento)
                    for v, f in ((39, 1), (40, 3), (41, 1)):
                        q = min(residuo[v], vol * f)
                        if q > 0:
                            x("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,?,?,0,?)",
                              (rid, v, round(q, 3), round(6 * min(1, q / vol), 1) if v == 39 else 0))
                            residuo[v] -= q
                    break
        # scogli a valle (voce 46): lavorazione meccanizzata di due giorni a fine lavori
        if att[12][0] - dt.timedelta(days=ANTICIPO) <= g and residuo[46] > 0:
            q = min(residuo[46], 15)
            x("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,46,?,0,8)", (rid, q))
            residuo[46] -= q
        # ------------------------------------------------ logistica insulare e servizi (stime sui movimenti reali)
        if g.day <= 7 and g.weekday() == 0 or (g.day <= 3 and not x("SELECT 1 FROM costo WHERE fonte='simulato' AND descrizione LIKE 'abbonamenti%' AND substr(data,1,7)=?", (g.isoformat()[:7],)).fetchone()):
            if not x("SELECT 1 FROM costo WHERE fonte='simulato' AND descrizione LIKE 'abbonamenti%' AND substr(data,1,7)=?", (g.isoformat()[:7],)).fetchone():
                x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'logistica_insulare','abbonamenti al traghetto della squadra',?,'simulato')",
                  (g.isoformat(), 45.6 * 6))
                x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'noleggi','nolo bagno chimico',100,'simulato')", (g.isoformat(),))
                x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'altro','utenza idrica di cantiere',36.92,'simulato')", (g.isoformat(),))
        if g.weekday() in (0, 3):
            x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'logistica_insulare','traghetto: imbarco Daily e passeggeri',62.58,'simulato')", (g.isoformat(),))
        if g.weekday() <= 3 and ore_p == 8:       # trasferta: la squadra dorme sull'isola dal lunedì al giovedì e rientra il venerdì
            x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'logistica_insulare','pernottamenti della squadra sull''isola',?,'simulato')",
              (g.isoformat(), PERNOTTAMENTO * len(squadra)))
            x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'logistica_insulare','vitto della squadra in trasferta',?,'simulato')",
              (g.isoformat(), VITTO))
        if g.weekday() == 4:
            x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'logistica_insulare','noleggio auto sull''isola',41,'simulato')", (g.isoformat(),))
        g += dt.timedelta(days=1)

    # ------------------------------------------------ materiali: una consegna settimanale per voce (costo già registrato)
    for (sett, anno, v), valore in sorted(consegne_sett.items()):
        if valore < 5: continue
        # consegna il lunedì della settimana, ma mai prima del primo giorno simulato (i giorni reali restano solo reali)
        data = max(dt.date.fromisocalendar(anno, sett, 1), ultimo + dt.timedelta(days=1)).isoformat()
        forn = fornitori[v % 3]
        x("""INSERT INTO consegna_materiale(cantiere_id,data,fornitore,tipo_documento,documento,articolo,categoria,unita_misura,quantita,
             prezzo_unitario,voce_id,rapportino_id,costo_registrato) VALUES (1,?,?,'DDT',?,?,'materiale','lotto',1,?,?,NULL,1)""",
          (data, forn, f'S{anno % 100}{sett:02d}-{v}', f'materiali per la voce {v}', round(valore, 2), v))
        x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'materiali',?,?,'simulato')",
          (data, f'materiali per la voce {v}', round(valore, 2)))
    # ------------------------------------------------ subappalto: fattura a fine mese al costo stimato
    for (anno, mese), valore in sorted(valore_mese.items()):
        fine_mese = (dt.date(anno + (mese == 12), mese % 12 + 1, 1) - dt.timedelta(days=1)).isoformat()
        x("INSERT INTO costo(cantiere_id,data,categoria,descrizione,importo,fonte) VALUES (1,?,'subappalto','lavori in subappalto del mese',?,'simulato')",
          (fine_mese, round(valore * par['quota_subappalto'], 2)))
    # ------------------------------------------------ SAL verso il committente (proiezione, dopo l'ultimo giorno reale)
    # Un nuovo SAL si emette quando il valore prodotto (contabilizzato alla ripresa + valore dei rapportini) supera di almeno
    # 50.000 € netti quanto già contabilizzato; a lavori finiti, il conto finale chiude la differenza.
    contab_rip, = x("SELECT valore_contabilizzato_ripresa FROM cantiere WHERE id=1").fetchone()
    sal_num, ultimo_sal, contab = x("SELECT MAX(numero), MAX(data), SUM(importo) FROM sal").fetchone()
    prodotto, ev_tot = contab_rip, 0.0
    for data, val in x("""SELECT r.data, SUM((p.quantita - p.quantita_rilavorata) * v.prezzo_unitario * 0.9) FROM produzione p
                          JOIN rapportino r ON r.id = p.rapportino_id JOIN voce_computo v ON v.id = p.voce_id GROUP BY r.data ORDER BY r.data""").fetchall():
        prodotto += val; ev_tot += val
        while data > max(ultimo_sal, ultimo.isoformat()) and prodotto - contab >= 50000:
            contab += 50000; sal_num += 1
            x("INSERT INTO sal VALUES (?,1,?,?,50000)", (sal_num, sal_num, data))
    bac = x("SELECT SUM((quantita_prevista - quantita_ripresa) * prezzo_unitario) * 0.9 FROM voce_computo").fetchone()[0]
    if ev_tot >= 0.99 * bac and prodotto - contab > 0.005:            # lavori finiti (avanzamento ≥ 99%)
        sal_num += 1
        x("INSERT INTO sal VALUES (?,1,?,?,?)", (sal_num, sal_num, data, round(prodotto - contab, 2)))
    costi_calcolati(c)
    c.commit()
    return c


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description="Genera la proiezione simulata dopo l'ultimo rapportino reale.")
    ap.add_argument('--seme', type=int, default=SEME_PRINCIPALE)
    ap.add_argument('--fine', default='2027-09-30')
    ap.add_argument('--stress', action='store_true', help='scenario sfavorevole (ipotetico)')
    ap.add_argument('--db', default=None, help='percorso del database (predefinito: database/pw30.db)')
    a = ap.parse_args()
    sys.path.insert(0, str(RADICE / 'backend'))   # kpi e anomalie stanno nel back-end (difetto D24: mancava, il comando falliva)
    import kpi, anomalie                          # noqa: E402  come all'avvio del back-end: storico settimanale e anomalie
    c = genera(a.seme, dt.date.fromisoformat(a.fine), a.db, stress=a.stress)
    kpi.storicizza(c); anomalie.rileva(c)
    q = lambda s: c.execute(s).fetchone()[0]
    it = lambda d: d[8:10] + '/' + d[5:7] + '/' + d[:4]
    n_tot, n_reali = q("SELECT COUNT(*) FROM rapportino"), q("SELECT COUNT(*) FROM rapportino WHERE fonte='reale'")
    ultimo_reale = q("SELECT MAX(data) FROM rapportino WHERE fonte='reale'")
    ultimo_lavoro = q("SELECT MAX(r.data) FROM rapportino r JOIN presenza p ON p.rapportino_id=r.id")
    perse = q("SELECT COUNT(*) FROM fermo WHERE ore=8 AND mezzo_id IS NULL")
    prod, uti, cos = q("SELECT COUNT(*) FROM produzione"), q("SELECT COUNT(*) FROM utilizzo_mezzo"), q("SELECT COUNT(*) FROM costo")
    fir, sal = q("SELECT COUNT(*) FROM rifiuto"), q("SELECT COUNT(*) FROM sal")
    storico, aperte = q("SELECT COUNT(*) FROM kpi_valore"), q("SELECT COUNT(*) FROM anomalia WHERE stato='aperta'")
    print(f"Proiezione generata - scenario {'sfavorevole (ipotetico)' if a.stress else 'centrale'}, seme {a.seme}")
    print(f"  rapportini: {n_tot} ({n_reali} reali, {n_tot - n_reali} simulati)")
    print(f"  dati reali fino al {it(ultimo_reale)}, poi proiezione fino alla fine dei lavori")
    print(f"  ultimo giorno di lavoro: {it(ultimo_lavoro)}")
    print(f"  giornate perse (maltempo, traghetto): {perse}")
    print(f"  righe di produzione: {prod}; utilizzi dei mezzi: {uti}; righe di costo: {cos}")
    print(f"  formulari dei rifiuti: {fir}; stati di avanzamento: {sal}")
    print(f"  storico dei KPI: {storico} valori settimanali; anomalie aperte: {aperte}")
    c.close()
