# Fase 3 – Progettazione del sistema (rev. 5.1 del 27/11/2026; rev. 5 del 26/11; rev. 4 del 25/11 all'avvio della Fase 4; rev. 3.1 e rev. 2 del 24/11 dopo la revisione di controllo)

## 1. Requisiti
**Funzionali**
1. Importare i dati reali: baseline (computo, cronoprogramma), costi da Impresus (CSV), SAL, formulari rifiuti.
2. Generare dati simulati di cantiere (rapportino digitale giornaliero), riproducibili (stesso "seme" = stessi dati).
3. Registrare un nuovo rapportino tramite API.
4. Calcolare i 15 KPI per giorno e per settimana e storicizzarli.
5. Rilevare e registrare le anomalie.
6. Mostrare una dashboard web in tre schede, con filtri per periodo, mezzo e voce di computo, semafori e andamenti nel tempo.
7. Modificare parametri e soglie senza toccare il codice.

**Non funzionali**
- Leggero: deve girare su un normale PC portatile, senza server esterni né connessione a internet (nessuna libreria esterna nel browser).
- Semplice da installare: Python + una sola libreria (Flask).
- Dati personali assenti: operai solo come pseudonimi, nessuna targa.
- Ogni dato porta con sé la propria fonte (reale / simulato / Impresus).

## 2. Architettura (quattro livelli, come chiede la traccia) – diagramma D1
| Livello | Componente | Tecnologia | Ruolo |
|---|---|---|---|
| Acquisizione (input) | Importatore dati reali; generatore di dati simulati; in prospettiva, telematica dei mezzi | Python | trasforma le fonti in record del database |
| Memorizzazione | Database relazionale | SQLite (un file) | conserva anagrafiche, rilevazioni, costi, anomalie, storico KPI |
| Elaborazione | Back-end e API REST | Python + Flask | calcola KPI e anomalie, espone i dati in JSON |
| Presentazione (output) | Dashboard web | HTML, CSS, JavaScript; grafici SVG generati dal codice | visualizza KPI, semafori, andamenti; filtri |

**Collegamento con l'architettura dei calcolatori:** il sistema replica a livello applicativo lo schema di Von Neumann (unità di ingresso → unità di elaborazione → memoria → unità di uscita) e il modello client-server: il browser (client) chiede i dati al server Flask con richieste HTTP; il server interroga la memoria persistente (database su disco) e restituisce risultati elaborati. Si distinguono memoria volatile (calcoli in RAM durante la richiesta) e memoria permanente (file SQLite), e l'elaborazione "su richiesta" (KPI calcolati quando servono) da quella "batch" (ricalcolo notturno dello storico).

**Scelte tecnologiche (motivazioni)**
- Python: linguaggio studiato nel corso, librerie standard per CSV, date e SQLite.
- Flask: micro-framework, poche righe per un'API REST; adatto a un prototipo.
- SQLite: nessun server da installare, un solo file, SQL standard; migrabile a PostgreSQL in produzione.
- Grafici SVG scritti in JavaScript, senza librerie esterne (decisione della revisione del 24/11/2026, al posto di Chart.js): la dashboard funziona senza connessione anche in sede di discussione, non dipende da file di terzi, ha uno stile grafico coerente con i diagrammi della tesi ed è un'occasione per applicare quanto studiato in Tecnologie Web (SVG, DOM). I tipi di grafico necessari sono pochi: linee per gli andamenti, barre per costi e fermi per causale, indicatori a semaforo.

