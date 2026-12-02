# Documentazione delle API REST – PW 30 Serpentone

Il back-end (Flask, `backend/app.py`) espone 18 servizi REST che scambiano dati in **JSON**. La dashboard ne usa sedici; i due servizi dell'ufficio per SAL e formulari (17 e 18) si chiamano da un altro programma, e tutti si possono
chiamare anche da un altro programma (per esempio un'app per il telefono o un foglio di calcolo che legge i KPI).

## Convenzioni
- **Indirizzo base:** `http://127.0.0.1:5000` (in rete locale: `http://<IP del PC>:5000` con `PW30_RETE=1`).
- **Date:** formato ISO `AAAA-MM-GG`. Se `da` e `a` mancano, il periodo va dalla ripresa (04/11/2026) all'ultimo rapportino.
- **Importi:** euro, arrotondati a 2 decimali; **indici e percentuali:** numeri decimali (0,82 = 82%), arrotondati a 3–4 decimali.
- **Semafori:** `verde`, `giallo`, `rosso`, `n.d.` (KPI senza soglia), con le soglie della Fase 2.
- **Errori:** codice HTTP `400` (dato mancante o non valido, vincolo del database violato) o `404` (risorsa inesistente), con
  corpo `{"errore": "descrizione leggibile"}`. Una richiesta rifiutata non lascia dati parziali (transazione annullata).
- **Fonte dei dati:** ogni riga di rapportino e di costo porta il campo `fonte` (`reale`, `simulato`, `impresus`, `calcolato`), così
  chi legge distingue sempre il dato reale dallo scenario simulato.

## Elenco
| # | Metodo | Percorso | Parametri | Che cosa restituisce | Caso d'uso |
|---|---|---|---|---|---|
| 1 | GET | `/api/cantiere` | – | dati della commessa (importi, ribasso, variante, termine, budget residuo), squadra (solo pseudonimi e qualifica), causali di fermo, ultimo rapportino reale, `proiezione` (true se ci sono giornate simulate, false con l'avvio `--solo-reali`) e `scenario` (`principale` o `stress`) || UC5 |
| 2 | GET | `/api/mezzi` | – | anagrafica dei mezzi: tipo, titolo di possesso, costo orario di riferimento (prezzario), fonte del costo, consumo orario di riferimento, telematica || UC5 |
| 3 | GET | `/api/voci` | `esecutore` (coget, subappalto) | voci del computo e di variante con prezzo, manodopera, quantità prevista e già contabilizzata || UC5 |
| 4 | GET | `/api/rapportini` | `da`, `a` | rapportini del periodo con operai, ore-uomo, ore di fermo di cantiere || UC5 |
| 5 | POST | `/api/rapportini` | corpo JSON (sotto) | registra un rapportino completo in un'unica transazione; ricalcola costi, KPI e anomalie del giorno | UC1, UC2, UC9 |
| 6 | GET | `/api/kpi/produzione` | `da`, `a`, `voce` | KPI 1 (valore prodotto e pianificato, serie giornaliera), KPI 2 (produttività, indice, costo unitario per voce), KPI 7 || UC5 |
| 7 | GET | `/api/kpi/mezzi` | `da`, `a`, `mezzo` | KPI 3 (saturazione), 4 (OEE con disponibilità, prestazione, qualità), 5 (costo dei fermi per causale), 6 (litri, CO₂, litri per 1.000 €), 11 (costo dei mezzi nel periodo, € ogni 100 € prodotti; per mezzo: costo orario, fonte, costo nel periodo) || UC5 |
| 8 | GET | `/api/kpi/commessa` | `al` | KPI 8 (costi per mese e categoria), 9 (PV, EV, AC, SPI, CPI, margine di contribuzione, `in_avvio`; `attivita`: per ogni attività del cronoprogramma peso sui lavori residui, quota eseguita e quota prevista alla data, usate dalla scalinata della dashboard), 10 (fine stimata, ritardo, penale; previsione dei costi: `costo_a_finire`, `costo_residuo`, `margine_finale`, `margine_finale_pct`, `semaforo_costo`, vuoti sotto il 20% di avanzamento) || UC5 |
| 9 | GET | `/api/kpi/sostenibilita` | `da`, `a` | KPI 12 (rifiuti a recupero per codice EER), 13 (costi insulari), 14 (giornate senza infortuni, con quasi incidenti a parte), 15 (movimentazione manuale), eventi di sicurezza || UC5 |
| 10 | GET | `/api/kpi/andamento` | `kpi`, `periodo` (giorno, settimana), `ambito`, `al` | serie storica di un KPI con il suo semaforo || UC5 |
| 11 | GET | `/api/costi` | `da`, `a`, `categoria` | righe di costo con fonte e indicazione se entrano nei costi effettivi || UC5 |
| 12 | GET | `/api/anomalie` | `stato` (aperta, chiusa), `al` | anomalie con tipo (guasto, sicurezza, kpi_rosso, consumo_fuori_soglia, rapportino_mancante, manutenzione_in_scadenza), riferimento, gravità | UC6 |
| 13 | PATCH | `/api/anomalie/{id}` | – | chiude un'anomalia | UC6 |
| 14 | GET / PUT | `/api/parametri` | corpo JSON `{chiave: valore}` per PUT | parametri modificabili (prezzo del gasolio, soglie, quota del subappalto…); con PUT ricalcola tutto | UC7 |
| 15 | POST | `/api/import/impresus` | file CSV (campo `file`) | importa movimenti del gestionale già pseudonimizzati, senza doppioni; restituisce righe importate e già presenti | UC3 |
| 16 | POST | `/api/simulazione` | `{"seme": 7, "fine": "2027-09-30", "scenario": "stress"}` (tutti facoltativi; `scenario`: `principale` o `stress`) | rigenera lo scenario simulato; i dati reali restano invariati. Lo scenario di stress (ipotetico) raddoppia le giornate perse per maltempo da dicembre a marzo e riduce i rendimenti del 12% | UC8 |
| 17 | POST | `/api/sal` | `{"data": "AAAA-MM-GG", "importo": 25000}` | registra uno stato di avanzamento dei lavori; il numero è assegnato in automatico (successivo all'ultimo); restituisce numero, data, importo e importo cumulato dei SAL; ricalcola KPI e anomalie | UC4, UC9 |
| 18 | POST | `/api/rifiuti` | `{"data", "codice_eer", "tonnellate", "operazione", "destinazione"}` (`destinazione` facoltativa) | registra un formulario dei rifiuti; restituisce il KPI 12 aggiornato (quota a recupero) con il suo semaforo; ricalcola KPI e anomalie | UC4, UC9 |

## Registrare un rapportino (servizio 5)
Richiesta:
```json
{
  "data": "2027-07-01", "meteo": "sereno", "note": null,
  "presenze":   [{"operaio": "Operaio 1", "ore": 8}, {"operaio": "Operaio 4", "ore": 8}],
  "produzione": [{"voce": 46, "quantita": 5, "ore_uomo": 6}],
  "mezzi":      [{"mezzo": "MEZ-JCB48Z", "ore_disponibili": 8, "ore_lavoro": 6, "litri": 36}],
  "fermi":      [{"causale": "TURISMO", "ore": 1, "mezzo": null}],
  "eventi":     [{"tipo": "osservazione", "descrizione": "Bagnanti nell'area di carico"}]
}
```
Giornata persa (nessuna presenza, fermo di cantiere di 8 ore con causale):
```json
{"data": "2027-07-02", "meteo": "maltempo", "presenze": [], "fermi": [{"causale": "TRAGHETTO", "ore": 8, "mezzo": null}]}
```
Risposta `201`:
```json
{"id": 159, "data": "2027-07-01",
 "anomalie": [{"tipo": "consumo_fuori_soglia", "riferimento": "mezzo=MEZ-JCB48Z", "descrizione": "Consumo 6,0 l/h contro 4 l/h di scheda (+50%)", "gravita": "bassa"}]}
```
Controlli, nell'ordine in cui vengono applicati:
1. data presente e valida; un solo rapportino per giorno;
2. ore attribuite alle lavorazioni non superiori alle ore di presenza della squadra;
3. almeno una presenza, oppure una giornata persa (fermo di cantiere di 8 ore con causale);
4. operai, voci, mezzi e causali devono esistere (codici sconosciuti: rifiuto);
5. vincoli del database: ore di lavoro del mezzo non superiori alle ore disponibili, quantità non negative, un fermo con causale
   "di cantiere" non può essere attribuito a un mezzo (trigger), e così via.

## Registrare SAL e formulari dei rifiuti (servizi 17 e 18)
Sono i documenti che l'ufficio gestionale riceve o emette fuori dal cantiere (caso d'uso UC4). Esempi sul database del prototipo
(seme 2034, scenario centrale).

`POST /api/sal` con `{"data": "2027-07-15", "importo": 25000}` → `201`
```json
{"numero": 15, "data": "2027-07-15", "importo": 25000.0, "cumulato": 703235.14}
```
Controlli: data valida e non precedente a quella dell'ultimo SAL registrato; importo maggiore di zero.

`POST /api/rifiuti` con `{"data": "2027-06-30", "codice_eer": "17.09.04", "tonnellate": 12, "operazione": "r13"}` → `201`
```json
{"data": "2027-06-30", "codice_eer": "17 09 04", "tonnellate": 12.0, "operazione": "R13", "k12": 0.8819, "semaforo_k12": "verde"}
```
Controlli: il codice EER si accetta anche con i punti e si salva nella forma con gli spazi (`17 09 04`); l'operazione deve
essere un codice di recupero (`R1`–`R13`) o di smaltimento (`D1`–`D15`), anche scritto in minuscolo; le tonnellate devono
essere maggiori di zero (vincolo del database). La destinazione è `isola` o `terraferma` (se non indicata, `isola`). Esempio di
rifiuto: `{"codice_eer": "170904", …}` → `400 {"errore": "codice EER non valido: 170904 (formato atteso: 17 09 04)"}`.

## Esempi di risposta (dati del prototipo, seme 2034, scenario centrale)
`GET /api/kpi/commessa?al=2027-03-31`
```json
{"al": "2027-03-31", "bac": 540350.36,
 "k09": {"pv": 261323.41, "ev": 273072.72, "ac": 254216.71, "spi": 1.045, "cpi": 1.074,
         "margine": 18856.01, "margine_pct": 0.0691, "avanzamento": 0.5054, "semaforo_spi": "verde", "semaforo_cpi": "verde", "in_avvio": false},
 "k10": {"durata_contrattuale": 252, "durata_stimata": 241, "fine_contrattuale": "2027-07-14", "fine_stimata": "2027-07-03",
         "ritardo_giorni": 0, "penale_giornaliera": 687.35, "penale": 0.0, "in_stagione": true, "semaforo": "verde",
         "costo_a_finire": 503038.49, "costo_residuo": 248821.79, "margine_finale": 37311.87, "margine_finale_pct": 0.0691,
         "semaforo_costo": "verde"},
 "k08": [{"mese": "2026-11", "categoria": "altro", "importo": 36.92}, {"mese": "2026-11", "categoria": "logistica_insulare", "importo": 4077.98}]}
```
Con lo scenario sfavorevole (`POST /api/simulazione {"scenario": "stress"}`) la stessa richiesta restituisce SPI 0,717, ritardo stimato
di 99 giorni e penale stimata di 68.047,72 €, con semafori rossi; la previsione dei costi dà un margine a fine lavori di
−14.224,41 € (semaforo giallo): con l'efficienza di costo dell'inverno, i lavori residui costerebbero più di quanto valgono.

Alla data dell'ultimo giorno reale (`?al=2026-11-24`) l'avanzamento è del 3,1%: il margine è negativo (−2.657,00 €, CPI 0,864)
ma il semaforo del costo è `"n.d."` con `"in_avvio": true`. Sotto il 20% di avanzamento i costi di impianto e le prime
forniture pesano su un valore prodotto ancora piccolo e il CPI non è ancora un giudizio affidabile (Fase 2, KPI 9).
Per lo stesso motivo la previsione dei costi del KPI 10 resta vuota (`"costo_a_finire": null`, `"semaforo_costo": "n.d."`).

**Previsione dei costi (KPI 10).** Costo stimato a finire = AC + (BAC − EV) / CPI: il lavoro che manca costerà quanto è costato
finora ogni euro prodotto. Margine stimato a fine lavori = BAC − costo a finire, sui soli lavori dalla ripresa. Al 31/03/2027 il
costo stimato a finire è 503.038,49 €, di cui 248.821,79 € ancora da spendere, e il margine stimato è 37.311,87 € (6,9% dei lavori
residui). A fine lavori (30/06/2027) la stima coincide con il consuntivo: 68.704,03 € contro un margine di contribuzione di 68.689,38 €.

`GET /api/kpi/mezzi?da=2026-11-04&a=2026-11-24` (solo dati reali; una riga dei mezzi)
```json
{"k04": {"valore": 0.639, "disponibilita": 0.8, "prestazione": 0.798, "qualita": 1.0, "semaforo": "verde"},
 "k05": {"totale": 0.0, "quota_costi": 0.0, "semaforo": "verde",
         "causali": [{"codice": "METEO", "descrizione": "Maltempo o allerta meteo", "ambito": "cantiere", "eventi": 3, "ore": 24.0, "costo": 0.0}]},
 "k06": {"litri": 153.5, "co2_kg": 406.8, "litri_per_1000": 9.11},
 "k11": {"costo": 1451.76, "ogni_100": 8.62, "semaforo": "n.d."},
 "mezzi": [{"mezzo": "MEZ-DAILY", "descrizione": "Iveco Daily 3,5 t", "ore_lavoro": 16.5, "ore_disponibili": 88.0, "saturazione": 0.188,
            "consumo_orario": 3.0, "consumo_scheda": 3.0, "k11_costo_orario": 36.71, "k11_costo_periodo": 605.72,
            "fonte_costo": "Prezzario Campania, AT.E.01.001 autocarro di portata 1500 kg"}]}
```
Nel periodo reale le tre giornate perse per maltempo (13, 16 e 17/11) hanno costo dei fermi pari a zero perché la squadra non
è partita per l'isola: il fermo riduce la disponibilità (80%) ma non genera ore pagate né mezzi impegnati in cantiere.
Costo del Daily nel periodo: 16,5 h × (36,71 − 3,0 l/h × 1,80 €/l) + 49,5 l × 1,80 €/l = 605,72 €.

`GET /api/kpi/sostenibilita?da=2026-11-04&a=2027-06-30` – KPI 12 (sintesi), 14 e 15
```json
{"k12": {"valore": 0.878, "semaforo": "verde"},
 "k14": {"valore": 1.0, "giornate": 136, "infortuni": 0, "quasi_incidenti": 0, "semaforo": "verde"},
 "k15": {"valore": 0.1122, "ore_mmc": 641.5, "ore_presenti": 5716.0, "semaforo": "verde"}}
```

`GET /api/kpi/produzione?da=2026-11-04&a=2026-11-24` – una riga del KPI 2 (mattonato, dato reale)
```json
{"voce": 32, "descrizione": "Demolizione di pavimento in mattoni compreso il sottofondo", "um": "mq", "quantita": 553.11,
 "ore_uomo": 96.0, "produttivita": 5.762, "indice": 1.98, "costo_unitario": 5.4, "prezzo_netto": 11.3, "semaforo": "verde"}
```

## Sicurezza (limite dichiarato)
Il prototipo non ha autenticazione e usa il server di sviluppo di Flask: va eseguito sul PC o in una rete fidata. Per l'uso in
azienda servono un server applicativo, utenti con ruoli (capocantiere: solo rapportino; amministrazione: tutto), connessione
cifrata (HTTPS) e un database multiutente (PostgreSQL).
