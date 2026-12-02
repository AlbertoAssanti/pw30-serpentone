-- PW 30 – Piattaforma di monitoraggio economico-operativo del cantiere "Serpentone" (Coget S.r.l.)
-- Schema del database (SQLite). Versione di progettazione – Fase 3, rev. 2 (revisione del 24/11/2026:
-- importi contrattuali separati, numerazione attività, flag di movimentazione manuale, trigger fermo/causale;
-- rev. 3 del 25/11/2026: costo variabile orario dei mezzi, costi 'calcolati' distinti da quelli del gestionale;
-- rev. 3.1 del 25/11/2026: qualifica 'tecnico', mansione e fonte del costo orario dell'operaio;
-- rev. 4 del 25/11/2026: voci di variante, quantità già contabilizzate alla ripresa, nolo di riferimento dei mezzi,
-- consegne dei materiali (20 tabelle);
-- rev. 5.1 del 27/11/2026: fonte di costo 'registro' (pernottamenti e vitto dal registro dell'ufficio).
-- rev. 5 del 26/11/2026: costo orario dei mezzi da prezzario pubblico (scelta aziendale: i rapportini non portano costi
-- interni dei mezzi); nessun confronto con il gestionale tra le anomalie (rapportino mancante, manutenzione in scadenza)).
PRAGMA foreign_keys = ON;

-- =========================================================
-- 1. ANAGRAFICHE
-- =========================================================
CREATE TABLE cantiere (
    id                         INTEGER PRIMARY KEY,
    codice                     TEXT NOT NULL UNIQUE,       -- es. CD-BI-3-032
    nome                       TEXT NOT NULL,
    committente                TEXT NOT NULL,
    data_ripresa               DATE NOT NULL,              -- consegna totale e ripresa: 04/11/2026
    data_fine_contrattuale     DATE NOT NULL,              -- 14/07/2027 (252 giorni)
    importo_lavori_computo     REAL NOT NULL,              -- lavori a base di progetto, esclusi oneri di sicurezza
    ribasso                    REAL NOT NULL DEFAULT 0 CHECK (ribasso >= 0 AND ribasso < 1),
    importo_netto_contrattuale REAL NOT NULL,              -- base della penale (lavori ribassati + oneri di sicurezza)
    importo_variante_netto     REAL NOT NULL DEFAULT 0,    -- parametro: non noto al momento dell'analisi
    valore_contabilizzato_ripresa REAL NOT NULL DEFAULT 0, -- lavori già contabilizzati (SAL) alla ripresa
    penale_per_mille           REAL NOT NULL DEFAULT 1.0,  -- 1‰ al giorno
    penale_max                 REAL NOT NULL DEFAULT 0.10  -- 10% dell'importo netto
);

CREATE TABLE attivita (                                    -- cronoprogramma (baseline dei tempi)
    id               INTEGER PRIMARY KEY,
    cantiere_id      INTEGER NOT NULL REFERENCES cantiere(id),
    numero           INTEGER NOT NULL,                     -- n. d'ordine (i codici originali A–I si ripetono)
    codice           TEXT NOT NULL,                        -- codice del cronoprogramma originale
    descrizione      TEXT NOT NULL,
    inizio_previsto  DATE NOT NULL,
    fine_prevista    DATE NOT NULL,
    UNIQUE (cantiere_id, numero),
    CHECK (fine_prevista >= inizio_previsto)
);

CREATE TABLE voce_computo (                                -- baseline economica e quantità
    id                    INTEGER PRIMARY KEY,
    cantiere_id           INTEGER NOT NULL REFERENCES cantiere(id),
    attivita_id           INTEGER REFERENCES attivita(id),
    numero                INTEGER NOT NULL,                -- n. d'ordine nel computo metrico (1–57); variante da 101
    codice_prezzario      TEXT,                            -- es. CAM25_R02.060.050.A
    descrizione           TEXT NOT NULL,
    unita_misura          TEXT NOT NULL,                   -- m2, m3, kg, cad...
    quantita_prevista     REAL NOT NULL CHECK (quantita_prevista >= 0),
    quantita_ripresa      REAL NOT NULL DEFAULT 0,         -- quantità già contabilizzata alla ripresa (stima)
                                                           -- il residuo (prevista − ripresa) è la base di PV ed EV
    prezzo_unitario       REAL NOT NULL CHECK (prezzo_unitario >= 0),
    manodopera_unitaria   REAL NOT NULL DEFAULT 0,         -- €/unità di manodopera dall'analisi prezzi
    tipo_lavorazione      TEXT NOT NULL DEFAULT 'meccanizzata'
                          CHECK (tipo_lavorazione IN ('meccanizzata','manuale','mista')),
    esecutore             TEXT NOT NULL DEFAULT 'coget'
                          CHECK (esecutore IN ('coget','subappalto')),
    movimentazione_manuale INTEGER NOT NULL DEFAULT 0      -- 1 = movimentazione manuale dei carichi
                          CHECK (movimentazione_manuale IN (0,1)),  --     (D.Lgs. 81/2008, Titolo VI): KPI 15
    origine               TEXT NOT NULL DEFAULT 'contratto' CHECK (origine IN ('contratto','variante')),
    fonte_prezzo          TEXT NOT NULL DEFAULT 'computo' CHECK (fonte_prezzo IN ('computo','stima')),
    UNIQUE (cantiere_id, numero),
    CHECK (origine = 'variante' OR numero BETWEEN 1 AND 100),
    CHECK (quantita_ripresa >= 0 AND quantita_ripresa <= quantita_prevista)
);

CREATE TABLE mezzo (
    id                     INTEGER PRIMARY KEY,
    codice                 TEXT NOT NULL UNIQUE,           -- es. MEZ-JCB48Z (senza targhe)
    descrizione            TEXT NOT NULL,
    tipo                   TEXT NOT NULL,                  -- miniescavatore, minipala, autocarro...
    titolo                 TEXT NOT NULL CHECK (titolo IN ('proprieta','leasing','noleggio')),
    costo_orario_riferimento REAL NOT NULL CHECK (costo_orario_riferimento > 0),
                                                           -- €/h della macchina in funzione, senza conducente (il conducente è già
                                                           -- tra le ore della squadra), da prezzario pubblico: comprende carburante,
                                                           -- lubrificanti, manutenzione, ammortamento e assicurazione
    fonte_costo            TEXT NOT NULL,                  -- codice e prezzario da cui è preso il costo orario
    consumo_orario_scheda  REAL NOT NULL CHECK (consumo_orario_scheda >= 0),  -- l/h di riferimento
    telematica             INTEGER NOT NULL DEFAULT 0      -- 1 = già predisposto (kit Industria 4.0 / box)
);

CREATE TABLE operaio (                                     -- solo pseudonimi, nessun dato personale
    id            INTEGER PRIMARY KEY,
    codice        TEXT NOT NULL UNIQUE,                    -- "Operaio 1"...
    qualifica     TEXT NOT NULL CHECK (qualifica IN ('comune','qualificato','specializzato','tecnico')),
    mansione      TEXT,                                    -- es. conduttore di mezzi d'opera (dal gestionale)
    costo_orario  REAL NOT NULL CHECK (costo_orario > 0),  -- costo industriale orario per qualifica
    fonte_costo   TEXT NOT NULL DEFAULT 'prezzario'
                  CHECK (fonte_costo IN ('prezzario','tabelle_ministeriali','stima'))
);

CREATE TABLE causale_fermo (
    id           INTEGER PRIMARY KEY,
    codice       TEXT NOT NULL UNIQUE,
    descrizione  TEXT NOT NULL,
    ambito       TEXT NOT NULL CHECK (ambito IN ('mezzo','cantiere'))
);

CREATE TABLE parametro (                                   -- soglie e coefficienti modificabili
    chiave       TEXT PRIMARY KEY,
    valore       REAL NOT NULL,
    descrizione  TEXT NOT NULL
);

-- =========================================================
-- 2. RILEVAZIONI GIORNALIERE (rapportino digitale)
-- =========================================================
CREATE TABLE rapportino (
    id            INTEGER PRIMARY KEY,
    cantiere_id   INTEGER NOT NULL REFERENCES cantiere(id),
    data          DATE NOT NULL,
    meteo         TEXT,
    fonte         TEXT NOT NULL CHECK (fonte IN ('reale','simulato')),
    note          TEXT,
    UNIQUE (cantiere_id, data)
);

CREATE TABLE presenza (
    id             INTEGER PRIMARY KEY,
    rapportino_id  INTEGER NOT NULL REFERENCES rapportino(id) ON DELETE CASCADE,
    operaio_id     INTEGER NOT NULL REFERENCES operaio(id),
    ore            REAL NOT NULL CHECK (ore >= 0 AND ore <= 12),
    UNIQUE (rapportino_id, operaio_id)
);

CREATE TABLE produzione (
    id                    INTEGER PRIMARY KEY,
    rapportino_id         INTEGER NOT NULL REFERENCES rapportino(id) ON DELETE CASCADE,
    voce_id               INTEGER NOT NULL REFERENCES voce_computo(id),
    quantita              REAL NOT NULL CHECK (quantita >= 0),
    quantita_rilavorata   REAL NOT NULL DEFAULT 0 CHECK (quantita_rilavorata >= 0),
    ore_uomo              REAL NOT NULL CHECK (ore_uomo >= 0)
);

CREATE TABLE utilizzo_mezzo (
    id                 INTEGER PRIMARY KEY,
    rapportino_id      INTEGER NOT NULL REFERENCES rapportino(id) ON DELETE CASCADE,
    mezzo_id           INTEGER NOT NULL REFERENCES mezzo(id),
    ore_disponibili    REAL NOT NULL CHECK (ore_disponibili >= 0),
    ore_lavoro         REAL NOT NULL CHECK (ore_lavoro >= 0),
    litri_rifornimento REAL NOT NULL DEFAULT 0 CHECK (litri_rifornimento >= 0),
    UNIQUE (rapportino_id, mezzo_id),
    CHECK (ore_lavoro <= ore_disponibili)
);

CREATE TABLE fermo (
    id             INTEGER PRIMARY KEY,
    rapportino_id  INTEGER NOT NULL REFERENCES rapportino(id) ON DELETE CASCADE,
    mezzo_id       INTEGER REFERENCES mezzo(id),           -- NULL = fermo di cantiere
    causale_id     INTEGER NOT NULL REFERENCES causale_fermo(id),
    ore            REAL NOT NULL CHECK (ore > 0 AND ore <= 12)
);

-- Coerenza fermo/causale: un fermo di cantiere non ha mezzo, un fermo di mezzo sì.
CREATE TRIGGER tr_fermo_ambito BEFORE INSERT ON fermo
BEGIN
    SELECT RAISE(ABORT, 'fermo incoerente con l''ambito della causale')
    WHERE ((SELECT ambito FROM causale_fermo WHERE id = NEW.causale_id) = 'mezzo'    AND NEW.mezzo_id IS NULL)
       OR ((SELECT ambito FROM causale_fermo WHERE id = NEW.causale_id) = 'cantiere' AND NEW.mezzo_id IS NOT NULL);
END;

CREATE TABLE evento_sicurezza (
    id             INTEGER PRIMARY KEY,
    rapportino_id  INTEGER NOT NULL REFERENCES rapportino(id) ON DELETE CASCADE,
    tipo           TEXT NOT NULL CHECK (tipo IN ('quasi_incidente','incidente','osservazione')),
    descrizione    TEXT NOT NULL                           -- senza nomi
);

CREATE TABLE sospensione (                                 -- periodi formalmente sospesi (non tempo disponibile)
    id           INTEGER PRIMARY KEY,
    cantiere_id  INTEGER NOT NULL REFERENCES cantiere(id),
    data_inizio  DATE NOT NULL,
    data_fine    DATE NOT NULL,
    motivo       TEXT NOT NULL,
    CHECK (data_fine >= data_inizio)
);

-- =========================================================
-- 3. ECONOMIA E AMBIENTE
-- =========================================================
CREATE TABLE costo (                                       -- consuntivo: import Impresus + simulato
    id            INTEGER PRIMARY KEY,
    cantiere_id   INTEGER NOT NULL REFERENCES cantiere(id),
    data          DATE NOT NULL,
    categoria     TEXT NOT NULL CHECK (categoria IN
                  ('manodopera','mezzi','materiali','subappalto','logistica_insulare','noleggi','generali','altro')),
    categoria_origine TEXT,                                -- categoria com'era nel gestionale (per la qualità del dato)
    descrizione   TEXT NOT NULL,
    quantita      REAL,
    unita_misura  TEXT,
    importo       REAL NOT NULL,
    mezzo_id      INTEGER REFERENCES mezzo(id),            -- per la riconciliazione con il rapportino
    operaio_id    INTEGER REFERENCES operaio(id),
    fonte         TEXT NOT NULL CHECK (fonte IN ('impresus','calcolato','simulato','registro'))
    -- 'registro' = registro interno dell'ufficio non ancora nel gestionale (es. pernottamenti e vitto della squadra sull'isola).
    -- 'calcolato' = costo industriale calcolato dalla piattaforma dai rapportini (manodopera per qualifica,
    -- mezzi a costo orario effettivo). Le righe di manodopera e mezzi registrate nel gestionale ('impresus')
    -- restano solo per il confronto e il controllo di coerenza: non entrano nei costi effettivi (AC).
);

