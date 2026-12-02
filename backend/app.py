"""Back-end del prototipo: API REST (Flask) e pagina della dashboard.
Avvio: python backend/app.py   ->   http://127.0.0.1:5000
Al primo avvio, se il database non esiste, viene creato con i dati reali e lo scenario simulato (seme 2034, l'inverno centrale tra dieci simulati)."""
import csv, io, os, re, sqlite3, sys, datetime as dt
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory, abort, g

RADICE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RADICE / 'backend'), str(RADICE / 'database'), str(RADICE / 'generatore')]
import kpi, anomalie                                         # noqa: E402
from crea_database import crea, costi_calcolati, categoria_costo   # noqa: E402
from genera import genera, SEME_PRINCIPALE                                    # noqa: E402

DB = Path(os.environ.get('PW30_DB', RADICE / 'database' / 'pw30.db'))
app = Flask(__name__, static_folder=str(RADICE / 'frontend'), static_url_path='')


def connessione():
    """Una sola connessione per richiesta, chiusa in ogni caso alla fine (anche se la richiesta termina con un errore).
    Su Windows un file di database lasciato aperto non si può cancellare né ricreare."""
    if 'db' not in g:
        g.db = sqlite3.connect(DB)
        g.db.execute('PRAGMA foreign_keys=ON')
    return g.db


@app.teardown_appcontext
def chiudi_connessione(_errore=None):
    c = g.pop('db', None)
    if c is not None:
        c.close()


def prepara_reali():
    """Database con i soli dati reali, senza proiezione (avvio con --solo-reali): il rapportino digitale riparte dal giorno dopo
    l'ultimo rapportino reale, come nell'uso quotidiano in cantiere."""
    c = crea(DB)
    costi_calcolati(c)
    kpi.storicizza(c)
    anomalie.rileva(c)
    c.close()


def prepara(seme=SEME_PRINCIPALE, fine='2027-09-30', stress=False):
    c = genera(seme, dt.date.fromisoformat(fine), DB, stress)
    kpi.storicizza(c)
    anomalie.rileva(c)
    c.close()


def righe(c, sql, p=()):
    cur = c.execute(sql, p)
    nomi = [d[0] for d in cur.description]
    return [dict(zip(nomi, r)) for r in cur.fetchall()]


def data_param(nome):
    v = request.args.get(nome)
    if v is None: return None
    try:
        return dt.date.fromisoformat(v).isoformat()
    except ValueError:
        abort(400, f'data non valida: {nome}={v}')


@app.errorhandler(400)
def errore(e):
    return jsonify(errore=str(e.description)), 400


@app.get('/')
def pagina():
    return send_from_directory(app.static_folder, 'index.html')


# ------------------------------------------------------------------ anagrafiche
@app.get('/api/cantiere')
def api_cantiere():
    c = connessione()
    k = kpi.cantiere(c)
    k.update(righe(c, "SELECT codice, nome, committente FROM cantiere WHERE id=1")[0])
    k['ultimo_rapportino'] = c.execute("SELECT MAX(data) FROM rapportino").fetchone()[0]
    k['ultimo_reale'] = c.execute("""SELECT MAX(data) FROM rapportino WHERE fonte='reale'
        AND data <= IFNULL((SELECT MIN(data) FROM rapportino WHERE fonte='simulato'), '9999-12-31')""").fetchone()[0]
    k['proiezione'] = c.execute("SELECT EXISTS(SELECT 1 FROM rapportino WHERE fonte='simulato')").fetchone()[0] == 1
    k['operai'] = righe(c, "SELECT codice, qualifica FROM operaio ORDER BY id")
    k['causali'] = righe(c, "SELECT codice, descrizione, ambito FROM causale_fermo ORDER BY id")
    k['scenario'] = 'stress' if c.execute("SELECT valore FROM parametro WHERE chiave='scenario_stress'").fetchone()[0] else 'principale'
    return jsonify(k)


