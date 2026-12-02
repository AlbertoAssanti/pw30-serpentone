"""Pseudonimizza la stampa dei movimenti del gestionale (estratta con estrai_stampa_gestionale.py).
Nessun nome di persona, targa, numero di documento, fornitore o marchio commerciale nel file prodotto.
I nomi da sostituire non sono nel codice: stanno nel file riservato privato/nomi_riservati.json, escluso dal
repository. Alla fine lo script controlla che nessuno di quei nomi sia rimasto nel file prodotto.
Uso: python strumenti/pseudonimizza_stampa.py estratto.json movimenti_gestionale.csv"""
import json, re, csv, sys
from collections import defaultdict
from pathlib import Path
src, out = sys.argv[1], sys.argv[2]
P = json.load(open(Path(__file__).parent / 'privato' / 'nomi_riservati.json', encoding='utf-8'))
r = json.load(open(src, encoding='utf-8'))
num = lambda s: float(s.replace('´', ''))
OPERAI = {'Dip.005': 'Operaio 1', 'Dip.020': 'Operaio 2', 'Dip.008': 'Operaio 3', 'Dip.010': 'Operaio 4',
          'Dip.006': 'Operaio 5', 'Dip.007': 'Operaio 6', 'Dip.013': 'Operaio 7'}
# fornitore pseudonimo e tipo, dal conto di carico o dal testo
def fornitore(x):
    t = (x['des_carico'] + ' ' + x['des_risorsa'] + ' ' + x['descrizione'] + ' ' + x['cod_risorsa']).upper()
    c = x['cod_carico']
    if x['cod_risorsa'] == 'Dip.011': return 'Fornitore K', 'struttura ricettiva (isola)'   # alloggio registrato tra i dipendenti
    if c == 'DIP-01': return 'Coget (personale)', 'personale proprio'
    if x['cod_risorsa'] in ('Mach. Straliss', 'Mach.Daily', 'Mach.Daily 2', 'Mach.JCB 48Z', 'Mach.Minipala'):
        return 'Coget (parco mezzi)', 'mezzi propri'
    if c == '116': return 'Subappaltatore', 'subappalto'
    if c == '$SPESEINT': return 'Coget (costi generali)', 'costi generali'
    if c == '028': return 'Fornitore A', 'rivendita edile'
    if c == '038': return 'Fornitore B', 'rivendita edile'
    if c == '042': return 'Fornitore D', 'ferramenta e DPI'
    if c == '009': return 'Fornitore F', 'produttore di calcestruzzi e additivi'
    for testo, f, tipo in P['fornitori_da_testo'][:3]:          # compagnie di navigazione
        if testo in t: return f, tipo
    if c == 'SPES-046' or 'PRENOTAZIONE' in t: return 'Fornitore L', 'trasporto marittimo'
    if 'ALISCAFO' in t: return 'Compagnia di aliscafi', 'trasporto marittimo'
    for testo, f, tipo in P['fornitori_da_testo'][3:5]:         # distributori di carburante
        if testo in t: return f, tipo
    if c == '083': return 'Fornitore I', 'ricambi e lubrificanti (isola)'
    if c == '074': return 'Fornitore J', 'struttura ricettiva (isola)'
    if 'HOTEL' in t or c == 'SI-2': return 'Fornitore K', 'struttura ricettiva (isola)'
    if P['fornitori_da_testo'][5][0] in t or 'SCOOTE' in t or 'AUTONOLEGGIO MACCHIN' in t: return 'Fornitore N', 'noleggio veicoli (isola)'
    if c == '0004': return 'Fornitore O', 'noleggio veicoli (isola)'
    if c == 'NOL-001': return 'Fornitore P', 'noleggio veicoli (isola)'
    if c == '045': return 'Fornitore Q', 'noleggio servizi igienici'
    if c == 'SPES-047': return 'Fornitore R', 'utenze'
    if c == 'SPES-080': return 'Fornitore S', 'laboratorio di analisi'
    if c == 'SPES-036': return 'Garanzie e polizze', 'garanzie e assicurazioni'
    if c == 'RISTORANTE': return 'Ristorante', 'vitto in trasferta'
    if c == '001': return 'Coget (parco mezzi)', 'mezzi propri'
    raise ValueError(x)
