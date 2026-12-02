"""PW 30 – Verifica dei KPI del back-end sul database completo (dati reali + scenario simulato).
Per ogni KPI il valore restituito da backend/kpi.py (interrogazioni SQL) è confrontato con un ricalcolo
indipendente in Python puro, che legge le tabelle riga per riga senza usare le interrogazioni del back-end.
Le date di controllo coprono il periodo reale, la fase di ritardo e la fine dei lavori.
Esecuzione: python test/verifica_dati_completi.py"""
import sqlite3, sys, datetime as dt
from collections import defaultdict
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(R / 'backend'), str(R / 'generatore'), str(R / 'database')]
import kpi                     # noqa: E402
from genera import genera, SEME_PRINCIPALE as SEME      # noqa: E402

DB = R / 'test' / 'completo.db'
c = genera(SEME, dt.date(2027, 9, 30), DB)
T = lambda t: [dict(zip([d[0] for d in cur.description], r)) for cur in [c.execute(f'SELECT * FROM {t}')] for r in cur.fetchall()]
rap = {r['id']: r for r in T('rapportino')}
voc = {r['id']: r for r in T('voce_computo')}
att = {r['id']: r for r in T('attivita')}
mez = {r['id']: r for r in T('mezzo')}
ope = {r['id']: r for r in T('operaio')}
cau = {r['id']: r for r in T('causale_fermo')}
par = {r['chiave']: r['valore'] for r in T('parametro')}
can = T('cantiere')[0]
pres, prod, uti, fer, cos, cons, rif = T('presenza'), T('produzione'), T('utilizzo_mezzo'), T('fermo'), T('costo'), T('consegna_materiale'), T('rifiuto')
RIB, RIP = can['ribasso'], can['data_ripresa']
BAC = can['importo_lavori_computo'] * (1 - RIB) + can['importo_variante_netto'] - can['valore_contabilizzato_ripresa']
D = dt.date.fromisoformat
dat = lambda x: rap[x['rapportino_id']]['data']
effettivo = lambda k: k['categoria'] != 'generali' and not (k['fonte'] == 'impresus' and k['categoria'] in ('manodopera', 'mezzi'))