@app.get('/api/mezzi')
def api_mezzi():
    return jsonify(righe(connessione(), """SELECT codice, descrizione, tipo, titolo, costo_orario_riferimento, fonte_costo,
        consumo_orario_scheda, telematica FROM mezzo ORDER BY codice"""))


@app.get('/api/voci')
def api_voci():
    esec = request.args.get('esecutore')
    sql = """SELECT numero, codice_prezzario, descrizione, unita_misura, quantita_prevista, quantita_ripresa, prezzo_unitario,
             manodopera_unitaria, tipo_lavorazione, esecutore, movimentazione_manuale, origine, fonte_prezzo, attivita_id
             FROM voce_computo""" + (" WHERE esecutore=?" if esec else "") + " ORDER BY numero"
    return jsonify(righe(connessione(), sql, (esec,) if esec else ()))


# ------------------------------------------------------------------ rapportini
@app.get('/api/rapportini')
def api_rapportini():
    c = connessione()
    da, a = kpi.periodo(c, data_param('da'), data_param('a'))
    out = righe(c, """SELECT r.id, r.data, r.meteo, r.fonte, r.note,
        (SELECT COUNT(*) FROM presenza p WHERE p.rapportino_id=r.id) operai,
        (SELECT IFNULL(SUM(ore),0) FROM presenza p WHERE p.rapportino_id=r.id) ore_uomo,
        (SELECT IFNULL(SUM(ore),0) FROM fermo f WHERE f.rapportino_id=r.id AND f.mezzo_id IS NULL) ore_fermo_cantiere
        FROM rapportino r WHERE r.data BETWEEN ? AND ? ORDER BY r.data""", (da, a))
    return jsonify(out)


@app.post('/api/rapportini')
def api_nuovo_rapportino():
    """UC1: registra un rapportino completo in un'unica transazione (D5)."""
    j = request.get_json(silent=True) or abort(400, 'corpo JSON mancante')
    try:
        data = dt.date.fromisoformat(j['data']).isoformat()
    except (KeyError, ValueError):
        abort(400, 'campo data mancante o non valido')
    # regole del rapportino (le stesse del modulo web, valide anche per chi usa direttamente le API)
    ore_pres = sum(float(p.get('ore', 0)) for p in j.get('presenze', []))
    ore_attr = sum(float(p.get('ore_uomo', 0)) for p in j.get('produzione', []))
    if ore_attr > ore_pres + 0.01:
        abort(400, f'ore attribuite alle lavorazioni ({ore_attr:g}) superiori alle ore di presenza ({ore_pres:g})')
    if not j.get('presenze') and not any(f.get('mezzo') is None and float(f.get('ore', 0)) >= 8 for f in j.get('fermi', [])):
        abort(400, 'rapportino senza squadra: indicare le presenze oppure una giornata persa (fermo di cantiere di 8 ore con causale)')
    c = connessione()
    if c.execute("SELECT 1 FROM rapportino WHERE data=?", (data,)).fetchone():
        abort(400, f'esiste già un rapportino per il {data}')
    id_op = dict(c.execute("SELECT codice, id FROM operaio")); id_mz = dict(c.execute("SELECT codice, id FROM mezzo"))
    id_vc = dict(c.execute("SELECT numero, id FROM voce_computo")); id_cf = dict(c.execute("SELECT codice, id FROM causale_fermo"))
    try:
        with c:                                                       # transazione: o tutto o niente
            rid = c.execute("INSERT INTO rapportino(cantiere_id,data,meteo,fonte,note) VALUES (1,?,?,'reale',?)",
                            (data, j.get('meteo'), j.get('note'))).lastrowid
            for p in j.get('presenze', []):
                c.execute("INSERT INTO presenza(rapportino_id,operaio_id,ore) VALUES (?,?,?)", (rid, id_op[p['operaio']], p['ore']))
            for p in j.get('produzione', []):
                c.execute("INSERT INTO produzione(rapportino_id,voce_id,quantita,quantita_rilavorata,ore_uomo) VALUES (?,?,?,?,?)",
                          (rid, id_vc[int(p['voce'])], p['quantita'], p.get('quantita_rilavorata', 0), p['ore_uomo']))
            for m in j.get('mezzi', []):
                c.execute("INSERT INTO utilizzo_mezzo(rapportino_id,mezzo_id,ore_disponibili,ore_lavoro,litri_rifornimento) VALUES (?,?,?,?,?)",
                          (rid, id_mz[m['mezzo']], m['ore_disponibili'], m['ore_lavoro'], m.get('litri', 0)))
            for f in j.get('fermi', []):
                c.execute("INSERT INTO fermo(rapportino_id,mezzo_id,causale_id,ore) VALUES (?,?,?,?)",
                          (rid, id_mz[f['mezzo']] if f.get('mezzo') else None, id_cf[f['causale']], f['ore']))
            for e in j.get('eventi', []):
                c.execute("INSERT INTO evento_sicurezza(rapportino_id,tipo,descrizione) VALUES (?,?,?)", (rid, e['tipo'], e['descrizione']))
    except KeyError as e:
        abort(400, f'codice non riconosciuto: {e}')
    except sqlite3.DatabaseError as e:
        abort(400, f'dati rifiutati dal database: {e}')
    costi_calcolati(c, data)                                          # UC9: costi, KPI e anomalie del giorno
    kpi.storicizza(c)
    anomalie.rileva(c)
    nuove = righe(c, "SELECT tipo, riferimento, descrizione, gravita FROM anomalia WHERE data=? AND stato='aperta'", (data,))
    return jsonify(id=rid, data=data, anomalie=nuove), 201