# descrizioni generiche delle risorse (senza marchi, targhe e nomi)
RIS = {'Mat.1123': 'monoblocco prefabbricato ad uso ufficio di cantiere', 'Mat.1206': 'prodotto in sacchi per calcestruzzo (da identificare)',
       'Mat.1252': 'occhiali di protezione (DPI)', 'Mat. 1179': 'smalto', 'Mat. 1184': 'ruota in gomma girevole',
       'Mat. 1183': 'ruota in gomma fissa', 'Mat. 1185': 'pennello piatto', 'Mat.1437': 'lubrificanti e ricambi',
       'Mat.1436': 'gasolio', 'Mat.1251': 'gasolio per gruppo elettrogeno', 'Mat.1196': 'pernottamento e cena',
       'Mach. Straliss': 'autocarro Iveco Stralis 26 t con gru', 'Mach.Daily': 'autocarro Iveco Daily (1)',
       'Mach.Daily 2': 'autocarro Iveco Daily (2)', 'Mach.JCB 48Z': 'miniescavatore JCB 48Z',
       'Mach.Minipala': 'minipala Gehl', 'Dip.011': 'pernottamento in albergo (registrato tra i dipendenti)',
       'SP-2': 'camera tripla in albergo', 'SP-3': 'camera matrimoniale in albergo', 'SP-161': 'gasolio per auto a noleggio',
       'SP-178': 'gasolio', 'Nol.015': 'noleggio auto', 'Nol.030': 'noleggio auto (1 giorno)', 'Nol.014': 'nolo bagno chimico',
       'Mach. Nol. Scooter': 'noleggio scooter', 'Mach. Nol. macchina': 'noleggio auto', 'Rist.101': 'spese di ristorante',
       'SP-75': 'analisi di caratterizzazione del rifiuto', 'Mat 213': 'vernice spray'}
SOST = [(r'\b[A-Z]{2}\s?\d{3}\s?[A-Z]{2}\b', '')] + [tuple(x) for x in P['sostituzioni']]   # targhe, poi nomi e marchi
def pulisci(s):
    for a, b in SOST: s = re.sub(a, b, s, flags=re.I if a.islower() else 0)
    s = re.sub(r'([a-z])([A-Z])', r'\1 \2', s)                       # righe unite senza spazio
    s = re.sub(r'(?i)\btraghetto\s+(traghetto|thragheto|trghaetto)\b', 'traghetto', s)
    return re.sub(r'\s+', ' ', s).strip(' ;,.:+')
# testo del rapportino per giorno: la descrizione più lunga tra le righe dei dipendenti
giorno = defaultdict(str)
for x in r:
    if x['cod_risorsa'] in OPERAI and len(x['descrizione']) > len(giorno[x['data']]): giorno[x['data']] = x['descrizione']
SOLO_NOME_FORNITORE = set(P['descrizioni_solo_nome'])
docid = {}
rows = []
for x in r:
    f, tf = fornitore(x)
    d = x['data']; iso = f'{d[6:]}-{d[3:5]}-{d[:2]}'
    cod = OPERAI.get(x['cod_risorsa'], x['cod_risorsa'])
    for nome in {n for n, f, tipo in P['fornitori_da_testo'] if tipo == 'trasporto marittimo'}:   # nome della compagnia nel codice
        cod = re.sub(re.escape(nome).replace('\\ ', ' ?') + '( STRALIS)?', 'TRAGHETTO', cod, flags=re.I)
    if x['cod_risorsa'] in OPERAI: ris = cod
    elif x['cod_risorsa'] in RIS: ris = RIS[x['cod_risorsa']]
    elif tf == 'trasporto marittimo':
        t = (x['des_risorsa'] + ' ' + x['descrizione']).upper()
        ris = ('abbonamento traghetto' if 'ABBONAMENTO' in t else 'biglietto aliscafo' if 'ALISCAFO' in t
               else 'traghetto: imbarco autocarro Stralis e passeggeri' if 'STRA' in t
               else 'traghetto: imbarco Daily e passeggeri' if 'DAILY' in t or 'VEICOL' in t or 'AUTOMEZZO' in t
               else 'traghetto: prenotazione o prevendita' if 'PREVENDITA' in t or 'PRENOT' in t
               else 'biglietto traghetto passeggeri')
    elif x['cod_carico'] == '116': ris = 'lavori in subappalto'
    elif x['cod_risorsa'].startswith('$RIP'): ris = 'ripartizione dei costi generali dell\'impresa'
    else: ris = pulisci(x['des_risorsa']).lower()
    desc = giorno[x['data']] if x['cod_risorsa'] in OPERAI else x['descrizione']
    desc = '' if desc.strip() in SOLO_NOME_FORNITORE else pulisci(desc)
    nr = x['nr_doc'].strip()
    if nr and nr != '0':
        docid.setdefault((f, x['tipo_doc'], nr), f'DOC-{len(docid)+1:03d}')
        doc = docid[(f, x['tipo_doc'], nr)]
    else: doc = ''
    rows.append(dict(data=iso, categoria_gestionale=x['tipo_risorsa'], codice_risorsa=cod, risorsa=ris, fornitore=f,
                     tipo_fornitore=tf, um=x['um'], quantita=num(x['qt']), prezzo=num(x['prezzo']), importo=num(x['totale']),
                     tipo_documento=x['tipo_doc'] or '', documento=doc, descrizione=desc))
rows.sort(key=lambda z: z['data'])   # ordine stabile: a parità di data resta l'ordine della stampa
with open(out, 'w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), round(sum(z['importo'] for z in rows), 2))
rimasti = [(i, k) for i, z in enumerate(rows) for k, v in z.items() for n in P['nomi_vietati'] if n.lower() in str(v).lower()]
assert not rimasti, f'nomi rimasti nel file: {rimasti[:5]}'
print('controllo dei nomi: nessun nome riservato nel file prodotto')