CREATE TABLE consegna_materiale (                          -- righe dei DDT e delle fatture dei fornitori
    id              INTEGER PRIMARY KEY,
    cantiere_id     INTEGER NOT NULL REFERENCES cantiere(id),
    data            DATE NOT NULL,                         -- data del documento
    fornitore       TEXT NOT NULL,                         -- pseudonimo (Fornitore A, B…)
    tipo_documento  TEXT NOT NULL CHECK (tipo_documento IN ('DDT','fattura','proforma')),
    documento       TEXT NOT NULL,                         -- identificativo interno, non il numero del fornitore
    articolo        TEXT NOT NULL,
    categoria       TEXT NOT NULL CHECK (categoria IN
                    ('materiale','attrezzatura minuta','sicurezza (DPI)','impianto di cantiere')),
    unita_misura    TEXT NOT NULL,
    quantita        REAL NOT NULL CHECK (quantita > 0),
    prezzo_unitario REAL CHECK (prezzo_unitario >= 0),     -- NULL finché non arriva la fattura
    voce_id         INTEGER REFERENCES voce_computo(id),   -- NULL = materiale di uso generale
    rapportino_id   INTEGER REFERENCES rapportino(id),     -- giorno d'uso, se noto (può differire dalla consegna)
    costo_registrato INTEGER NOT NULL DEFAULT 0 CHECK (costo_registrato IN (0,1))
    -- 1 = il costo è già nella tabella costo (dal gestionale): qui servono solo quantità e collegamenti,
    --     così lo stesso importo non è contato due volte nei costi effettivi (AC)
);