# ------------------------------------------------------------------ KPI
@app.get('/api/kpi/produzione')
def api_kpi_produzione():
    v = request.args.get('voce')
    return jsonify(kpi.produzione(connessione(), data_param('da'), data_param('a'), int(v) if v else None))


@app.get('/api/kpi/mezzi')
def api_kpi_mezzi():
    return jsonify(kpi.mezzi(connessione(), data_param('da'), data_param('a'), request.args.get('mezzo')))


@app.get('/api/kpi/commessa')
def api_kpi_commessa():
    return jsonify(kpi.commessa(connessione(), data_param('al')))


@app.get('/api/kpi/sostenibilita')
def api_kpi_sostenibilita():
    return jsonify(kpi.sostenibilita(connessione(), data_param('da'), data_param('a')))


@app.get('/api/kpi/andamento')
def api_kpi_andamento():
    nome = request.args.get('kpi', 'K09_SPI')
    al = data_param('al') or '9999-12-31'
    return jsonify(righe(connessione(), """SELECT data, valore, semaforo FROM kpi_valore WHERE kpi=? AND periodo=? AND ambito=?
        AND data<=? ORDER BY data""", (nome, request.args.get('periodo', 'settimana'), request.args.get('ambito', 'cantiere'), al)))


@app.get('/api/costi')
def api_costi():
    c = connessione()
    da, a = kpi.periodo(c, data_param('da'), data_param('a'))
    cat = request.args.get('categoria')
    sql = """SELECT data, categoria, categoria_origine, descrizione, importo, fonte,
             (categoria<>'generali' AND NOT (fonte='impresus' AND categoria IN ('manodopera','mezzi'))) effettivo
             FROM costo WHERE data BETWEEN ? AND ?""" + (" AND categoria=?" if cat else "") + " ORDER BY data"
    return jsonify(righe(c, sql, (da, a, cat) if cat else (da, a)))


