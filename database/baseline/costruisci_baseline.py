"""Costruisce la baseline del prototipo (voci, attività, mezzi, parametri) a partire dal computo estratto.
Ogni valore non preso dai documenti è una stima dichiarata: il criterio è scritto accanto al dato."""
import csv, datetime as dt

RIPRESA, GIORNI, GIORNI_PROGETTO = dt.date(2026, 11, 4), 252, 240
RIBASSO, VARIANTE_NETTO, CONTABILIZZATO = 0.10, 100000.0, 138000.0   # SAL n. 3 del 10/09/2026 (cumulato reale, arrotondato)

# ------------------------------------------------------------------ attività del cronoprogramma (giorni del progetto)
ATT = [(1, 'A', 'Installazione cantiere', 0, 3), (2, 'B', 'Demolizioni', 3, 48), (3, 'C', 'Scavi', 28, 48),
       (4, 'D', 'Spostamento sottoservizi', 45, 50), (5, 'E', 'Predisposizione impianti', 47, 62),
       (6, 'F', 'Realizzazione vasca di monte', 50, 95), (7, 'G', 'Ripristino tratti ammalorati del canale e del percorso', 85, 145),
       (8, 'H', 'Pulizia fondo canale', 48, 128), (9, 'I', 'Ripristino soletta di chiusura del canale', 128, 173),
       (10, 'H', 'Opere di finitura', 168, 228), (11, 'I', 'Ringhiere, cancelli, opere in ferro', 218, 233),
       (12, 'H', 'Posizionamento scogli a valle', 233, 235), (13, 'I', 'Smobilizzo del cantiere', 235, 240),
       (14, 'V', 'Lavorazioni di variante (distribuite sul periodo)', 3, 235)]
