"""PW 30 – Test funzionali delle API REST con scenari d'uso (casi d'uso UC1-UC9).
Ogni scenario descrive l'azione dell'utente, il risultato atteso e lo verifica. Usa un database temporaneo.
Esecuzione: python test/test_api.py"""
import os, sys, json, sqlite3
from pathlib import Path

R = Path(__file__).resolve().parents[1]
os.environ['PW30_DB'] = str(R / 'test' / 'api.db')
sys.path.insert(0, str(R / 'backend'))
import app as A                                                   # noqa: E402
import datetime as dt                                             # noqa: E402
from calendario import lavorativo                                 # noqa: E402

A.prepara()
cl = A.app.test_client()
esiti = []


def scenario(codice, descrizione, condizione):
    esiti.append((codice, descrizione, bool(condizione)))
    print(f"{'ok      ' if condizione else 'FALLITO '} {codice:6} {descrizione}")


conta = lambda t, w='1=1': sqlite3.connect(os.environ['PW30_DB']).execute(f'SELECT COUNT(*) FROM {t} WHERE {w}').fetchone()[0]

# UC5 – consultazione: tutte le letture rispondono e restituiscono JSON
for u in ['/api/cantiere', '/api/mezzi', '/api/voci', '/api/voci?esecutore=coget', '/api/rapportini?da=2026-11-04&a=2026-11-30',
          '/api/kpi/produzione?a=2027-03-31', '/api/kpi/produzione?a=2027-03-31&voce=32', '/api/kpi/mezzi?a=2027-03-31&mezzo=MEZ-JCB48Z',
          '/api/kpi/commessa?al=2027-03-31', '/api/kpi/sostenibilita?a=2027-03-31', '/api/kpi/andamento?kpi=K09_SPI&al=2027-03-31',
          '/api/costi?da=2026-11-01&a=2026-11-30&categoria=logistica_insulare', '/api/anomalie?stato=aperta', '/api/parametri']:
    r = cl.get(u)
    scenario('UC5', f'GET {u} → 200', r.status_code == 200 and r.is_json)
scenario('UC5', 'la pagina della dashboard viene servita', cl.get('/').status_code == 200)
scenario('UC5', 'ogni mezzo ha un costo orario da prezzario pubblico con la sua fonte',
         all(m['costo_orario_riferimento'] > 0 and 'rezzario' in m['fonte_costo'] or 'Siciliana' in m['fonte_costo'] for m in cl.get('/api/mezzi').get_json()))
r = cl.get('/api/kpi/commessa?al=2027-31-03')
scenario('UC5', 'una data non valida è rifiutata con 400 e un messaggio', r.status_code == 400 and 'data non valida' in r.get_json()['errore'])
r = cl.get('/api/kpi/mezzi?a=2026-11-24&mezzo=MEZ-JCB48Z').get_json()
scenario('UC5', 'filtro per mezzo: saturazione reale del JCB a novembre ≈ 81% (26 ore su 32)', abs(r['mezzi'][0]['saturazione'] - 0.812) < 0.001)
tr = [r for r in cl.get('/api/costi?da=2026-11-04&a=2026-11-24&categoria=logistica_insulare').get_json() if r['fonte'] == 'registro']
scenario('UC5', 'trasferta reale dal registro dell\'ufficio: 820 € fino al 24/11 (pernottamenti 520 € + vitto 300 €)', abs(sum(r['importo'] for r in tr) - 820) < 0.01)

scenario('UC9', 'SAL reali dal registro di contabilità: n. 1-3, cumulato 138.000 € pari al contabilizzato alla ripresa; i SAL della proiezione vengono dopo il 24/11',
         conta('sal', "numero<=3") == 3 and conta('sal', "numero>3 AND data<='2026-11-24'") == 0
         and conta('(SELECT SUM(importo) s FROM sal WHERE numero<=3)', 's=(SELECT valore_contabilizzato_ripresa FROM cantiere)') == 1)
k = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()
scenario('UC5', 'scalinata: l\'avanzamento per attività ricompone il budget residuo e il valore prodotto della commessa',
         abs(sum(a['peso'] for a in k['attivita']) - k['bac']) < 5 and abs(sum(a['peso'] * a['eseguito'] for a in k['attivita']) - k['k09']['ev']) < 50
         and all(0 <= a['eseguito'] <= 1 and 0 <= a['previsto'] <= 1 for a in k['attivita']))
r = cl.get('/api/kpi/commessa?al=2026-11-24').get_json()['k09']
scenario('UC5', 'dati reali al 24/11: avanzamento sotto il 20%, semaforo del costo "in avvio" (n.d.) e non rosso, anche con margine negativo',
         r['in_avvio'] and r['semaforo_cpi'] == 'n.d.' and r['avanzamento'] < 0.20 and r['margine'] < 0)
r = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()['k09']
scenario('UC5', 'oltre il 20% di avanzamento il semaforo del costo torna a giudicare il CPI', not r['in_avvio'] and r['semaforo_cpi'] in ('verde', 'giallo', 'rosso'))
# KPI 10 – previsione dei costi (costo stimato a finire e margine stimato a fine lavori)
f = cl.get('/api/kpi/commessa?al=2026-11-24').get_json()['k10']
scenario('UC5', 'previsione dei costi al 24/11: nessuna stima finché l\'avanzamento è sotto il 20%', f['costo_a_finire'] is None and f['margine_finale'] is None and f['semaforo_costo'] == 'n.d.')
k = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()
e, f = k['k09'], k['k10']
scenario('UC5', 'previsione dei costi al 31/03: costo a finire = AC + (BAC − EV) / CPI e margine stimato = BAC − costo a finire',
         abs(f['costo_a_finire'] - (e['ac'] + (k['bac'] - e['ev']) * e['ac'] / e['ev'])) < 1 and abs(f['margine_finale'] - (k['bac'] - f['costo_a_finire'])) < 0.02)
k = cl.get('/api/kpi/commessa?al=2027-06-30').get_json()
scenario('UC5', 'a fine lavori la previsione coincide con il consuntivo: margine stimato ≈ margine di contribuzione (scarto < 0,1% del budget)',
         k['k09']['avanzamento'] > 0.99 and abs(k['k10']['margine_finale'] - k['k09']['margine']) < 0.001 * k['bac'])

# giorni lavorativi successivi all'ultimo rapportino dello scenario (le date dei rapportini di prova)
_g, G = dt.date.fromisoformat(cl.get('/api/cantiere').get_json()['ultimo_rapportino']), []
while len(G) < 5:
    _g += dt.timedelta(days=1)
    if lavorativo(_g): G.append(_g.isoformat())

# UC1 – nuovo rapportino valido, con consumo anomalo del JCB
ok = {'data': G[0], 'meteo': 'sereno', 'presenze': [{'operaio': 'Operaio 1', 'ore': 8}, {'operaio': 'Operaio 4', 'ore': 8}],
      'produzione': [{'voce': 46, 'quantita': 5, 'ore_uomo': 6}], 'mezzi': [{'mezzo': 'MEZ-JCB48Z', 'ore_disponibili': 8, 'ore_lavoro': 6, 'litri': 36}],
      'fermi': [{'causale': 'TURISMO', 'ore': 1}], 'eventi': [{'tipo': 'osservazione', 'descrizione': 'Bagnanti nell\'area di carico'}]}
