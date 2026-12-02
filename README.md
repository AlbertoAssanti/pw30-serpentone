# PW 30 – Monitoraggio economico-operativo del cantiere "Serpentone"

Prototipo di piattaforma digitale per il monitoraggio economico-operativo di un processo produttivo in ottica Industry 4.0 e 5.0,
applicato alla commessa Coget S.r.l. di messa in sicurezza della scala di accesso alla spiaggia dei Maronti (Barano d'Ischia).
Project work di laurea, Università Telematica Pegaso, CdS Informatica per le Aziende Digitali (L-31).

## Che cosa fa
- raccoglie i dati di cantiere con un **rapportino digitale** (squadra, ore per voce di computo, mezzi, consumi, fermi con causale, eventi di sicurezza);
- importa i **costi del gestionale aziendale**, i **documenti dei fornitori** e i **formulari dei rifiuti**; registra uno alla volta
  i nuovi **stati di avanzamento (SAL)** e **formulari** con due servizi dedicati;
- calcola **15 indicatori** (produzione, produttività e costo unitario per voce, saturazione e costo dei mezzi ogni 100 € prodotti, OEE,
  costo dei fermi, consumi ed emissioni, Earned Value con margine di contribuzione, data di fine stimata e rischio penale, costo stimato a finire e margine stimato a fine lavori,
  rifiuti a recupero, costi insulari, giornate senza infortuni, movimentazione manuale dei carichi);
- rileva le **anomalie** e mostra tutto in una **dashboard web** con grafici SVG propri, senza librerie esterne, impaginata come una
  tavola di progetto: cartiglio, linea del tempo della commessa e scalinata dell'avanzamento per attività.

## Dati
- **Reali (pseudonimizzati)**: computo metrico e cronoprogramma del progetto esecutivo; rapportini dal 04/11 al 24/11/2026;
  movimenti del gestionale (201); documenti dei fornitori; 13 formulari dei rifiuti; costi di trasferta dal registro dell'ufficio
  (pernottamenti e vitto, solo totali per giorno); SAL n. 1–3 emessi prima della ripresa (138.000 € netti). Nessun nome di persona, targa,
  numero di documento o nome di fornitore: operai "Operaio 1–7", fornitori "Fornitore A, B…".
- **Prezzari pubblici**: costo orario dei mezzi (Prezzario Regione Campania 2025; tabella noli della Regione Siciliana 2024 per le
  classi che mancano), con la fonte scritta accanto a ogni mezzo; prezzo del gasolio dal MIMIT.
- **Stimati e dichiarati**: quantità prodotte dove il rapportino cartaceo non le riporta, consumi orari di riferimento, prezzi
  delle voci di variante, quote di lavori già contabilizzati alla ripresa (criteri in `database/baseline/costruisci_baseline.py`
  e nelle colonne `fonte` / `nota` dei CSV).
- **Proiezione (simulata)**: dal giorno dopo l'ultimo rapportino reale fino alla fine dei lavori, generata da `generatore/genera.py`
  con regole tarate sui dati reali (seme fisso: stessi dati a ogni esecuzione). Due scenari: **centrale** (l'inverno a metà
  classifica tra dieci simulati; il confronto si rifà con `python strumenti/confronta_semi.py`) e **sfavorevole** (ipotetico:
  inverno con il doppio delle giornate perse e rendimenti più bassi, per provare gli allarmi). Per caricare lo scenario
  sfavorevole: `python generatore/genera.py --stress` (con `--db percorso` si può scrivere un altro database), oppure `POST /api/simulazione` con `{"scenario": "stress"}`; la dashboard
  lo dichiara in alto. Per tornare allo scenario centrale basta cancellare `database/pw30.db` e riavviare.

## Requisiti e avvio
Python 3.12 o successivo e la libreria Flask.
```
pip install -r requirements.txt
python backend/app.py
```
Poi aprire **http://127.0.0.1:5000** nel browser.

**Solo dati reali.** Per usare il prototipo come in cantiere, senza la proiezione (il rapportino riparte dal giorno dopo
l'ultimo rapportino reale, la dashboard mostra solo i giorni veri):
```
python backend/app.py --solo-reali
```
Usa un secondo database (`database/pw30_reali.db`); quello con la proiezione (`database/pw30.db`) resta com'è. Per ripartire da
zero in una delle due modalità basta cancellare il suo file.
 Al primo avvio il database `database/pw30.db` viene creato con i dati reali e lo
scenario simulato (circa un secondo). Per ricrearlo da zero basta cancellare il file.

La dashboard si apre sull'ultimo giorno reale (24/11/2026); oltre quella data accanto alla data compare l'etichetta "proiezione".
Parametri utili nell'indirizzo della dashboard: `?al=2027-03-31` (data di analisi; date consigliate: `2026-11-24` ultimo giorno reale,
`2027-02-26` il momento più delicato dell'inverno, `2027-03-31`, `2027-06-30` fine dei lavori); `?scheda=rapportino` (apre direttamente il
rapportino digitale, il collegamento da dare al capocantiere).

**Dal telefono.** Il rapportino è pensato per lo smartphone (una colonna, campi grandi, più lavorazioni e mezzi nello stesso giorno,
giornata persa con la causale). Per provarlo dal telefono collegato alla stessa rete Wi-Fi del PC:
```
$env:PW30_RETE="1"       (PowerShell, il terminale di VS Code su Windows; nel Prompt dei comandi: set PW30_RETE=1;
                          su macOS/Linux: export PW30_RETE=1)
python backend/app.py
```
poi sul telefono `http://<indirizzo IP del PC>:5000/?scheda=rapportino` (l'indirizzo si legge con `ipconfig`). È un server di
sviluppo, senza autenticazione: da usare solo in una rete fidata.

## Test
```
python test/verifica_schema.py          # 28 valori di prova: SQL contro ricalcolo indipendente in Python; 16 vincoli del database
python test/verifica_dati_completi.py   # 64 valori sul database completo, tre date di controllo; riproducibilità dello scenario;
                                        # nessun dato simulato nel periodo dei dati reali
python test/test_api.py                 # 55 scenari d'uso sulle API (casi d'uso UC1–UC9), compresi gli scenari centrale e sfavorevole e l'avvio con soli dati reali
python test/come_windows.py test/test_api.py   # gli stessi scenari con la regola di Windows sui file aperti (portabilità)
```

## Struttura
```
backend/       app.py (API REST Flask), kpi.py (calcolo dei KPI e semafori), anomalie.py
database/      schema.sql (20 tabelle, rev. 5.1), crea_database.py (caricamento di baseline e dati reali), calendario.py (festività)
database/baseline/    computo.csv, voci.csv, attivita.csv, mezzi.csv, costruisci_baseline.py
database/dati_reali/  rapportini, presenze, produzione, mezzi, operai, movimenti del gestionale, materiali, formulari (pseudonimizzati)
generatore/    genera.py (proiezione: scenario centrale e sfavorevole)
frontend/      index.html, style.css, grafici.js (grafici SVG), dashboard.js; caratteri Gillius ADF (GPL con eccezione per i caratteri) e TeX Gyre Adventor (GUST Font License), con le licenze in frontend/font
test/          verifiche e test funzionali
strumenti/     confronta_semi.py (robustezza: dieci inverni simulati, con la prova della previsione dei costi); estrazione dai PDF del computo e del gestionale,
               pseudonimizzazione (richiedono pdfplumber; non servono per l'avvio)
docs/          api.md (API con esempi), fase2-kpi.md (indicatori), fase3-progettazione.md, fase4-prototipo.md (stime, generatore,
               risultati, limiti), registro-test.md (test e difetti), diagrammi D1–D5 con i sorgenti
```

## API
Documentazione completa, con il formato delle richieste, i controlli e gli esempi di risposta: `docs/api.md`.

| Metodo | Percorso | Descrizione |
|---|---|---|
| GET | /api/cantiere | dati della commessa, operai (pseudonimi) e causali di fermo |
| GET | /api/mezzi | anagrafica dei mezzi con costo orario di riferimento e fonte |
| GET | /api/voci?esecutore= | voci di computo e di variante |
| GET | /api/rapportini?da=&a= | rapportini del periodo |
| POST | /api/rapportini | nuovo rapportino (JSON), registrato in un'unica transazione |
| GET | /api/kpi/produzione?da=&a=&voce= | KPI 1, 2, 7 |
| GET | /api/kpi/mezzi?da=&a=&mezzo= | KPI 3, 4, 5, 6, 11 |
| GET | /api/kpi/commessa?al= | KPI 8, 9, 10 |
| GET | /api/kpi/sostenibilita?da=&a= | KPI 12, 13, 14, 15 |
| GET | /api/kpi/andamento?kpi=&al= | serie settimanale di un KPI |
| GET | /api/costi?da=&a=&categoria= | costi consuntivi con il perimetro dei costi effettivi |
| GET | /api/anomalie?stato=&al= | anomalie |
| PATCH | /api/anomalie/{id} | chiude un'anomalia |
| GET, PUT | /api/parametri | lettura e modifica di parametri e soglie |
| POST | /api/import/impresus | importa un CSV di movimenti del gestionale (senza doppioni) |
| POST | /api/simulazione | rigenera la proiezione (seme, fine, scenario centrale o sfavorevole) |
| POST | /api/sal | registra un SAL (numero automatico, data non anteriore all'ultimo) |
| POST | /api/rifiuti | registra un formulario dei rifiuti e restituisce il KPI 12 aggiornato |

Esempio di rapportino:
```json
{"data": "2027-07-01", "meteo": "sereno",
 "presenze": [{"operaio": "Operaio 1", "ore": 8}, {"operaio": "Operaio 4", "ore": 8}],
 "produzione": [{"voce": 46, "quantita": 5, "ore_uomo": 6}],
 "mezzi": [{"mezzo": "MEZ-JCB48Z", "ore_disponibili": 8, "ore_lavoro": 6, "litri": 24}],
 "fermi": [{"causale": "TURISMO", "ore": 1}],
 "eventi": [{"tipo": "osservazione", "descrizione": "Bagnanti nell'area di carico"}]}
```

## Note
Il prototipo è uno strumento di studio: non sostituisce la contabilità dei lavori né il gestionale aziendale.