## 3. Modello dei dati (20 tabelle in 4 gruppi) – diagrammi D2a e D2
La progettazione segue il percorso del corso di Basi di dati: **schema concettuale E-R (D2a)** → **schema logico relazionale (D2)** → **SQL** (`database/schema.sql`).
- D2a: 15 entità e 17 associazioni con cardinalità (min, max) e attributi delle associazioni.
- Traduzione verso il logico: le associazioni uno-a-molti diventano chiavi esterne (es. REGISTRA → `rapportino.cantiere_id`); le associazioni molti-a-molti con attributi diventano tabelle (PRODUZIONE → `produzione`, PRESENZA → `presenza`, UTILIZZO → `utilizzo_mezzo`); la partecipazione facoltativa (0,1) diventa una chiave esterna che ammette valore nullo (RIGUARDA → `fermo.mezzo_id`; ARTICOLA → `voce_computo.attivita_id`).
- Nel logico si aggiungono le tabelle di servizio (`parametro`, `kpi_valore`) e i collegamenti facoltativi per i controlli di coerenza (`costo.mezzo_id`, `costo.operaio_id`, `rifiuto.mezzo_id`).
- Scelta del DBMS: SQLite per il prototipo (nessun server da installare, SQL standard); PostgreSQL, usato nel corso di Basi di dati, come soluzione per l'uso in azienda.
1. **Anagrafiche:** cantiere, attivita (cronoprogramma), voce_computo, mezzo, operaio (pseudonimi), causale_fermo, parametro.
2. **Rilevazioni giornaliere (rapportino digitale):** rapportino, presenza, produzione, utilizzo_mezzo, fermo, evento_sicurezza, sospensione.
3. **Economia e ambiente:** costo (con categoria normalizzata e categoria d'origine del gestionale), consegna_materiale, sal, rifiuto.
4. **Risultati:** anomalia, kpi_valore (storico).
Schema completo e vincoli di integrità: `database/schema.sql`.

**Scelte di modellazione rilevanti**
- `fermo.mezzo_id` vuoto = fermo di cantiere (meteo, turismo, traghetto…); valorizzato = fermo del mezzo.
- `costo.categoria_origine` conserva la categoria del gestionale: la piattaforma normalizza le categorie (es. traghetti e alloggi → logistica_insulare).
- `costo.mezzo_id` collega un eventuale documento di spesa al mezzo (dalla rev. 5 non serve più a riconciliare i rapportini con il gestionale).
- `voce_computo.esecutore` distingue lavorazioni Coget e in subappalto (perimetro dei KPI di produzione).
- `sospensione` esclude i giorni formalmente sospesi dal tempo disponibile.
- `consegna_materiale.costo_registrato` evita il doppio conteggio quando lo stesso documento è sia cartaceo sia nel gestionale.
- `cantiere` separa importo dei lavori a computo, ribasso, importo netto contrattuale (base della penale), importo della variante e lavori già contabilizzati alla ripresa: servono al calcolo dell'Earned Value sul solo periodo dalla ripresa.
- `attivita.numero` identifica le attività, perché nel cronoprogramma originale i codici H e I si ripetono.
- `voce_computo.movimentazione_manuale` contrassegna le voci con movimentazione manuale dei carichi (KPI 15), distinte dal generico tipo di lavorazione.
- Vincoli CHECK, chiavi esterne, vincoli di unicità e un trigger impediscono dati incoerenti: ore di lavoro > ore disponibili, ore > 12 per operaio o per fermo, causale inesistente, fermo di cantiere con un mezzo (o fermo di mezzo senza mezzo), due rapportini nello stesso giorno, categoria di costo non prevista, sospensione con date invertite, voce di computo duplicata, qualifica fuori elenco o costo orario nullo, voce di contratto numerata come variante, consegna con quantità nulla o categoria non prevista (15 vincoli verificati, con quantità alla ripresa oltre la prevista).

**Normalizzazione delle categorie del gestionale (regole dell'importatore)**
| Movimenti Impresus | Categoria nella piattaforma |
|---|---|
| Dipendenti a ore | manodopera, **solo per confronto** (fonte "impresus"): il costo effettivo della manodopera lo calcola la piattaforma dalle ore dei rapportini per qualifica (fonte "calcolato") |
| Giornate dei mezzi (Macchine, tariffa giornaliera) | mezzi, conservate come dato d'origine ma escluse dai costi effettivi: il costo dei mezzi è calcolato dalle ore di lavoro reali al costo orario dei prezzari pubblici (rev. 5) |
| Traghetti, aliscafi, abbonamenti e prenotazioni; alloggi (registrati in Dipendenti, Materiali o Spese intere); noleggi di auto e scooter e relativo carburante; vitto in trasferta | logistica_insulare |
| Cottimisti | subappalto |
| Materiali di consumo e carburante del gruppo elettrogeno | materiali (il carburante entra anche nel KPI 6) |
| Noleggi di attrezzature (es. bagno chimico) | noleggi |
| Ripartizione dei costi generali | generali (escluse da AC e dai costi diretti) |
| Garanzie, polizza CAR, analisi dei rifiuti, utenze | altro (costi indiretti di commessa) |
**Costi calcolati (rev. 3, 25/11/2026):** il back-end genera righe di costo con fonte "calcolato": manodopera = Σ ore × costo orario della qualifica; mezzi = ore di lavoro × (costi fissi annui / ore annue + costo variabile orario) + litri × prezzo del gasolio. I costi effettivi (AC) e i costi diretti usano queste righe e i documenti di spesa delle altre categorie; le righe di manodopera e mezzi del gestionale non vi entrano. Schema: nuovo campo `mezzo.costo_variabile_orario`, nuovo valore "calcolato" per `costo.fonte` (sempre 19 tabelle).

**Rev. 3.1 (25/11/2026, qualifiche reali):** la tabella `operaio` accoglie la qualifica `tecnico` (assistente tecnico di cantiere), il campo `mansione` (com'è descritta nel gestionale) e il campo `fonte_costo` (prezzario, tabelle ministeriali o stima), così ogni costo orario dichiara da dove viene; il costo orario deve essere positivo. Il test usa la composizione reale della squadra (3 specializzati, 1 qualificato, 1 comune, 1 tecnico) e due nuovi vincoli (qualifica fuori elenco, costo nullo): 21 valori su 21, **11 vincoli** rifiutati, 19 tabelle.

**Rev. 5 (26/11/2026, decisione dell'azienda sui costi dei mezzi):**
- `mezzo`: i campi dei costi fissi e variabili annui e il nolo di riferimento sono sostituiti da `costo_orario_riferimento` (costo orario della macchina in funzione, senza conducente, dal prezzario pubblico; deve essere positivo) e `fonte_costo` (prezzario e codice della voce); resta `consumo_orario_scheda`. Costo calcolato dei mezzi = ore di lavoro × (costo orario − consumo di riferimento × prezzo del gasolio) + litri riforniti × prezzo del gasolio; il costo di un'ora di fermo è la stessa quota senza carburante;
- `anomalia.tipo`: tolti i due tipi di confronto con il gestionale, aggiunti `rapportino_mancante` e `manutenzione_in_scadenza`;
- `parametro`: nuovi `prezzo_gasolio` (1,80 €/l, MIMIT), `ore_manutenzione` (250), `maggiorazione_straordinario` (0,35), `scenario_stress` (0 o 1);
- costo della manodopera calcolato con la maggiorazione dello straordinario se un rapportino cade di sabato;
- nuova attività 14 del cronoprogramma ("lavorazioni di variante, distribuite sul periodo"), che raccoglie la voce di variante senza dettaglio: così il valore pianificato rispetta la regola della Fase 2 (difetto D16);
- nuovo modulo `database/calendario.py` (festività e chiusura natalizia), usato dal generatore e dal controllo dei rapportini mancanti;
- creazione del database per svuotamento del file esistente invece che per cancellazione (compatibilità con Windows, difetto D7).
Test: 26 valori su 26, **16 vincoli** (nuovo: mezzo senza costo orario), 20 tabelle; 62 valori sul database completo; 41 scenari sulle API.

**Rev. 5.1 (27/11/2026, dati reali della contabilità e della trasferta):**
- `costo.fonte`: nuovo valore ammesso `registro`, per i costi presi da un registro dell'ufficio (pernottamenti e vitto della squadra in trasferta, solo totali per giorno); restano `calcolato`, `impresus`, `simulato`;
- `cantiere.valore_contabilizzato_ripresa` = 138.000 € (cumulato reale dei SAL n. 1–3); `sal` con i tre SAL reali, i successivi generati nella proiezione;
- nessuna nuova tabella né colonna: il KPI 9 aggiunge al risultato l'indicazione `in_avvio` (avanzamento sotto il 20%), calcolata e non memorizzata.
Test: 26 valori su 26, 16 vincoli, 20 tabelle; 62 valori sul database completo; 45 scenari sulle API (47 dal 28/11, con l'avvio a soli dati reali e l'avanzamento per attività restituito dal KPI 9 per la scalinata della dashboard; 50 con la previsione dei costi del KPI 10, che aggiunge campi calcolati al risultato senza modificare lo schema, 51 dal 29/11 con l'avvio del generatore da riga di comando e 55 con i due servizi dell'ufficio per SAL e formulari dei rifiuti, che scrivono nelle tabelle esistenti `sal` e `rifiuto`; 28 valori nella verifica dello schema e 64 sul database completo).

**Rev. 4 (25/11/2026, avvio della Fase 4):**
- nuova tabella `consegna_materiale` (gruppo economia): righe dei DDT, delle proforma e delle fatture dei fornitori, con quantità, prezzo facoltativo (arriva con la fattura), voce di computo e rapportino d'uso facoltativi e il contrassegno `costo_registrato`. Il costo effettivo dei materiali resta nella tabella `costo`: la consegna serve a collegare il materiale alla lavorazione, a distinguere data di consegna e data d'uso e a calcolare il costo unitario per voce, senza contare due volte lo stesso importo;
- `voce_computo.origine` (contratto o variante; le voci di variante sono numerate da 101) e `voce_computo.fonte_prezzo` (computo o stima);
- `mezzo.nolo_riferimento_orario`: nolo senza operatore di un mezzo equivalente, per il KPI 11 (sostituito nella rev. 5).
- `voce_computo.quantita_ripresa`: quantità già contabilizzata alla ripresa (stima per voce), base di PV ed EV sul residuo.
Test a doppio calcolo esteso al margine di contribuzione e al costo unitario per voce: **26 valori su 26** coincidono, **15 vincoli** rifiutano i dati incoerenti, 20 tabelle. D1 aggiornato (20 tabelle; DDT dei fornitori tra i dati importati). Diagrammi D2 e D2a aggiornati (la legenda del D2 è stata compattata sotto la tabella dei parametri per fare posto alla nuova tabella).

**Mappatura dei dati reali**
| Fonte reale | Tabella | Trasformazione |
|---|---|---|
| Computo metrico (57 voci) | voce_computo | numero d'ordine e codice del prezzario; quantità, prezzo, manodopera unitaria; tipo di lavorazione; esecutore; contrassegno di movimentazione manuale |
| Cronoprogramma (13 attività) | attivita | numero d'ordine come identificativo (i codici originali si ripetono); riproporzionato sui 252 giorni dal 04/11/2026 |
| Impresus (stampa del 25/11/2026: 201 movimenti) | costo, operaio | estrazione dal PDF (`strumenti/estrai_stampa_gestionale.py`) e pseudonimizzazione (`strumenti/pseudonimizza_stampa.py`); categorie normalizzate; nessun nome, targa o numero di documento |
| 3 SAL | sal | importi arrotondati |
| 13 FIR | rifiuto | EER, tonnellate, operazione, destinazione anonima |
| Verbale di sospensione | sospensione | 04/08–04/11/2026 |
| Registro spese automezzi | mezzo | costi fissi annui (ammortamento economico o leasing, assicurazione, bollo, revisioni), costo variabile orario; la tariffa del gestionale solo come informazione |
| Rapportini 04–24/11 (12 fogli) | rapportino (fonte = reale), presenza, utilizzo_mezzo, fermo | quantità del mattonato (voce 32) e della soletta (voce 31); giornate perse per maltempo come fermo di cantiere |
| Anagrafica risorse del gestionale | operaio | qualifica e mansione con pseudonimo; costo orario per qualifica con fonte dichiarata |
| DDT, proforma e fatture dei fornitori | `consegna_materiale` (rev. 4, Fase 4); `costo` solo quando c'è l'importo | fornitori pseudonimizzati; collegamento a voce e rapportino d'uso |
| Verbali e contratto | cantiere | date di ripresa e di fine, importo netto contrattuale, lavori già contabilizzati, penale |

## 4. Casi d'uso (UML) – diagramma D3
Attori: **Capocantiere**, **Ufficio gestionale** (amministratore gestionale), **Direzione**. Il gestionale Impresus non è un attore: l'ufficio esporta un file CSV e lo importa (UC3); il gestionale non dialoga direttamente con la piattaforma. Il generatore di dati è una parte del sistema, non un attore esterno: lo avvia l'ufficio (UC8).
| Caso d'uso | Attore | Relazioni |
|---|---|---|
| UC1 Registrare il rapportino giornaliero | Capocantiere | «include» UC9 |
| UC2 Segnalare un evento di sicurezza | (dal rapportino) | «extend» UC1: si apre solo se c'è un evento |
| UC3 Importare i costi dal gestionale (CSV) | Ufficio gestionale | «include» UC9 |
| UC4 Registrare SAL e formulari rifiuti | Ufficio gestionale | «include» UC9 |
| UC5 Consultare la dashboard e filtrare | Ufficio gestionale, Direzione | – |
| UC6 Gestire le anomalie | Ufficio gestionale | – |
| UC7 Modificare parametri e soglie | Ufficio gestionale | – |
| UC8 Generare lo scenario simulato | Ufficio gestionale | «include» UC9 |
| UC9 Calcolare e storicizzare KPI e anomalie | nessuno (eseguito dal sistema) | incluso da UC1, UC3, UC4, UC8 |

## 5. Sequenze principali (UML) – diagrammi D4 e D5
**S1 – Consultazione della dashboard:** Browser → GET /api/kpi/mezzi?da=…&a=…&mezzo=… → Flask valida i parametri → query SQL su SQLite → calcolo KPI e semafori in Python → risposta JSON → il codice JavaScript della dashboard disegna grafici SVG e semafori.
**S2 – Registrazione del rapportino:** Capocantiere (modulo web) → POST /api/rapportini (JSON) → validazione → inserimento in rapportino, presenza, produzione, utilizzo_mezzo, fermo → ricalcolo dei KPI del giorno → controllo anomalie (es. consumo fuori soglia) → risposta 201 con eventuali anomalie. L'inserimento (messaggio 2.2) è una transazione: se una scrittura fallisce non si salva nulla.

**Diagrammi (cartella `docs/diagrammi/`, sorgenti in `docs/diagrammi/sorgenti/`):** D1 architettura del sistema · D2a schema concettuale E-R · D2 schema logico · D3 casi d'uso · D4 sequenza di consultazione · D5 sequenza di registrazione del rapportino. Disegnati con uno stile unico pensato per la stampa (testo a circa 7–8 pt sulla pagina, leggibili anche in bianco e nero), generati da codice Python in SVG e PNG a circa 320 dpi; D2a e D2 vanno su pagine orizzontali.

## 6. API REST (JSON)
| Metodo | Percorso | Descrizione |
|---|---|---|
| GET | /api/cantiere | dati della commessa e parametri contrattuali |
| GET | /api/mezzi | anagrafica mezzi |
| GET | /api/voci | voci di computo (filtro esecutore) |
| GET | /api/rapportini?da&a | rapportini del periodo |
| POST | /api/rapportini | inserisce un rapportino completo |
| GET | /api/kpi/produzione?da&a&voce | KPI 1, 2, 7 |
| GET | /api/kpi/mezzi?da&a&mezzo | KPI 3, 4, 5, 6, 11 |
| GET | /api/kpi/commessa?al | KPI 8, 9, 10 |
| GET | /api/kpi/sostenibilita?da&a | KPI 12, 13, 14, 15 |
| GET | /api/kpi/andamento?kpi&periodo&ambito | serie storica di un KPI |
| GET | /api/costi?da&a&categoria | costi consuntivi |
| GET | /api/anomalie?stato | elenco anomalie |
| PATCH | /api/anomalie/{id} | chiude un'anomalia |
| GET / PUT | /api/parametri | lettura e modifica di soglie e coefficienti |
| POST | /api/import/impresus | importa un CSV del gestionale |
| POST | /api/simulazione | rigenera la proiezione (seme, periodo, scenario centrale o sfavorevole) |
| POST | /api/sal | registra un SAL (UC4): numero automatico, data non anteriore all'ultimo SAL, importo positivo |
| POST | /api/rifiuti | registra un formulario dei rifiuti (UC4): codice EER e operazione R/D controllati; restituisce il KPI 12 aggiornato |

## 7. Generatore di dati simulati (impostazione; dettagli in Fase 4)
- Periodo: dal giorno dopo l'ultimo rapportino reale fino alla fine dei lavori (**proiezione dichiarata**); i giorni con rapportino reale (dal 04/11 al 24/11, aggiornati a ogni nuova consegna) restano reali e la dashboard si apre sull'ultimo di essi.
- Calendario: giorni lavorativi lun–ven; esclusi festivi, chiusura natalizia e sospensioni; nessun sabato (prassi dell'impresa).
- Due scenari: centrale (l'inverno a metà classifica tra dieci simulati) e sfavorevole (ipotetico), scelti come parametro della simulazione.
- Squadra: 3–7 operai da 8 h, in base al tipo di lavoro, come nei rapportini reali (6–7 con escavatore nelle demolizioni, 3 nei lavori di dettaglio); costo orario parametrico.
- Produzione: per ogni attività in corso secondo il cronoprogramma, quantità giornaliera = produttività standard × fattore casuale (calibrato sul dato reale del mattonato).
- Mezzi: ore di lavoro e consumi da distribuzioni attorno ai valori di scheda; guasti rari (probabilità parametrica).
- Fermi di cantiere: meteo (più probabile in inverno), traghetto (mare mosso), affollamento turistico (da maggio).
- Rilavorazioni: piccola percentuale casuale; eventi di sicurezza: rari.
- Seme casuale fisso → risultati riproducibili nei test e negli screenshot.

## 8. Struttura del progetto (repository)
```
pw30-serpentone/
  README.md
  requirements.txt          (Flask)
  database/schema.sql
  database/dati_reali/      (CSV pseudonimizzati)
  generatore/genera.py
  backend/app.py            (API Flask)
  backend/kpi.py            (calcolo KPI e semafori)
  backend/anomalie.py
  frontend/index.html, style.css, dashboard.js, grafici.js
  test/                      (test funzionali)
  strumenti/                 (estrazione e pseudonimizzazione dei dati reali; richiede pdfplumber, non serve per avviare il prototipo)
  docs/                      (progettazione, diagrammi D1–D5 e loro sorgenti)
```

## 9. Corrispondenza con la traccia PW 30

**Obiettivi formativi della traccia**
| Obiettivo | Dove è dimostrato |
|---|---|
| Analizzare un processo produttivo individuando i dati utili al controllo economico-gestionale | analisi del processo del cantiere e delle fonti dei dati (elaborato) |
| Progettare un'architettura con generatore, front-end, back-end API e database | §2, D1 |
| Applicare l'architettura dei calcolatori a raccolta, elaborazione, memorizzazione e visualizzazione | §2 |
| Generatore di dati simulati su produzione, consumi, tempi, fermi e scarti | §7, Fase 4 |
| Dashboard in HTML, CSS e JavaScript, "anche tramite framework" | dashboard senza framework, scelta motivata in §2 |
| Back-end in Python, Java o altro linguaggio a oggetti | Python con Flask |
| Base dati per macchinari, rilevazioni, produzione, costi, anomalie e indicatori | §3 |
| Calcolare e visualizzare produttività, efficienza, costo dei fermi, consumo energetico e tasso di scarto | KPI 2, 4, 5, 6, 7 |
| Documentare architettura, modello dei dati, API, dashboard e test | §2–§6, `docs/`, registro dei test |

**Prototipo**
| Richiesta della traccia | Dove è soddisfatta | Stato |
|---|---|---|
| Generatore di dati simulati: macchine, produzione, tempi, fermi, scarti, consumi | `generatore/genera.py` (§7, Fase 4): ore e litri dei mezzi, quantità per voce, ore della squadra, fermi per causale, rilavorazioni, rifiuti, consumi; due scenari; seme fisso; prova su dieci semi (`strumenti/confronta_semi.py`) | fatto |
| Database: macchinari, rilevazioni, produzione, costi, anomalie, indicatori | 20 tabelle (§3): mezzo; rapportino, presenza, utilizzo_mezzo, fermo; produzione; costo; anomalia; kpi_valore | fatto |
| Back-end API che calcola i KPI | Flask, 18 servizi (§6), `docs/api.md` | fatto |
| Dashboard web con indicatori e grafici | cinque schede, grafici SVG propri, semafori, filtri, rapportino digitale | fatto |
| Architettura dei calcolatori | §2 (Von Neumann, client-server, memoria volatile e permanente), D1 | fatto |
| "Generare o importare" i dati; costo orario della macchina o del reparto | generatore (UC8) e importatori (UC3, UC4); `mezzo.costo_orario_riferimento`, costo orario per qualifica | fatto |

**KPI di esempio della traccia**
| KPI della traccia | KPI della piattaforma |
|---|---|
| Produzione giornaliera | KPI 1 |
| Produttività oraria | KPI 2 |
| Efficienza | KPI 4 (OEE semplificato) |
| Percentuale di scarto | KPI 7 (rilavorazioni: in cantiere lo scarto è il lavoro rifatto); in più KPI 12 sui rifiuti |
| Consumo energetico per unità prodotta | KPI 6 (litri per unità di voce e per 1.000 € prodotti, CO₂) |
| Costo stimato dei fermi macchina | KPI 5 |
| Saturazione delle macchine | KPI 3 |
| Andamento dei costi nel tempo | KPI 8 e serie storiche (`/api/kpi/andamento`); previsione del costo a finire nel KPI 10 |
Oltre la traccia: KPI 9–11 (Earned Value, fine stimata e penale, costo dei mezzi sul prodotto) e KPI 12–15 per l'ottica Industry 5.0 (rifiuti a recupero, logistica insulare, giornate senza infortuni, movimentazione manuale).

## 10. Verifica eseguita
**Prima verifica (mattina del 24/11):** lo schema si crea e ogni KPI ha la sua interrogazione SQL eseguibile.

**Verifica rafforzata (revisione di controllo, pomeriggio del 24/11):** la prima verifica controllava che le interrogazioni restituissero un risultato, non che fosse quello giusto. Lo script `test/verifica_schema.py` ora calcola ogni KPI in due modi indipendenti (interrogazione SQL del back-end e ricalcolo in Python puro sugli stessi dati di prova, costruiti sul caso reale: mattonato 553,11 m², squadra di 6, tariffe interne, importi contrattuali) e confronta i risultati: **21 valori su 21 coincidono** (KPI 1–15, con PV, EV, AC, SPI, CPI e penale). Nove vincoli d'integrità rifiutano correttamente i dati incoerenti (11 dalla rev. 3.1) e lo schema conta 19 tabelle. Il confronto ha fatto emergere quattro errori di impostazione, ora corretti anche nella Fase 2: produttività standard calcolata con la tariffa interna, OEE che mescolava ore dei mezzi e ore della squadra, valore pianificato che partiva da zero ignorando i lavori già contabilizzati (allora stimati in 150.000 €, poi 138.000 € dai SAL reali), penale calcolata sull'importo sbagliato.

**Controllo di copertura KPI ↔ schema ↔ API:** KPI 1, 2, 7 (produzione, voce_computo, operaio) → /api/kpi/produzione; KPI 3, 4, 5, 6, 11 (utilizzo_mezzo, fermo, mezzo, parametro) → /api/kpi/mezzi; KPI 8, 9, 10 (costo, sal, attivita, voce_computo, cantiere) → /api/kpi/commessa; KPI 12, 13, 14, 15 (rifiuto, costo, evento_sicurezza, presenza, produzione) → /api/kpi/sostenibilita. Le sei tipologie di anomalia della Fase 2 corrispondono ai valori ammessi in anomalia.tipo (dalla rev. 5: guasto, sicurezza, kpi_rosso, consumo_fuori_soglia, rapportino_mancante, manutenzione_in_scadenza). Il gruppo elettrogeno si registra come mezzo di tipo "attrezzatura" (consumi nel KPI 6). I codici EER si salvano nel formato "17 09 04" (l'importatore normalizza "17.09.04" dei formulari). Le date della stagione balneare sono parametri numerici nel formato MMGG (es. 601 = 1° giugno).

Punto chiuso nella revisione del 24/11/2026: i grafici sono SVG generati dal codice (nessuna dipendenza esterna nel browser).