r = cl.post('/api/rapportini', json=ok)
j = r.get_json()
scenario('UC1', 'rapportino valido registrato (201)', r.status_code == 201)
scenario('UC9', 'costi del giorno calcolati: manodopera per qualifica (30,81 + 25,68) × 8', conta('costo', f"data='{G[0]}' AND fonte='calcolato' AND categoria='manodopera' AND ABS(importo-451.92)<0.01") == 1)
scenario('UC9', 'anomalia rilevata: consumo del JCB a 6 l/h contro 4 l/h di scheda', any(a['tipo'] == 'consumo_fuori_soglia' for a in j['anomalie']))
scenario('UC2', 'evento di sicurezza collegato al rapportino', conta('evento_sicurezza', "descrizione LIKE 'Bagnanti%'") == 1)
r = cl.post('/api/rapportini', json=ok)
scenario('UC1', 'secondo rapportino per lo stesso giorno rifiutato (400)', r.status_code == 400 and 'esiste già' in r.get_json()['errore'])
prima = conta('rapportino')
cattivo = dict(ok, data=G[1], presenze=[{'operaio': 'Operaio 1', 'ore': 8}, {'operaio': 'Operaio 99', 'ore': 8}])
r = cl.post('/api/rapportini', json=cattivo)
scenario('UC1', 'operaio inesistente: rifiutato e nessuna riga salvata (transazione annullata)', r.status_code == 400 and conta('rapportino') == prima)
cattivo = dict(ok, data=G[1], mezzi=[{'mezzo': 'MEZ-JCB48Z', 'ore_disponibili': 8, 'ore_lavoro': 9}])
r = cl.post('/api/rapportini', json=cattivo)
scenario('UC1', 'ore di lavoro oltre le ore disponibili: rifiutato dal vincolo del database', r.status_code == 400 and conta('rapportino') == prima)
cattivo = dict(ok, data=G[1], fermi=[{'causale': 'METEO', 'ore': 2, 'mezzo': 'MEZ-JCB48Z'}])
r = cl.post('/api/rapportini', json=cattivo)
scenario('UC1', 'fermo di cantiere attribuito a un mezzo: rifiutato dal trigger', r.status_code == 400 and conta('rapportino') == prima)
cattivo = dict(ok, data=G[1], produzione=[{'voce': 46, 'quantita': 5, 'ore_uomo': 20}])
r = cl.post('/api/rapportini', json=cattivo)
scenario('UC1', 'ore attribuite alle lavorazioni oltre le ore di presenza: rifiutato', r.status_code == 400 and conta('rapportino') == prima)
cattivo = dict(ok, data=G[1], presenze=[], produzione=[], fermi=[])
r = cl.post('/api/rapportini', json=cattivo)
scenario('UC1', 'rapportino senza squadra e senza giornata persa: rifiutato', r.status_code == 400 and conta('rapportino') == prima)
persa = {'data': G[1], 'meteo': 'maltempo', 'presenze': [], 'fermi': [{'causale': 'TRAGHETTO', 'ore': 8, 'mezzo': None}]}
r = cl.post('/api/rapportini', json=persa)
scenario('UC1', 'giornata persa registrata con la causale (caso reale 13, 16, 17/11/2026)', r.status_code == 201 and conta('fermo', "rapportino_id=%d AND mezzo_id IS NULL AND ore=8" % r.get_json()['id']) == 1)
salto = dict(ok, data=G[3])                                       # rapportino registrato saltando un giorno lavorativo
cl.post('/api/rapportini', json=salto)
scenario('UC6', 'giorno lavorativo senza rapportino segnalato come anomalia "rapportino mancante"',
         conta('anomalia', f"tipo='rapportino_mancante' AND data='{G[2]}'") == 1)
scenario('UC1', 'corpo mancante: 400', cl.post('/api/rapportini', data='x', content_type='text/plain').status_code == 400)

# UC6 – gestione delle anomalie
a = cl.get('/api/anomalie?stato=aperta').get_json()[0]
r = cl.patch(f"/api/anomalie/{a['id']}")
scenario('UC6', 'chiusura di un\'anomalia', r.status_code == 200 and conta('anomalia', f"id={a['id']} AND stato='chiusa'") == 1)
cl.post('/api/import/impresus', data='data,categoria_gestionale,codice_risorsa,risorsa,fornitore,tipo_fornitore,um,quantita,prezzo,importo,tipo_documento,documento,descrizione\n',
        content_type='text/csv')
scenario('UC6', 'l\'anomalia chiusa resta chiusa dopo un nuovo ricalcolo', conta('anomalia', f"id={a['id']} AND stato='chiusa'") == 1)
scenario('UC6', 'anomalia inesistente: 404', cl.patch('/api/anomalie/999999').status_code == 404)