# 14: le altre lavorazioni della perizia (V3) non hanno un dettaglio per voce: si distribuiscono in modo uniforme sul periodo
# dei lavori, dalla fine dell'installazione del cantiere all'inizio dello smobilizzo (semplificazione dichiarata)
scala = lambda g: RIPRESA + dt.timedelta(days=round(g * GIORNI / GIORNI_PROGETTO))
with open('attivita.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['numero', 'codice', 'descrizione', 'inizio_previsto', 'fine_prevista'])
    for n, c, d, a, b in ATT:
        w.writerow([n, c, d, scala(a), scala(b) - dt.timedelta(days=1) if b > a else scala(b)])

# ------------------------------------------------------------------ voci: attività, tipo, esecutore, MMC (scelte dell'autore)
ATTIVITA_DI = {}
for att, voci in {1: [29], 2: [30, 31, 32, 37, 38], 3: [33, 34, 35, 36], 4: [44], 5: [51, 52, 53, 54, 55],
                  6: [1, 2, 3, 4, 5], 7: [6, 7, 8, 9, 10, 11, 12, 13, 14, 43, 47, 48, 49, 101, 102], 14: [103],
                  8: [39, 40, 41, 56], 9: [42], 10: [19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 50],
                  11: [15, 16, 17, 18, 45, 57], 12: [46]}.items():
    for v in voci: ATTIVITA_DI[v] = att
SUBAPPALTO = {15, 16, 17, 18, 27, 28, 50, 51, 52, 53, 54, 55}          # opere in ferro, verde, impianto elettrico
MANUALE = {11, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 32, 34, 43, 47, 48, 50, 51, 52, 53, 54, 55, 56, 57, 101, 102}
MECCANIZZATA = {31, 33, 36, 37, 39, 40, 41, 46}
MMC = {32, 34, 38, 56, 101}                                         # movimentazione manuale dei carichi (KPI 15)
# quota di ciascuna voce già contabilizzata nei 3 SAL prima della sospensione (stima: demolizioni, ricostruzione di un
# tratto, allontanamento dei rifiuti; il SAL reale non ha il dettaglio per voce). Le voci a quota 1 sono considerate
# completate; le quote parziali, stimate in origine su un contabilizzato presunto di 150.000 €, sono riportate al SAL
# reale n. 3 (138.000 €) con un unico fattore FATTORE_PARZIALI; la voce 48 chiude il totale al centesimo.
FATTORE_PARZIALI = 0.82
STRUTTURALI = {2, 3, 4, 6, 7, 8, 9, 42, 49}      # calcestruzzi, acciaio, casseforme, solaio: vengono dopo demolizioni e scavi
QUOTA_STIMA = {29: 1, 30: 1, 31: 0.8, 37: 1, 38: 0.5, 33: 0.7, 35: 0.5, 36: 0.5, 39: 0.6, 40: 0.6, 41: 0.6,
                 2: 0.3, 3: 0.3, 4: 0.3, 6: 0.5, 7: 0.5, 8: 0.5, 9: 0.5, 11: 1, 42: 0.4, 43: 6 / 15, 49: 0.2}
QUOTA_RIPRESA = {n: q * FATTORE_PARZIALI if n in STRUTTURALI else q for n, q in QUOTA_STIMA.items()}
# descrizioni brevi scritte a mano: il testo estratto dal PDF del computo è troncato e ripete le intestazioni del prezzario
# (colonne sovrapposte); il codice del prezzario resta il riferimento univoco. Voci uguali in parti diverse dell'opera
# sono distinte dalla parte (vasca di monte / ripristini) o dalla sottovoce del prezzario.
BREVE = {1: 'Calcestruzzo non strutturale a prestazione garantita – vasca di monte',
         2: 'Calcestruzzo durabile per ambiente marino – vasca di monte', 3: 'Acciaio per c.a. B450C – vasca di monte',
         4: 'Casseforme per strutture in calcestruzzo – vasca di monte', 5: 'Carpenteria metallica in lamiera per travi e pilastri',
         6: 'Calcestruzzo non strutturale a prestazione garantita – ripristini', 7: 'Calcestruzzo durabile per ambiente marino – ripristini',
         8: 'Acciaio per c.a. B450C – ripristini', 9: 'Casseforme per strutture in calcestruzzo – ripristini',
         10: 'Calcestruzzo durabile per ambiente marino – ripristini (2)', 11: 'Muratura di mattoni con malta bastarda',
         12: 'Calcestruzzo durabile per ambiente marino – ripristini (3)', 13: 'Casseforme per strutture in calcestruzzo (sottovoce B)',
         14: 'Acciaio per c.a. B450C – ripristini (2)', 15: 'Ringhiere, parapetti e cancellate in profilati di ferro',
         16: 'Carpenteria metallica in profilati laminati a caldo', 17: 'Zincatura a caldo delle opere in ferro',
         18: 'Parapetto in profilati di acciaio inox', 19: 'Intonaco civile liscio a tre strati',
         20: 'Intonaco civile liscio a tre strati (sottovoce F)', 21: 'Tinteggiatura ecobiocompatibile per esterni',
         22: 'Massetto di sottofondo in malta di cemento', 23: 'Pavimento in piastrelle di klinker non gelivo',
         24: 'Lastre di pietra lavica ricomposta per scale', 25: "Massetto sottile per il piano di posa dell'impermeabilizzazione",
         26: 'Manto impermeabile prefabbricato in membrana bitume-polimero', 27: 'Messa a dimora di specie erbacee in vaso',
         28: 'Messa a dimora di alberi', 29: 'Intercettazione, mantenimento e ripristino durante i lavori (a corpo)',
         30: 'Demolizione di muratura di spessore superiore a una testa', 31: 'Demolizione di calcestruzzo con martello demolitore',
         32: 'Demolizione di pavimento in mattoni compreso il sottofondo', 33: 'Scavo a sezione obbligata con mezzi meccanici',
         34: 'Scavo a mano per la rimozione di ordigni bellici', 35: 'Sbadacchiature senza recupero del materiale',
         36: 'Rinterro o riempimento con mezzi meccanici', 37: 'Demolizione di pavimentazione in conglomerato bituminoso',
         38: 'Rimozione di cancelli, ringhiere e cancellate in ferro', 39: 'Trasporto del materiale di risulta con autocarro',
         40: 'Trasporto del materiale di risulta: ogni 5 km in più', 41: 'Oneri di traghettamento del materiale di risulta',
         42: 'Solaio in cemento armato e laterizio', 43: 'Rifacimento delle rampe di scale in pietra lavica',
         44: 'Predisposizioni impiantistiche per il passaggio di cavidotti', 45: 'Chiusini e griglie in ghisa sferoidale',
         46: 'Scogliere: fornitura, trasporto e posa di scogli', 47: 'Risanamento del calcestruzzo ammalorato',
         48: 'Ricostruzione di strutture in cls con betoncino', 49: 'Acciaio per c.a. B450C (sottovoce C)',
         50: 'Faretto segnapasso a LED IP66', 51: 'Cassetta di derivazione IP55', 52: 'Tubo flessibile in PVC per impianti elettrici (sottovoce E)',
         53: 'Cavo pentapolare FG16(O)R16', 54: 'Tubo flessibile in PVC per impianti elettrici (sottovoce B)',
         55: 'Cavo bipolare FG16(O)R16', 56: 'Scarriolatura di materiali sciolti', 57: 'Segnale di allerta di Protezione Civile'}
voci = list(csv.DictReader(open('computo.csv', encoding='utf-8')))
assert sorted(BREVE) == sorted(int(v['numero']) for v in voci)
for v in voci: v['descrizione'] = BREVE[int(v['numero'])]
for v in voci:
    for k in ('quantita', 'prezzo_unitario', 'importo', 'incidenza_manodopera', 'manodopera_unitaria'): v[k] = float(v[k])
# voci di variante (prezzi stimati, criterio nella colonna nota)
inc = {int(v['numero']): v['incidenza_manodopera'] for v in voci}
pr19 = next(v['prezzo_unitario'] for v in voci if v['numero'] == '19')
pr48 = next(v['prezzo_unitario'] for v in voci if v['numero'] == '48')
V1 = dict(numero='101', codice='stima su CAM25_R03.040.070.A', descrizione='Variante: rinforzo strutturale dei piani di riposo con malta cementizia fibrorinforzata colata entro casseratura perimetrale',
          um='mc', quantita=3.0, prezzo_unitario=pr48, incidenza_manodopera=inc[48],
          nota='quantità: 15 piani di riposo × 5 m² × 4 cm; prezzo della voce 48 (ricostruzione con betoncino), lavorazione analoga')
V2 = dict(numero='102', codice='stima su CAM25_E16.020.010', descrizione='Variante: intonaco rustico su pareti frontali della scalinata',
          um='mq', quantita=89.6, prezzo_unitario=round(pr19 * 21.79 / 23.60, 2), incidenza_manodopera=inc[19],
          nota='quantità: 16 pareti 4 × 1,40 m (computo, voce 2); prezzo = intonaco civile 2025 (voce 19) × rapporto rustico/civile di un elenco prezzi Campania precedente (21,79/23,60)')
lordo_variante = VARIANTE_NETTO / (1 - RIBASSO)
v0 = round(lordo_variante - V1['quantita'] * V1['prezzo_unitario'] - V2['quantita'] * V2['prezzo_unitario'], 2)
mo_medio = sum(v['quantita'] * v['prezzo_unitario'] * v['incidenza_manodopera'] for v in voci) / sum(v['importo'] for v in voci)
V0 = dict(numero='103', codice='stima', descrizione='Variante: altre lavorazioni della perizia n. 1 (dettaglio non disponibile)',
          um='a corpo', quantita=1.0, prezzo_unitario=v0, incidenza_manodopera=round(mo_medio, 5),
          nota='importo = variante netta ≈ 100.000 € riportata al lordo del ribasso, meno V1 e V2; incidenza media del computo')
righe = []
for v in voci + [V1, V2, V0]:
    n = int(v['numero'])
    q = v['quantita']
    rip = round(q * QUOTA_RIPRESA.get(n, 0), 2)
    righe.append(dict(numero=n, codice=v['codice'], descrizione=v['descrizione'], um=v['um'], quantita_prevista=q,
                      quantita_ripresa=rip, prezzo_unitario=v['prezzo_unitario'],
                      manodopera_unitaria=round(v['prezzo_unitario'] * v['incidenza_manodopera'], 4),
                      attivita=ATTIVITA_DI.get(n, ''), tipo_lavorazione='manuale' if n in MANUALE else 'meccanizzata' if n in MECCANIZZATA else 'mista',
                      esecutore='subappalto' if n in SUBAPPALTO else 'coget', movimentazione_manuale=int(n in MMC),
                      origine='variante' if n > 100 else 'contratto', fonte_prezzo='stima' if n > 100 else 'computo',
                      nota=v.get('nota', '')))
# chiusura del valore contabilizzato alla ripresa sulla voce 48
target = CONTABILIZZATO / (1 - RIBASSO)
fatto = sum(r['quantita_ripresa'] * r['prezzo_unitario'] for r in righe)
r48 = next(r for r in righe if r['numero'] == 48)
r48['quantita_ripresa'] = round((target - fatto) / r48['prezzo_unitario'], 2)
assert 0 <= r48['quantita_ripresa'] <= r48['quantita_prevista'], r48
r48['nota'] = 'quantità alla ripresa calcolata per chiudere il valore contabilizzato (138.000 € netti, SAL n. 3)'
with open('voci.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(righe[0])); w.writeheader(); w.writerows(righe)
tot = sum(r['quantita_prevista'] * r['prezzo_unitario'] for r in righe if r['origine'] == 'contratto')
rip = sum(r['quantita_ripresa'] * r['prezzo_unitario'] for r in righe)
res = sum((r['quantita_prevista'] - r['quantita_ripresa']) * r['prezzo_unitario'] for r in righe) * (1 - RIBASSO)
print(f'voci {len(righe)}; contratto {tot:.2f}; contabilizzato netto {rip * (1 - RIBASSO):.2f}; residuo netto (BAC) {res:.2f}')
print(f'V1 {V1["quantita"]} mc x {V1["prezzo_unitario"]}; V2 {V2["quantita"]} mq x {V2["prezzo_unitario"]}; V0 {v0}; voce 48 ripresa {r48["quantita_ripresa"]} su {r48["quantita_prevista"]}')

# ------------------------------------------------------------------ mezzi: costo orario da prezzario pubblico (rev. 5, 26/11/2026)
# Scelta aziendale: il rapportino non porta costi interni dei mezzi (gasolio a fattura, manutenzioni nei costi generali,
# acquisti chiusi da anni). La piattaforma valuta quindi ogni ora di lavoro di un mezzo al costo orario della macchina in
# funzione indicato da un prezzario pubblico, come fanno le analisi prezzi del computo: carburante, lubrificanti,
# manutenzione, ammortamento e assicurazione compresi, conducente escluso (nelle analisi del Prezzario Campania le
# attrezzature hanno incidenza di manodopera 0%: il conducente è conteggiato a parte, come qui tra le ore della squadra).
# Valori al netto di spese generali e utile. Prima scelta: Prezzario Regione Campania (stesso prezzario del computo;
# i valori delle attrezzature sono invariati dal 2023 al 2025: AT.E.01.002 = 63,89 €/h sia nel prezzario 2023-24 sia
# nelle analisi del progetto esecutivo). Dove manca la classe del mezzo: tabella noli della Regione Siciliana 2024.
# Il consumo orario è una stima per mezzi di quella taglia (serve per la quota senza carburante e per il KPI 6).
MEZZI = [  # codice, descrizione, tipo, titolo, costo orario €/h, fonte, l/h, telematica
    ('MEZ-STRALIS', 'Iveco Stralis 26 t con gru', 'autocarro con gru', 'proprieta', 71.46,
     'Regione Siciliana 2024, AT24_N55 autocarro 26 t con gru, senza operatore (controllo: Campania AT.E.01.004 autocarro 40-120 q con gru 70,12)', 10.0, 1),
    ('MEZ-DAILY', 'Iveco Daily 3,5 t', 'autocarro leggero', 'proprieta', 36.71,
     'Prezzario Campania, AT.E.01.001 autocarro di portata 1500 kg', 3.0, 1),
    ('MEZ-DAILYGRU', 'Iveco Daily 3,5 t con gru e ribaltabile', 'autocarro leggero', 'proprieta', 49.70,
     'Prezzario Campania, AT.E.01.018 autocarro a cassone fisso con gruetta', 3.5, 1),
    ('MEZ-JCB48Z', 'JCB 48Z con martello demolitore', 'miniescavatore 4,8 t', 'proprieta', 32.54,
     'Prezzario Campania, AT.E.01.004B escavatore gommato o cingolato da 30 a 60 kW', 4.0, 0),
    ('MEZ-GEHL', 'Gehl V275 con costipatore (kit Industria 4.0)', 'minipala 3,7 t', 'proprieta', 44.47,
     'Prezzario Campania, AT.E.01.009 escavatore bobcat (minipala compatta)', 6.0, 1),
    ('MEZ-ES12', 'Eurocomach ES12ZT4 con benna miscelatrice', 'miniescavatore 1,2 t', 'proprieta', 16.64,
     'Regione Siciliana 2024, AT24_N188 miniescavatore 2 t, senza operatore (classe più vicina; nel Prezzario Campania manca la classe sotto i 30 kW)', 1.5, 0),
    ('MEZ-GE8', 'Gruppo elettrogeno 8 kVA', 'attrezzatura', 'proprieta', 12.51,
     'Regione Siciliana 2024, AT24_N30 gruppo elettrogeno 10/11 kVA, senza operatore (nel Prezzario Campania l\'energia è fornitura generale di cantiere)', 1.2, 0),
]
with open('mezzi.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['codice', 'descrizione', 'tipo', 'titolo', 'costo_orario_riferimento', 'fonte_costo', 'consumo_orario_scheda', 'telematica'])
    w.writerows(MEZZI)
GASOLIO = 1.80          # €/l IVA esclusa: prezzo medio self MIMIT del 19/11/2026 (2,202 €/l) diviso 1,22
for m in MEZZI:
    print(f'{m[0]:13} {m[4]:6.2f} €/h in funzione   {m[4] - m[6] * GASOLIO:6.2f} €/h senza carburante (fermo)')