def atteso(da, a):
    e = {}
    P = [p for p in prod if da <= dat(p) <= a]
    e['K01_valore'] = sum(p['quantita'] * voc[p['voce_id']]['prezzo_unitario'] for p in P) * (1 - RIB)
    e['K07'] = sum(p['quantita_rilavorata'] for p in P) / sum(p['quantita'] for p in P)
    # OEE
    giorni = [r for r in rap.values() if da <= r['data'] <= a]
    fc = sum(f['ore'] for f in fer if f['mezzo_id'] is None and da <= dat(f) <= a)
    npres = defaultdict(int)
    for p in pres: npres[p['rapportino_id']] += 1
    ore_pres = sum(p['ore'] for p in pres if da <= dat(p) <= a)
    fs = sum(f['ore'] * npres[f['rapportino_id']] for f in fer if f['mezzo_id'] is None and da <= dat(f) <= a)
    Pc = [p for p in P if voc[p['voce_id']]['esecutore'] == 'coget' and p['ore_uomo'] > 0]
    hstd = sum(p['quantita'] * voc[p['voce_id']]['manodopera_unitaria'] / par['costo_orario_standard'] for p in Pc)
    A = (8 * len(giorni) - fc) / (8 * len(giorni))
    Pr = min(1, hstd / (ore_pres - fs))
    Q = sum((p['quantita'] - p['quantita_rilavorata']) * voc[p['voce_id']]['prezzo_unitario'] for p in Pc) / sum(p['quantita'] * voc[p['voce_id']]['prezzo_unitario'] for p in Pc)
    e['K04_OEE'] = A * Pr * Q
    # saturazione del JCB e litri
    U = [u for u in uti if da <= dat(u) <= a]
    j = [u for u in U if mez[u['mezzo_id']]['codice'] == 'MEZ-JCB48Z']
    e['K03_JCB'] = sum(u['ore_lavoro'] for u in j) / sum(u['ore_disponibili'] for u in j)
    e['K06_litri'] = sum(u['litri_rifornimento'] for u in U)
    # costo dei fermi
    orario_fisso = lambda m: m['costo_orario_riferimento'] - m['consumo_orario_scheda'] * par['prezzo_gasolio']   # macchina ferma
    tot = 0.0
    for f in fer:
        if not da <= dat(f) <= a: continue
        if f['mezzo_id']: tot += f['ore'] * orario_fisso(mez[f['mezzo_id']])
        else:
            tot += f['ore'] * (sum(ope[p['operaio_id']]['costo_orario'] for p in pres if p['rapportino_id'] == f['rapportino_id'])
                               + sum(orario_fisso(mez[u['mezzo_id']]) for u in uti if u['rapportino_id'] == f['rapportino_id']))
    e['K05_totale'] = tot
    # Earned Value alla data a
    frac = lambda v: max(0.0, min(1.0, (D(a) - D(att[v['attivita_id']]['inizio_previsto'])).days /
                                  (D(att[v['attivita_id']]['fine_prevista']) - D(att[v['attivita_id']]['inizio_previsto'])).days))
    res = lambda v: (v['quantita_prevista'] - v['quantita_ripresa']) * v['prezzo_unitario']
    PV = BAC * sum(res(v) * frac(v) for v in voc.values()) / sum(res(v) for v in voc.values())
    EV = sum((p['quantita'] - p['quantita_rilavorata']) * voc[p['voce_id']]['prezzo_unitario'] for p in prod if RIP <= dat(p) <= a) * (1 - RIB)
    AC = sum(k['importo'] for k in cos if effettivo(k) and RIP <= k['data'] <= a)
    # KPI 8 (manodopera): ore × costo orario della qualifica, il sabato con la maggiorazione dello straordinario
    sab = lambda d: 1 + par['maggiorazione_straordinario'] if D(d).weekday() >= 5 else 1
    mese = defaultdict(float)                    # il back-end espone il KPI 8 per mese, arrotondato al centesimo
    for p in pres:
        if RIP <= dat(p) <= a: mese[dat(p)[:7]] += p['ore'] * ope[p['operaio_id']]['costo_orario'] * sab(dat(p))
    e['K08_manodopera'] = sum(round(v, 2) for v in mese.values())
    e.update(K09_PV=PV, K09_EV=EV, K09_AC=AC, K09_SPI=EV / PV, K09_CPI=EV / AC, K09_MARGINE=EV - AC)
    durata = (D(can['data_fine_contrattuale']) - D(RIP)).days
    rit = max(0, round(durata / (EV / PV)) - durata)
    netto = can['importo_netto_contrattuale'] + can['importo_variante_netto']
    e['K10_penale'] = min(rit * netto / 1000, 0.10 * netto)
    # KPI 10 – margine stimato a fine lavori: non si dà sotto il 20% di avanzamento; poi BAC − BAC × AC / EV
    e['K10_finale'] = None if EV / BAC < 0.20 else BAC - BAC * AC / EV
    # sostenibilità
    nr = [f for f in rif if f['codice_eer'] != '17 05 04' and f['data'] <= a]
    e['K12'] = sum(f['tonnellate'] for f in nr if f['operazione'].startswith('R')) / sum(f['tonnellate'] for f in nr)
    e['K13'] = sum(k['importo'] for k in cos if k['categoria'] == 'logistica_insulare' and effettivo(k) and da <= k['data'] <= a) / \
               sum(k['importo'] for k in cos if effettivo(k) and da <= k['data'] <= a)
    # KPI 11: costo dei mezzi ogni 100 € di valore prodotto (ore × quota senza carburante + litri × prezzo del gasolio)
    costo_mezzi = sum(u['ore_lavoro'] * orario_fisso(mez[u['mezzo_id']]) + u['litri_rifornimento'] * par['prezzo_gasolio'] for u in U)
    e['K11_ogni_100'] = costo_mezzi / e['K01_valore'] * 100
    # KPI 14: giornate con la squadra presente senza infortuni
    lavorati = [r for r in rap.values() if da <= r['data'] <= a and any(p['rapportino_id'] == r['id'] for p in pres)]
    infortuni = {ev['rapportino_id'] for ev in T('evento_sicurezza') if ev['tipo'] == 'incidente'}
    e['K14'] = sum(r['id'] not in infortuni for r in lavorati) / len(lavorati)
    e['K15'] = sum(p['ore_uomo'] for p in P if voc[p['voce_id']]['movimentazione_manuale'] == 1) / ore_pres
    # costo unitario della voce 32 (mattonato, giorni reali) e della voce 4 (casseforme, simulata)
    for n in (32, 4):
        eur = q = 0.0
        for p in P:
            if voc[p['voce_id']]['numero'] != n: continue
            pr = [x for x in pres if x['rapportino_id'] == p['rapportino_id']]
            ore_g = sum(x['ore'] for x in pr)
            medio = sum(x['ore'] * ope[x['operaio_id']]['costo_orario'] for x in pr) / ore_g
            mezzi_g = sum(k['importo'] for k in cos if k['categoria'] == 'mezzi' and k['fonte'] == 'calcolato' and k['data'] == dat(p))
            eur += p['ore_uomo'] * medio + mezzi_g * p['ore_uomo'] / ore_g
            q += p['quantita']
        eur += sum(x['quantita'] * x['prezzo_unitario'] for x in cons if x['voce_id'] and voc[x['voce_id']]['numero'] == n
                   and x['prezzo_unitario'] is not None and da <= x['data'] <= a)
        e[f'K02_cu_{n}'] = eur / q if q else None
    return e