CREATE TABLE sal (                                         -- stati di avanzamento verso il committente (ricavi)
    id           INTEGER PRIMARY KEY,
    cantiere_id  INTEGER NOT NULL REFERENCES cantiere(id),
    numero       INTEGER NOT NULL,
    data         DATE NOT NULL,
    importo      REAL NOT NULL CHECK (importo >= 0),
    UNIQUE (cantiere_id, numero)
);

CREATE TABLE rifiuto (                                     -- dai formulari FIR
    id             INTEGER PRIMARY KEY,
    cantiere_id    INTEGER NOT NULL REFERENCES cantiere(id),
    data           DATE NOT NULL,
    numero_fir     TEXT,
    codice_eer     TEXT NOT NULL,                          -- es. 17 09 04
    tonnellate     REAL NOT NULL CHECK (tonnellate > 0),
    operazione     TEXT NOT NULL,                          -- R13, R5, D1...
    destinazione   TEXT NOT NULL CHECK (destinazione IN ('isola','terraferma')),
    mezzo_id       INTEGER REFERENCES mezzo(id),
    fonte          TEXT NOT NULL CHECK (fonte IN ('reale','simulato'))
);

-- =========================================================
-- 4. RISULTATI: ANOMALIE E STORICO DEI KPI
-- =========================================================
CREATE TABLE anomalia (
    id           INTEGER PRIMARY KEY,
    cantiere_id  INTEGER NOT NULL REFERENCES cantiere(id),
    data         DATE NOT NULL,
    tipo         TEXT NOT NULL CHECK (tipo IN
                 ('guasto','sicurezza','kpi_rosso','consumo_fuori_soglia','rapportino_mancante','manutenzione_in_scadenza')),
    riferimento  TEXT,                                     -- es. "mezzo=MEZ-JCB48Z"
    descrizione  TEXT NOT NULL,
    gravita      TEXT NOT NULL CHECK (gravita IN ('bassa','media','alta')),
    stato        TEXT NOT NULL DEFAULT 'aperta' CHECK (stato IN ('aperta','chiusa'))
);

CREATE TABLE kpi_valore (                                  -- storicizzazione per l'andamento nel tempo
    id           INTEGER PRIMARY KEY,
    cantiere_id  INTEGER NOT NULL REFERENCES cantiere(id),
    data         DATE NOT NULL,                            -- giorno o lunedì della settimana
    periodo      TEXT NOT NULL CHECK (periodo IN ('giorno','settimana')),
    kpi          TEXT NOT NULL,                            -- es. "K03_saturazione"
    ambito       TEXT NOT NULL DEFAULT 'cantiere',         -- es. "mezzo=MEZ-JCB48Z" (NOT NULL perché UNIQUE funzioni)
    valore       REAL,
    semaforo     TEXT CHECK (semaforo IN ('verde','giallo','rosso','n.d.')),
    UNIQUE (cantiere_id, data, periodo, kpi, ambito)
);

CREATE INDEX ix_rapportino_data ON rapportino(data);
CREATE INDEX ix_costo_data ON costo(data, categoria);
CREATE INDEX ix_kpi ON kpi_valore(kpi, periodo, data);
CREATE INDEX ix_consegna_voce ON consegna_materiale(voce_id);