# ------------------------------------------------------------------ anomalie e parametri
@app.get('/api/anomalie')
def api_anomalie():
    stato = request.args.get('stato')
    al = data_param('al') or '9999-12-31'
    sql = "SELECT id, data, tipo, riferimento, descrizione, gravita, stato FROM anomalia WHERE data<=?" + (" AND stato=?" if stato else "") + " ORDER BY data DESC"
    return jsonify(righe(connessione(), sql, (al, stato) if stato else (al,)))


@app.patch('/api/anomalie/<int:aid>')
def api_chiudi_anomalia(aid):
    c = connessione()
    with c:
        n = c.execute("UPDATE anomalia SET stato='chiusa' WHERE id=?", (aid,)).rowcount
    if not n: abort(404)
    return jsonify(id=aid, stato='chiusa')


@app.route('/api/parametri', methods=['GET', 'PUT'])
def api_parametri():
    c = connessione()
    if request.method == 'PUT':
        j = request.get_json(silent=True) or abort(400, 'corpo JSON mancante')
        with c:
            for k, v in j.items():
                if not c.execute("UPDATE parametro SET valore=? WHERE chiave=?", (float(v), k)).rowcount:
                    abort(400, f'parametro sconosciuto: {k}')
        costi_calcolati(c); kpi.storicizza(c); anomalie.rileva(c)
    return jsonify(righe(c, "SELECT chiave, valore, descrizione FROM parametro ORDER BY chiave"))


# ------------------------------------------------------------------ documenti dell'ufficio (UC4)
@app.post('/api/sal')
def api_nuovo_sal():
    """UC4: registra uno stato di avanzamento verso il committente. Il numero è il successivo a quello dell'ultimo SAL;
    la data non può precedere quella dell'ultimo SAL registrato."""
    j = request.get_json(silent=True) or abort(400, 'corpo JSON mancante')
    try:
        data = dt.date.fromisoformat(j['data']).isoformat()
        importo = float(j['importo'])
    except (KeyError, ValueError, TypeError):
        abort(400, 'campi data (AAAA-MM-GG) e importo obbligatori')
    if importo <= 0:
        abort(400, "l'importo del SAL deve essere positivo")
    c = connessione()
    numero, ultima, cumulato = c.execute("SELECT IFNULL(MAX(numero),0), MAX(data), IFNULL(SUM(importo),0) FROM sal").fetchone()
    if ultima and data < ultima:
        abort(400, f"la data del SAL ({data}) precede quella dell'ultimo SAL registrato ({ultima})")
    with c:
        c.execute("INSERT INTO sal(cantiere_id,numero,data,importo) VALUES (1,?,?,?)", (numero + 1, data, round(importo, 2)))
    kpi.storicizza(c); anomalie.rileva(c)                             # UC9
    return jsonify(numero=numero + 1, data=data, importo=round(importo, 2), cumulato=round(cumulato + importo, 2)), 201


@app.post('/api/rifiuti')
def api_nuovo_rifiuto():
    """UC4: registra un formulario dei rifiuti (FIR). Il codice EER si accetta anche con i punti (17.09.04) e si salva con
    gli spazi (17 09 04); l'operazione è un codice di recupero (R) o di smaltimento (D). Aggiorna il KPI 12."""
    j = request.get_json(silent=True) or abort(400, 'corpo JSON mancante')
    try:
        data = dt.date.fromisoformat(j['data']).isoformat()
        tonnellate = float(j['tonnellate'])
        eer = ' '.join(str(j['codice_eer']).replace('.', ' ').split())
        operazione = str(j['operazione']).strip().upper()
    except (KeyError, ValueError, TypeError):
        abort(400, 'campi data, codice_eer, tonnellate e operazione obbligatori')
    if not re.fullmatch(r'\d{2} \d{2} \d{2}', eer):
        abort(400, f'codice EER non valido: {j.get("codice_eer")} (formato atteso: 17 09 04)')
    if not re.fullmatch(r'[RD]\d{1,2}', operazione):
        abort(400, f'operazione non valida: {operazione} (es. R13, R5, D1, D15)')
    c = connessione()
    try:
        with c:
            c.execute("""INSERT INTO rifiuto(cantiere_id,data,numero_fir,codice_eer,tonnellate,operazione,destinazione,fonte)
                         VALUES (1,?,?,?,?,?,?,'reale')""", (data, j.get('numero_fir'), eer, tonnellate, operazione, j.get('destinazione', 'isola')))
    except sqlite3.DatabaseError as e:
        abort(400, f'dati rifiutati dal database: {e}')
    kpi.storicizza(c); anomalie.rileva(c)                             # UC9
    k12 = kpi.sostenibilita(c, a=data)['k12']
    return jsonify(data=data, codice_eer=eer, tonnellate=tonnellate, operazione=operazione,
                   k12=k12['valore'], semaforo_k12=k12['semaforo']), 201