# UC7 – parametri
ac_prima = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()['k09']['ac']
r = cl.put('/api/parametri', json={'prezzo_gasolio': 1.95})
ac_dopo = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()['k09']['ac']
scenario('UC7', 'il prezzo del gasolio aumenta i costi effettivi dei mezzi', r.status_code == 200 and ac_dopo > ac_prima)
scenario('UC7', 'parametro sconosciuto rifiutato', cl.put('/api/parametri', json={'inesistente': 1}).status_code == 400)

# UC3 – importazione dal gestionale senza doppioni
csv_reale = (R / 'database' / 'dati_reali' / 'movimenti_gestionale.csv').read_text(encoding='utf-8')
r = cl.post('/api/import/impresus', data=csv_reale, content_type='text/csv').get_json()
scenario('UC3', 'reimportare la stessa stampa non crea doppioni (0 nuove, 201 già presenti)', r['importate'] == 0 and r['gia_presenti'] == 201)
nuova = csv_reale.splitlines()[0] + '\n' + G[0] + ',Spese Intere,SP-999,traghetto,Fornitore L,trasporto marittimo,a corpo,1,62.58,62.58,FATTURA,DOC-999,traghetto\n'
r = cl.post('/api/import/impresus', data=nuova, content_type='text/csv').get_json()
scenario('UC3', 'una riga nuova viene importata e classificata come logistica insulare', r['importate'] == 1 and conta('costo', f"data='{G[0]}' AND categoria='logistica_insulare'") == 1)

# UC8 – simulazione con un altro seme e scenario di stress
r = cl.post('/api/simulazione', json={'seme': 7})
spi7 = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()['k09']['spi']
r2 = cl.post('/api/simulazione', json={'seme': A.SEME_PRINCIPALE, 'scenario': 'stress'})
st = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()
scenario_st = cl.get('/api/cantiere').get_json()['scenario']
cl.post('/api/simulazione', json={'seme': A.SEME_PRINCIPALE})
pr = cl.get('/api/kpi/commessa?al=2027-03-31').get_json()
scenario('UC8', 'un altro seme produce uno scenario diverso, i dati reali restano uguali',
         r.status_code == 201 and spi7 != pr['k09']['spi'] and conta('rapportino', "fonte='reale'") == 15)
scenario('UC8', 'scenario sfavorevole (stress): a fine marzo indice dei tempi in rosso e rischio penale segnalato; dichiarato come tale',
         r2.status_code == 201 and scenario_st == 'stress' and st['k09']['semaforo_spi'] == 'rosso' and st['k10']['penale'] > 0)
scenario('UC8', 'scenario centrale: a fine marzo al massimo un avviso giallo sui tempi (ritardo stimato ≤ 15 giorni) e indice dei costi sopra 1',
         pr['k10']['ritardo_giorni'] <= 15 and pr['k10']['semaforo'] != 'rosso' and pr['k09']['cpi'] > 1 and cl.get('/api/cantiere').get_json()['scenario'] == 'principale')

# UC8 – il generatore si avvia anche da riga di comando, come indicato nel README (difetto D24)
import subprocess
cli_db = R / 'test' / 'cli.db'
g = subprocess.run([sys.executable, str(R / 'generatore' / 'genera.py'), '--db', str(cli_db)], capture_output=True, text=True,
                   encoding='utf-8', errors='replace', cwd=str(R))
scenario('UC8', 'il generatore si avvia da riga di comando (python generatore/genera.py) e riporta il riepilogo della proiezione',
         g.returncode == 0 and 'Proiezione generata' in g.stdout and '15 reali' in g.stdout)
cli_db.unlink(missing_ok=True)

# UC5/UC1 – avvio con i soli dati reali (python backend/app.py --solo-reali): secondo database, nessuna proiezione
DB_PROIEZIONE, A.DB = A.DB, R / 'test' / 'api_reali.db'
A.prepara_reali()
k = cl.get('/api/cantiere').get_json()
r = cl.post('/api/rapportini', json={'data': '2026-11-25', 'meteo': 'sereno', 'presenze': [{'operaio': 'Operaio 1', 'ore': 8}],
                                     'produzione': [{'voce': 47, 'quantita': 2, 'ore_uomo': 6}]})
