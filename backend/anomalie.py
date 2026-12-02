"""Rilevazione delle anomalie (Fase 2, versione 7): sei tipologie operative, ricalcolate a ogni importazione o nuovo rapportino.
Nessuna anomalia confronta il rapportino con il gestionale: per scelta aziendale i costi dei mezzi non vi sono registrati.
Le anomalie già chiuse dall'ufficio restano chiuse: si confrontano tipo, data e riferimento."""


import datetime as dt
from calendario import lavorativo


def rapportini_mancanti(c):
    """Giorni lavorativi tra la ripresa e l'ultimo rapportino, fuori dalle sospensioni, senza rapportino."""
    rip, ultimo = c.execute("SELECT (SELECT data_ripresa FROM cantiere WHERE id=1), MAX(data) FROM rapportino").fetchone()
    presenti = {d for (d,) in c.execute("SELECT data FROM rapportino")}
    sospesi = c.execute("SELECT data_inizio, data_fine FROM sospensione").fetchall()
    g, fine, out = dt.date.fromisoformat(rip), dt.date.fromisoformat(ultimo), []
    while g <= fine:
        s = g.isoformat()
        if lavorativo(g) and s not in presenti and not any(i <= s <= f for i, f in sospesi):
            out.append(s)
        g += dt.timedelta(days=1)
    return out


def rileva(c, soglia_consumo=None):
    if soglia_consumo is None:
        soglia_consumo = c.execute("SELECT valore FROM parametro WHERE chiave='soglia_consumo'").fetchone()[0]
    nuove = []
    # 1. guasto dei mezzi
    for d, m, ore in c.execute("""SELECT r.data, m.codice, f.ore FROM fermo f JOIN causale_fermo cf ON cf.id=f.causale_id
            JOIN mezzo m ON m.id=f.mezzo_id JOIN rapportino r ON r.id=f.rapportino_id WHERE cf.codice='GUASTO'"""):
        nuove.append((d, 'guasto', f'mezzo={m}', f'Guasto: {ore:g} ore di fermo'.replace('.', ','), 'media'))
    # 2. eventi di sicurezza e quasi incidenti
    for d, t, s in c.execute("""SELECT r.data, e.tipo, e.descrizione FROM evento_sicurezza e JOIN rapportino r ON r.id=e.rapportino_id"""):
        nuove.append((d, 'sicurezza', 'cantiere', f'{t.replace("_", " ")}: {s}', 'alta' if t == 'incidente' else 'media'))
    # 3. consumo orario fuori soglia rispetto alla scheda tecnica
    for d, m, cons, scheda in c.execute("""SELECT r.data, m.codice, u.litri_rifornimento/u.ore_lavoro, m.consumo_orario_scheda
            FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id JOIN rapportino r ON r.id=u.rapportino_id
            WHERE u.ore_lavoro >= 2 AND u.litri_rifornimento/u.ore_lavoro > m.consumo_orario_scheda*(1+?)""", (soglia_consumo,)):
        nuove.append((d, 'consumo_fuori_soglia', f'mezzo={m}', f'Consumo {cons:.1f} l/h contro {scheda:g} l/h di scheda (+{(cons / scheda - 1) * 100:.0f}%)'.replace('.', ','), 'bassa'))
    # 4. giornata lavorativa senza rapportino (le giornate perse si registrano con la causale: non mancano)
    for d in rapportini_mancanti(c):
        nuove.append((d, 'rapportino_mancante', 'cantiere', 'Giornata lavorativa senza rapportino: registrare il lavoro o la causale della giornata persa', 'media'))
    # 5. manutenzione programmata in scadenza: ore di lavoro del mezzo dall'ultima manutenzione oltre la soglia
    soglia_h = c.execute("SELECT valore FROM parametro WHERE chiave='ore_manutenzione'").fetchone()[0]
    ore, avvisato = {}, set()
    for d, m, lav, manut in c.execute("""SELECT r.data, m.codice, u.ore_lavoro,
            EXISTS(SELECT 1 FROM fermo f JOIN causale_fermo cf ON cf.id=f.causale_id
                   WHERE f.rapportino_id=r.id AND f.mezzo_id=m.id AND cf.codice='MANUTENZIONE')
            FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id JOIN rapportino r ON r.id=u.rapportino_id ORDER BY r.data"""):
        if manut:
            ore[m] = 0; avvisato.discard(m)
        ore[m] = ore.get(m, 0) + lav
        if ore[m] > soglia_h and m not in avvisato:
            avvisato.add(m)
            nuove.append((d, 'manutenzione_in_scadenza', f'mezzo={m}', f'{ore[m]:.0f} ore di lavoro dall\'ultima manutenzione programmata (soglia {soglia_h:g})', 'bassa'))
    chiuse = {(d, t, r) for d, t, r in c.execute("SELECT data, tipo, riferimento FROM anomalia WHERE stato='chiusa'")}
    c.execute("DELETE FROM anomalia WHERE stato='aperta' AND tipo<>'kpi_rosso'")
    c.executemany("INSERT INTO anomalia(cantiere_id,data,tipo,riferimento,descrizione,gravita) VALUES (1,?,?,?,?,?)",
                  [a for a in {(d, t, r, s, g) for d, t, r, s, g in nuove} if (a[0], a[1], a[2]) not in chiuse])
    # 6. KPI in rosso nello storico settimanale
    c.execute("DELETE FROM anomalia WHERE tipo='kpi_rosso' AND stato='aperta'")
    # solo quando l'indicatore passa al rosso (non ogni settimana in cui resta rosso)
    c.execute("""INSERT INTO anomalia(cantiere_id,data,tipo,riferimento,descrizione,gravita)
                 SELECT 1, data, 'kpi_rosso', 'kpi=' || kpi, kpi || ' passa in rosso: ' || replace(printf('%.2f', valore), '.', ','), 'alta'
                 FROM (SELECT data, kpi, valore, semaforo, LAG(semaforo) OVER (PARTITION BY kpi ORDER BY data) prima
                       FROM kpi_valore WHERE periodo='settimana')
                 WHERE semaforo='rosso' AND (prima IS NULL OR prima<>'rosso')""")
    c.commit()
    return c.execute("SELECT COUNT(*) FROM anomalia WHERE stato='aperta'").fetchone()[0]