# ------------------------------------------------------------------ importazione e simulazione
@app.post('/api/import/impresus')
def api_import():
    """UC3: importa un CSV di movimenti del gestionale già pseudonimizzato (stesse colonne di movimenti_gestionale.csv).
    Le righe già presenti (stessa data, risorsa e importo) non vengono duplicate."""
    testo = request.files['file'].read().decode('utf-8') if 'file' in request.files else request.get_data(as_text=True)
    if not testo.strip(): abort(400, 'file vuoto')
    c = connessione()
    presenti = {}
    for r in c.execute("SELECT data, descrizione, importo FROM costo WHERE fonte='impresus'"):
        presenti[r] = presenti.get(r, 0) + 1
    nuove, saltate = 0, 0
    with c:
        for r in csv.DictReader(io.StringIO(testo)):
            k = (r['data'], r['risorsa'], float(r['importo']))
            if presenti.get(k, 0) > 0:
                presenti[k] -= 1; saltate += 1; continue
            c.execute("""INSERT INTO costo(cantiere_id,data,categoria,categoria_origine,descrizione,quantita,unita_misura,importo,fonte)
                         VALUES (1,?,?,?,?,?,?,?,'impresus')""",
                      (r['data'], categoria_costo(r), r['categoria_gestionale'], r['risorsa'], float(r['quantita']), r['um'], float(r['importo'])))
            nuove += 1
    kpi.storicizza(c); anomalie.rileva(c)
    return jsonify(importate=nuove, gia_presenti=saltate), 201


@app.post('/api/simulazione')
def api_simulazione():
    """UC8: rigenera lo scenario simulato con un altro seme o come scenario di stress (i dati reali restano invariati)."""
    j = request.get_json(silent=True) or {}
    stress = j.get('scenario') == 'stress'
    prepara(int(j.get('seme', SEME_PRINCIPALE)), j.get('fine', '2027-09-30'), stress)
    return jsonify(ok=True, seme=int(j.get('seme', SEME_PRINCIPALE)), scenario='stress' if stress else 'principale'), 201


if __name__ == '__main__':
    # --solo-reali: secondo database (database/pw30_reali.db) con i soli dati reali e nessuna proiezione, per usare il
    # rapportino digitale dal giorno dopo l'ultimo rapportino reale; il database con la proiezione (pw30.db) resta com'è
    solo_reali = '--solo-reali' in sys.argv
    if solo_reali and 'PW30_DB' not in os.environ:
        DB = RADICE / 'database' / 'pw30_reali.db'
    if not DB.exists():
        print('Creazione del database (solo dati reali)...' if solo_reali else 'Creazione del database (dati reali + proiezione)...')
        prepara_reali() if solo_reali else prepara()
    # PW30_RETE=1 rende il prototipo raggiungibile dagli altri dispositivi della stessa rete (es. il telefono del capocantiere)
    app.run(debug=False, port=int(os.environ.get('PORT', 5000)), host='0.0.0.0' if os.environ.get('PW30_RETE') == '1' else '127.0.0.1')