k2 = cl.get('/api/cantiere').get_json()
scenario('UC5', 'avvio con i soli dati reali: nessuna proiezione, la dashboard si ferma al 24/11 e il primo rapportino nuovo è del 25/11',
         not k['proiezione'] and k['ultimo_reale'] == k['ultimo_rapportino'] == '2026-11-24' and r.status_code == 201
         and k2['ultimo_reale'] == '2026-11-25' and sqlite3.connect(A.DB).execute("SELECT COUNT(*) FROM rapportino WHERE fonte='simulato'").fetchone()[0] == 0)
# UC4 – documenti dell'ufficio sul database dei soli dati reali: stato di avanzamento e formulario dei rifiuti
r = cl.post('/api/sal', json={'data': '2026-12-18', 'importo': 50000})
j = r.get_json()
scenario('UC4', 'un nuovo SAL è registrato con il numero successivo all\'ultimo e il cumulato aggiornato',
         r.status_code == 201 and j['numero'] == 4 and abs(j['cumulato'] - 188000) < 0.01)
r1 = cl.post('/api/sal', json={'data': '2026-12-01', 'importo': 10000})
r2 = cl.post('/api/sal', json={'data': '2026-12-20', 'importo': 0})
scenario('UC4', 'SAL con data precedente all\'ultimo o con importo nullo: rifiutato (400)', r1.status_code == 400 and r2.status_code == 400)
k12_prima = cl.get('/api/kpi/sostenibilita?a=2026-11-25').get_json()['k12']['valore']
r = cl.post('/api/rifiuti', json={'data': '2026-11-25', 'codice_eer': '17.09.04', 'tonnellate': 12, 'operazione': 'd15', 'destinazione': 'isola'})
j = r.get_json()
scenario('UC4', 'un formulario dei rifiuti è registrato (codice EER normalizzato in "17 09 04") e il KPI 12 si aggiorna',
         r.status_code == 201 and j['codice_eer'] == '17 09 04' and j['operazione'] == 'D15' and j['k12'] < k12_prima
         and sqlite3.connect(A.DB).execute("SELECT COUNT(*) FROM rifiuto WHERE codice_eer='17 09 04' AND data='2026-11-25'").fetchone()[0] == 1)
r1 = cl.post('/api/rifiuti', json={'data': '2026-11-25', 'codice_eer': '1709', 'tonnellate': 5, 'operazione': 'R13'})
r2 = cl.post('/api/rifiuti', json={'data': '2026-11-25', 'codice_eer': '17 09 04', 'tonnellate': 5, 'operazione': 'X9'})
r3 = cl.post('/api/rifiuti', json={'data': '2026-11-25', 'codice_eer': '17 09 04', 'tonnellate': 0, 'operazione': 'R13'})
scenario('UC4', 'formulario con codice EER, operazione o peso non validi: rifiutato (400)', r1.status_code == r2.status_code == r3.status_code == 400)
A.DB = DB_PROIEZIONE

ok = all(e[2] for e in esiti)
print(f'\nScenari: {len(esiti)}, superati: {sum(e[2] for e in esiti)}. ESITO:', 'TUTTO OK' if ok else 'ERRORI')
json.dump([dict(caso=a, scenario=b, esito='superato' if c else 'fallito') for a, b, c in esiti],
          open(R / 'test' / 'esiti_test_api.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import gc; gc.collect()                    # chiude le connessioni rimaste in memoria
try:
    Path(os.environ['PW30_DB']).unlink(missing_ok=True)
    (R / 'test' / 'api_reali.db').unlink(missing_ok=True)
except PermissionError:                   # Windows: file ancora in uso; si può cancellare a mano (test/api.db)
    print('Nota: il database temporaneo test/api.db non è stato cancellato perché ancora in uso.')