def ottenuto(da, a):
    pr, mz, cm, so = kpi.produzione(c, da, a), kpi.mezzi(c, da, a), kpi.commessa(c, a), kpi.sostenibilita(c, da, a)
    cu = {v['voce']: v['costo_unitario'] for v in pr['k02']}
    jcb = next(m for m in mz['mezzi'] if m['mezzo'] == 'MEZ-JCB48Z')
    return dict(K01_valore=pr['valore_prodotto'], K07=pr['k07']['valore'], K04_OEE=mz['k04']['valore'], K03_JCB=jcb['saturazione'],
                K06_litri=mz['k06']['litri'], K05_totale=mz['k05']['totale'], K09_PV=cm['k09']['pv'], K09_EV=cm['k09']['ev'],
                K09_AC=cm['k09']['ac'], K09_SPI=cm['k09']['spi'], K09_CPI=cm['k09']['cpi'], K09_MARGINE=cm['k09']['margine'],
                K10_penale=cm['k10']['penale'], K10_finale=cm['k10']['margine_finale'], K12=so['k12']['valore'], K13=so['k13']['valore'], K14=so['k14']['valore'],
                K11_ogni_100=mz['k11']['ogni_100'],
                K08_manodopera=sum(x['importo'] for x in cm['k08'] if x['categoria'] == 'manodopera'),
                K15=so['k15']['valore'], K02_cu_32=cu.get(32), K02_cu_4=cu.get(4))


ok, n = True, 0
for a in ('2026-11-24', '2027-03-31', '2027-06-30'):
    da = RIP
    e, g = atteso(da, a), ottenuto(da, a)
    print(f'\nalla data {a}')
    for k, v in e.items():
        if v is None and g[k] is None: continue                                  # voce non ancora lavorata a quella data
        if v is None:                                                            # atteso vuoto, ottenuto no: errore
            ok = False; print(f'  {k:14} atteso vuoto, ottenuto {g[k]}  DIVERSO'); continue
        # il back-end espone i valori arrotondati (importi a 2 decimali, indici a 3-4): la tolleranza è mezza unità
        # dell'ultima cifra esposta, quindi qualsiasi differenza vera di calcolo verrebbe segnalata
        importo = k.startswith(('K01', 'K05', 'K06', 'K02_cu', 'K11', 'K08')) or k in ('K09_PV', 'K09_EV', 'K09_AC', 'K09_MARGINE', 'K10_penale', 'K10_finale')
        buono = g[k] is not None and abs(g[k] - v) <= (0.0051 if importo else 0.00051)   # importi a 2 decimali, indici a 3-4
        ok &= buono; n += 1
        print(f'  {k:14}{g[k] if g[k] is not None else float("nan"):16.4f}{v:16.4f}  {"ok" if buono else "DIVERSO"}')
# riproducibilità: stesso seme -> stesso scenario
c2 = genera(SEME, dt.date(2027, 9, 30), R / 'test' / 'completo2.db')
f = lambda cc: cc.execute("SELECT COUNT(*), ROUND(SUM(quantita),3) FROM produzione").fetchone()
rip = f(c) == f(c2)
print('\nstesso seme, stesso scenario:', 'ok' if rip else 'DIVERSO'); ok &= rip
# separazione: nessun dato simulato può cadere nel periodo dei dati reali (difetto D15)
ultimo_reale = c.execute("SELECT MAX(data) FROM rapportino WHERE fonte='reale'").fetchone()[0]
intrusi = c.execute("SELECT COUNT(*) FROM costo WHERE fonte='simulato' AND data<=?", (ultimo_reale,)).fetchone()[0] + \
          c.execute("SELECT COUNT(*) FROM rapportino WHERE fonte='simulato' AND data<=?", (ultimo_reale,)).fetchone()[0]
print('dati simulati nel periodo reale:', intrusi, 'ok' if intrusi == 0 else 'ERRORE'); ok &= intrusi == 0
print(f'\nValori confrontati: {n}. ESITO:', 'TUTTO OK' if ok else 'ERRORI')
c.close(); c2.close()                     # su Windows un database ancora aperto non si può cancellare
for p in ('completo.db', 'completo2.db'):
    (R / 'test' / p).unlink(missing_ok=True)
