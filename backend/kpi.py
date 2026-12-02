"""Calcolo dei 15 KPI (Fase 2, versione 7.2: CPI "in avvio" sotto il 20% di avanzamento; costo stimato a finire nel KPI 10) e dei semafori.
Le interrogazioni sono le stesse verificate con il doppio calcolo in test/verifica_schema.py, estese ai filtri
per periodo, mezzo e voce. Tutte le funzioni ricevono una connessione SQLite e restituiscono dizionari pronti per il JSON."""
import datetime as dt

D = dt.date.fromisoformat
# Sotto il 20% di avanzamento l'indice di costo non ha ancora un valore affidabile: costi di impianto e prime forniture
# pesano su un valore prodotto ancora piccolo. Christensen e Heise (1993), su 155 contratti, trovano che il CPI cumulato
# si stabilizza intorno al 20% di completamento; prima di questa soglia il semaforo del costo resta "in avvio" (n.d.).
SOGLIA_AVVIO = 0.20


def par(c, chiave):
    return c.execute("SELECT valore FROM parametro WHERE chiave=?", (chiave,)).fetchone()[0]


def cantiere(c):
    r = c.execute("""SELECT data_ripresa, data_fine_contrattuale, importo_lavori_computo, ribasso, importo_netto_contrattuale,
                     importo_variante_netto, valore_contabilizzato_ripresa, penale_per_mille, penale_max FROM cantiere WHERE id=1""").fetchone()
    k = dict(zip(('ripresa', 'fine', 'lavori', 'ribasso', 'netto', 'variante', 'contabilizzato', 'penale_mille', 'penale_max'), r))
    k['bac'] = k['lavori'] * (1 - k['ribasso']) + k['variante'] - k['contabilizzato']
    k['netto_aggiornato'] = k['netto'] + k['variante']
    return k


def semaforo(valore, verde, giallo, alto_e_bene=True):
    """verde/giallo: soglie. alto_e_bene=True -> verde se valore >= verde, giallo se >= giallo."""
    if valore is None: return 'n.d.'
    if alto_e_bene:
        return 'verde' if valore >= verde else 'giallo' if valore >= giallo else 'rosso'
    return 'verde' if valore < verde else 'giallo' if valore <= giallo else 'rosso'


# ------------------------------------------------------------------ periodo di riferimento
def periodo(c, da=None, a=None):
    k = cantiere(c)
    ultimo = c.execute("SELECT MAX(data) FROM rapportino").fetchone()[0]
    return (da or k['ripresa'], a or ultimo)


FILTRO_COGET = "v.esecutore='coget'"


# ------------------------------------------------------------------ KPI 1, 2, 7 – produzione
def produzione(c, da=None, a=None, voce=None):
    da, a = periodo(c, da, a)
    rib = cantiere(c)['ribasso']
    fv = "AND v.numero=:voce" if voce else ""
    giorni = c.execute(f"""SELECT r.data, r.fonte, SUM(p.quantita*v.prezzo_unitario)*(1-:rib)
        FROM produzione p JOIN voce_computo v ON v.id=p.voce_id JOIN rapportino r ON r.id=p.rapportino_id
        WHERE r.data BETWEEN :da AND :a {fv} GROUP BY r.data ORDER BY r.data""", dict(rib=rib, da=da, a=a, voce=voce)).fetchall()
    std = par(c, 'costo_orario_standard')
    voci = []
    for r in c.execute(f"""SELECT v.numero, v.descrizione, v.unita_misura, SUM(p.quantita), SUM(p.quantita_rilavorata), SUM(p.ore_uomo),
            v.manodopera_unitaria, v.prezzo_unitario, v.origine
            FROM produzione p JOIN voce_computo v ON v.id=p.voce_id JOIN rapportino r ON r.id=p.rapportino_id
            WHERE r.data BETWEEN :da AND :a AND {FILTRO_COGET} AND p.ore_uomo>0 {fv}
            GROUP BY v.id ORDER BY SUM(p.quantita*v.prezzo_unitario) DESC""", dict(da=da, a=a, voce=voce)):
        num, descr, um, q, ril, ore, mo, pu, orig = r
        prod = q / ore if ore else None
        indice = prod / (std / mo) if prod and mo else None
        voci.append(dict(voce=num, descrizione=descr, um=um, quantita=round(q, 2), ore_uomo=round(ore, 1),
                         produttivita=round(prod, 3) if prod else None, indice=round(indice, 2) if indice else None,
                         semaforo=semaforo(indice, 1.0, 0.8), costo_unitario=costo_unitario(c, num, da, a),
                         prezzo_netto=round(pu * (1 - rib), 2), origine=orig))
    tot = c.execute("""SELECT SUM(p.quantita), SUM(p.quantita_rilavorata) FROM produzione p JOIN rapportino r ON r.id=p.rapportino_id
                       WHERE r.data BETWEEN ? AND ?""", (da, a)).fetchone()
    rilav = tot[1] / tot[0] if tot[0] else None
    valore = sum(g[2] for g in giorni)
    pv_periodo = pv(c, a) - pv(c, (D(da) - dt.timedelta(days=1)).isoformat())
    rapporto = valore / pv_periodo if pv_periodo > 0 else None
    return dict(da=da, a=a, valore_prodotto=round(valore, 2), valore_pianificato=round(pv_periodo, 2),
                k01=dict(valore=round(rapporto, 3) if rapporto else None, semaforo=semaforo(rapporto, 1.0, 0.8),
                         giorni=[dict(data=g[0], fonte=g[1], valore=round(g[2], 2)) for g in giorni]),
                k02=voci, k07=dict(valore=round(rilav, 4) if rilav is not None else None, semaforo=semaforo(rilav, 0.02, 0.05, False)))


def costo_unitario(c, numero, da, a):
    """Costo unitario consuntivo della voce (KPI 2): manodopera al costo medio orario della squadra del giorno,
    quota dei mezzi del giorno in proporzione alle ore-uomo della voce, materiali collegati alla voce."""
    r = c.execute("""WITH g AS (SELECT r.id rid, SUM(p.ore) ore, SUM(p.ore*o.costo_orario) mo FROM rapportino r
                JOIN presenza p ON p.rapportino_id=r.id JOIN operaio o ON o.id=p.operaio_id GROUP BY r.id),
     m AS (SELECT r.id rid, IFNULL(SUM(c.importo),0) mezzi FROM rapportino r
           LEFT JOIN costo c ON c.data=r.data AND c.categoria='mezzi' AND c.fonte='calcolato' GROUP BY r.id),
     lav AS (SELECT SUM(pr.ore_uomo*g.mo/g.ore + m.mezzi*pr.ore_uomo/g.ore) eur, SUM(pr.quantita) q
             FROM produzione pr JOIN voce_computo v ON v.id=pr.voce_id JOIN g ON g.rid=pr.rapportino_id
             JOIN m ON m.rid=pr.rapportino_id JOIN rapportino r ON r.id=pr.rapportino_id
             WHERE v.numero=:n AND r.data BETWEEN :da AND :a),
     mat AS (SELECT IFNULL(SUM(cm.quantita*cm.prezzo_unitario),0) eur FROM consegna_materiale cm
             JOIN voce_computo v ON v.id=cm.voce_id WHERE v.numero=:n AND cm.prezzo_unitario IS NOT NULL AND cm.data BETWEEN :da AND :a)
     SELECT (lav.eur+mat.eur)/lav.q FROM lav, mat""", dict(n=numero, da=da, a=a)).fetchone()[0]
    return round(r, 2) if r else None


# ------------------------------------------------------------------ KPI 3, 4, 5, 6, 11 – mezzi
TIPI_SENZA_SATURAZIONE = ('autocarro leggero', 'attrezzatura')


def mezzi(c, da=None, a=None, mezzo=None):
    da, a = periodo(c, da, a)
    gasolio, co2 = par(c, 'prezzo_gasolio'), par(c, 'co2_kg_l')
    fm = "AND m.codice=:mezzo" if mezzo else ""
    q = dict(da=da, a=a, mezzo=mezzo)
    elenco = []
    for r in c.execute(f"""SELECT m.codice, m.descrizione, m.tipo, SUM(u.ore_disponibili), SUM(u.ore_lavoro), SUM(u.litri_rifornimento),
            m.consumo_orario_scheda, m.costo_orario_riferimento, m.fonte_costo, m.telematica,
            SUM(u.ore_lavoro*(m.costo_orario_riferimento - m.consumo_orario_scheda*:g) + u.litri_rifornimento*:g)
            FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id JOIN rapportino r ON r.id=u.rapportino_id
            WHERE r.data BETWEEN :da AND :a {fm} GROUP BY m.id ORDER BY m.codice""", dict(q, g=gasolio)):
        cod, descr, tipo, disp, lav, litri, scheda, costo_h, fonte, tel, costo_periodo = r
        sat = lav / disp if disp else None
        cons = litri / lav if lav else None
        fermi = c.execute("""SELECT IFNULL(SUM(f.ore),0) FROM fermo f JOIN mezzo m ON m.id=f.mezzo_id JOIN rapportino r ON r.id=f.rapportino_id
                             WHERE m.codice=? AND r.data BETWEEN ? AND ?""", (cod, da, a)).fetchone()[0]
        disp_m = (disp - fermi) / disp if disp else None
        elenco.append(dict(mezzo=cod, descrizione=descr, tipo=tipo, ore_disponibili=round(disp, 1), ore_lavoro=round(lav, 1),
                           saturazione=round(sat, 3) if sat is not None else None,
                           semaforo_saturazione='n.d.' if tipo in TIPI_SENZA_SATURAZIONE else semaforo(sat, .7, .5),
                           disponibilita=round(disp_m, 3) if disp_m is not None else None, litri=round(litri, 1),
                           consumo_orario=round(cons, 2) if cons else None, consumo_scheda=scheda,
                           scostamento_consumo=round(cons / scheda - 1, 3) if cons else None,
                           semaforo_consumo=semaforo(cons / scheda - 1 if cons else None, .15, .30, False),
                           k11_costo_orario=round(costo_h, 2), fonte_costo=fonte, k11_costo_periodo=round(costo_periodo, 2),
                           telematica=bool(tel)))
    litri_tot = sum(m['litri'] for m in elenco)
    valore = produzione(c, da, a)['valore_prodotto']
    costo_mezzi = sum(m['k11_costo_periodo'] for m in elenco)
    return dict(da=da, a=a, mezzi=elenco, k04=oee(c, da, a), k05=costo_fermi(c, da, a),
                k11=dict(costo=round(costo_mezzi, 2), ogni_100=round(costo_mezzi / valore * 100, 2) if valore else None, semaforo='n.d.'),
                k06=dict(litri=round(litri_tot, 1), co2_kg=round(litri_tot * co2, 1),
                         litri_per_1000=round(litri_tot / (valore / 1000), 2) if valore else None))


def oee(c, da, a):
    """OEE semplificato della squadra Coget: disponibilità × prestazione × qualità (definizioni della Fase 2)."""
    std, turno = par(c, 'costo_orario_standard'), par(c, 'ore_turno')
    q = dict(da=da, a=a)
    giorni = c.execute("SELECT COUNT(*) FROM rapportino WHERE data BETWEEN :da AND :a", q).fetchone()[0]
    if not giorni: return None
    fc = c.execute("""SELECT IFNULL(SUM(f.ore),0) FROM fermo f JOIN rapportino r ON r.id=f.rapportino_id
                      WHERE f.mezzo_id IS NULL AND r.data BETWEEN :da AND :a""", q).fetchone()[0]
    pres = c.execute("SELECT IFNULL(SUM(p.ore),0) FROM presenza p JOIN rapportino r ON r.id=p.rapportino_id WHERE r.data BETWEEN :da AND :a", q).fetchone()[0]
    fs = c.execute("""SELECT IFNULL(SUM(f.ore*(SELECT COUNT(*) FROM presenza p WHERE p.rapportino_id=f.rapportino_id)),0)
                      FROM fermo f JOIN rapportino r ON r.id=f.rapportino_id WHERE f.mezzo_id IS NULL AND r.data BETWEEN :da AND :a""", q).fetchone()[0]
    hstd, vok, vtot = c.execute(f"""SELECT SUM(p.quantita*v.manodopera_unitaria/{std}), SUM((p.quantita-p.quantita_rilavorata)*v.prezzo_unitario),
        SUM(p.quantita*v.prezzo_unitario) FROM produzione p JOIN voce_computo v ON v.id=p.voce_id JOIN rapportino r ON r.id=p.rapportino_id
        WHERE r.data BETWEEN :da AND :a AND {FILTRO_COGET} AND p.ore_uomo>0""", q).fetchone()
    if not hstd:                  # nessuna lavorazione della squadra Coget nel periodo: indicatore non applicabile
        return None
    A = (turno * giorni - fc) / (turno * giorni)
    P = min(1.0, hstd / (pres - fs)) if hstd and pres - fs > 0 else 0.0
    Q = vok / vtot if vtot else 1.0
    v = A * P * Q
    return dict(valore=round(v, 3), disponibilita=round(A, 3), prestazione=round(P, 3), qualita=round(Q, 3), semaforo=semaforo(v, .6, .4))


def costo_fermi(c, da, a):
    """KPI 5: fermi di mezzo alla quota oraria del mezzo senza carburante (macchina ferma); fermi di cantiere al costo
    degli operai presenti più la stessa quota dei mezzi presenti in cantiere."""
    g = par(c, 'prezzo_gasolio')
    fermo_h = "(m.costo_orario_riferimento - m.consumo_orario_scheda*:g)"
    righe = c.execute(f"""SELECT cf.codice, cf.descrizione, cf.ambito, SUM(f.ore), SUM(f.ore * CASE WHEN f.mezzo_id IS NOT NULL
            THEN (SELECT {fermo_h} FROM mezzo m WHERE m.id=f.mezzo_id)
            ELSE (SELECT IFNULL(SUM(o.costo_orario),0) FROM presenza p JOIN operaio o ON o.id=p.operaio_id WHERE p.rapportino_id=f.rapportino_id)
               + (SELECT IFNULL(SUM({fermo_h}),0) FROM utilizzo_mezzo u JOIN mezzo m ON m.id=u.mezzo_id
                  WHERE u.rapportino_id=f.rapportino_id) END), COUNT(*)
            FROM fermo f JOIN causale_fermo cf ON cf.id=f.causale_id JOIN rapportino r ON r.id=f.rapportino_id
            WHERE r.data BETWEEN :da AND :a GROUP BY cf.id ORDER BY 5 DESC""", dict(da=da, a=a, g=g)).fetchall()
    tot = sum(r[4] for r in righe)
    diretti = costi_effettivi(c, da, a)
    quota = tot / diretti if diretti else None
    return dict(totale=round(tot, 2), quota_costi=round(quota, 4) if quota is not None else None,
                semaforo=semaforo(quota, .05, .10, False),
                causali=[dict(codice=r[0], descrizione=r[1], ambito=r[2], ore=round(r[3], 1), costo=round(r[4], 2), eventi=r[5]) for r in righe])


# ------------------------------------------------------------------ KPI 8, 9, 10 – commessa
COSTO_EFFETTIVO = "categoria<>'generali' AND NOT (fonte='impresus' AND categoria IN ('manodopera','mezzi'))"


def costi_effettivi(c, da, a):
    return c.execute(f"SELECT IFNULL(SUM(importo),0) FROM costo WHERE {COSTO_EFFETTIVO} AND data BETWEEN ? AND ?", (da, a)).fetchone()[0]


def pv(c, al):
    k = cantiere(c)
    f = c.execute("""SELECT SUM((v.quantita_prevista-v.quantita_ripresa)*v.prezzo_unitario*MAX(0.0,MIN(1.0,
            (julianday(:al)-julianday(a.inizio_previsto))/(julianday(a.fine_prevista)-julianday(a.inizio_previsto)))))
            / SUM((v.quantita_prevista-v.quantita_ripresa)*v.prezzo_unitario)
            FROM voce_computo v JOIN attivita a ON a.id=v.attivita_id""", dict(al=al)).fetchone()[0]
    return k['bac'] * f


def ev(c, al):
    k = cantiere(c)
    return c.execute("""SELECT IFNULL(SUM((p.quantita-p.quantita_rilavorata)*v.prezzo_unitario),0)*(1-:rib) FROM produzione p
        JOIN voce_computo v ON v.id=p.voce_id JOIN rapportino r ON r.id=p.rapportino_id
        WHERE r.data BETWEEN :rip AND :al""", dict(rib=k['ribasso'], rip=k['ripresa'], al=al)).fetchone()[0]


def commessa(c, al=None):
    k = cantiere(c)
    al = al or c.execute("SELECT MAX(data) FROM rapportino").fetchone()[0]
    PV, EV = pv(c, al), ev(c, al)
    AC = costi_effettivi(c, k['ripresa'], al)
    spi = EV / PV if PV else None
    cpi = EV / AC if AC else None
    in_avvio = EV / k['bac'] < SOGLIA_AVVIO
    durata = (D(k['fine']) - D(k['ripresa'])).days
    stima = round(durata / spi) if spi else None
    ritardo = max(0, stima - durata) if stima else None
    penale = min(ritardo * k['netto_aggiornato'] * k['penale_mille'] / 1000, k['penale_max'] * k['netto_aggiornato']) if ritardo is not None else None
    fine_stimata = (D(k['ripresa']) + dt.timedelta(days=stima)).isoformat() if stima else None
    in_stagione = fine_stimata and 601 <= int(fine_stimata[5:7]) * 100 + int(fine_stimata[8:10]) <= 930
    # KPI 10 – previsione dei costi (Earned Value): costo stimato a finire EAC = AC + (BAC − EV) / CPI, cioè il lavoro che manca
    # costerà con l'efficienza di costo osservata finora; margine stimato a fine lavori (VAC) = BAC − EAC, sui soli lavori dalla
    # ripresa. Sotto la soglia di avvio la previsione non si dà, perché il CPI non è ancora stabile (Christensen & Heise 1993).
    eac = AC + (k['bac'] - EV) / cpi if cpi and not in_avvio else None
    vac = k['bac'] - eac if eac is not None else None
    # KPI 8: costi cumulati per mese e categoria (stesso perimetro di AC)
    # avanzamento per attività del cronoprogramma (la "scalinata" della dashboard): peso = valore residuo alla ripresa,
    # eseguito = quota del residuo prodotta e conforme alla data, previsto = quota pianificata alla stessa data
    attivita = []
    for num, descr, ini, fin, peso, fatto in c.execute("""SELECT a.numero, a.descrizione, a.inizio_previsto, a.fine_prevista,
            (SELECT SUM((v.quantita_prevista-v.quantita_ripresa)*v.prezzo_unitario) FROM voce_computo v WHERE v.attivita_id=a.id),
            (SELECT IFNULL(SUM((p.quantita-p.quantita_rilavorata)*v.prezzo_unitario),0) FROM produzione p JOIN voce_computo v ON v.id=p.voce_id
             JOIN rapportino r ON r.id=p.rapportino_id WHERE v.attivita_id=a.id AND r.data BETWEEN :rip AND :al)
            FROM attivita a ORDER BY a.inizio_previsto, a.numero""", dict(rip=k['ripresa'], al=al)):
        if not peso: continue
        durata_a = max(1, (D(fin) - D(ini)).days)
        attivita.append(dict(numero=num, descrizione=descr, inizio=ini, fine=fin, peso=round(peso * (1 - k['ribasso']), 2),
                             eseguito=round(min(1.0, fatto / peso), 4), previsto=round(max(0.0, min(1.0, (D(al) - D(ini)).days / durata_a)), 4)))
    mesi = c.execute(f"""SELECT substr(data,1,7), categoria, SUM(importo) FROM costo WHERE {COSTO_EFFETTIVO} AND data BETWEEN ? AND ?
                        GROUP BY 1, 2 ORDER BY 1""", (k['ripresa'], al)).fetchall()
    return dict(al=al, bac=round(k['bac'], 2),
                k09=dict(pv=round(PV, 2), ev=round(EV, 2), ac=round(AC, 2), spi=round(spi, 3) if spi else None,
                         cpi=round(cpi, 3) if cpi else None, semaforo_spi=semaforo(spi, 1.0, 0.9), semaforo_cpi='n.d.' if in_avvio else semaforo(cpi, 1.0, 0.9), in_avvio=in_avvio,
                         margine=round(EV - AC, 2), margine_pct=round((EV - AC) / EV, 4) if EV else None,
                         avanzamento=round(EV / k['bac'], 4)),
                k10=dict(durata_contrattuale=durata, durata_stimata=stima, fine_contrattuale=k['fine'], fine_stimata=fine_stimata,
                         ritardo_giorni=ritardo, penale=round(penale, 2) if penale is not None else None,
                         penale_giornaliera=round(k['netto_aggiornato'] / 1000, 2), in_stagione=bool(in_stagione),
                         semaforo='n.d.' if ritardo is None else 'verde' if ritardo == 0 else 'giallo' if ritardo <= 15 else 'rosso',
                         costo_a_finire=round(eac, 2) if eac is not None else None, costo_residuo=round(eac - AC, 2) if eac is not None else None,
                         margine_finale=round(vac, 2) if vac is not None else None,
                         margine_finale_pct=round(vac / k['bac'], 4) if vac is not None else None,
                         semaforo_costo='n.d.' if in_avvio else semaforo(cpi, 1.0, 0.9)),
                k08=[dict(mese=m, categoria=cat, importo=round(v, 2)) for m, cat, v in mesi], attivita=attivita)


# ------------------------------------------------------------------ KPI 12, 13, 14, 15 – sostenibilità e persone
def sostenibilita(c, da=None, a=None):
    k = cantiere(c)
    da0, a0 = periodo(c, da, a)
    tot, rec = c.execute("""SELECT SUM(tonnellate), SUM(CASE WHEN operazione LIKE 'R%' THEN tonnellate ELSE 0 END) FROM rifiuto
                            WHERE codice_eer<>'17 05 04' AND data <= ?""", (a0,)).fetchone()
    k12 = rec / tot if tot else None
    per_eer = c.execute("""SELECT codice_eer, SUM(tonnellate), SUM(CASE WHEN operazione LIKE 'R%' THEN tonnellate ELSE 0 END), COUNT(*)
                           FROM rifiuto WHERE data<=? GROUP BY codice_eer""", (a0,)).fetchall()
    ins = c.execute(f"SELECT IFNULL(SUM(importo),0) FROM costo WHERE categoria='logistica_insulare' AND {COSTO_EFFETTIVO} AND data BETWEEN ? AND ?", (da0, a0)).fetchone()[0]
    dir_ = costi_effettivi(c, da0, a0)
    k13 = ins / dir_ if dir_ else None
    # KPI 14 – sicurezza: giornate lavorate (con squadra presente) senza infortuni; i quasi incidenti segnalati si contano a
    # parte, come segnale di attenzione (più segnalazioni non è un peggioramento: è prevenzione)
    k14d, k14inf, k14qi = c.execute("""SELECT COUNT(*),
        SUM(EXISTS(SELECT 1 FROM evento_sicurezza e WHERE e.rapportino_id=r.id AND e.tipo='incidente')),
        (SELECT COUNT(*) FROM evento_sicurezza e JOIN rapportino rr ON rr.id=e.rapportino_id WHERE e.tipo='quasi_incidente' AND rr.data BETWEEN :da AND :a)
        FROM rapportino r WHERE r.data BETWEEN :da AND :a AND EXISTS(SELECT 1 FROM presenza p WHERE p.rapportino_id=r.id)""",
        dict(da=da0, a=a0)).fetchone()
    k14 = (k14d - (k14inf or 0)) / k14d if k14d else None
    mmc = c.execute("""SELECT IFNULL(SUM(p.ore_uomo),0) FROM produzione p JOIN voce_computo v ON v.id=p.voce_id JOIN rapportino r ON r.id=p.rapportino_id
                       WHERE v.movimentazione_manuale=1 AND r.data BETWEEN ? AND ?""", (da0, a0)).fetchone()[0]
    pres = c.execute("SELECT IFNULL(SUM(p.ore),0) FROM presenza p JOIN rapportino r ON r.id=p.rapportino_id WHERE r.data BETWEEN ? AND ?", (da0, a0)).fetchone()[0]
    k15 = mmc / pres if pres else None
    eventi = c.execute("""SELECT r.data, e.tipo, e.descrizione FROM evento_sicurezza e JOIN rapportino r ON r.id=e.rapportino_id
                          WHERE r.data BETWEEN ? AND ? ORDER BY r.data""", (da0, a0)).fetchall()
    return dict(da=da0, a=a0,
                k12=dict(valore=round(k12, 4) if k12 is not None else None, semaforo=semaforo(k12, .70, .70),
                         per_codice=[dict(eer=e, t=round(t, 1), recupero=round(r, 1), formulari=n) for e, t, r, n in per_eer]),
                k13=dict(valore=round(k13, 4) if k13 is not None else None, importo=round(ins, 2), semaforo='n.d.'),
                k14=dict(valore=round(k14, 4) if k14 is not None else None, giornate=k14d, infortuni=k14inf or 0, quasi_incidenti=k14qi,
                         semaforo=semaforo(k14, 1.0, .99)),
                k15=dict(valore=round(k15, 4) if k15 is not None else None, ore_mmc=round(mmc, 1), ore_presenti=pres, semaforo=semaforo(k15, .15, .30, False)),
                eventi_sicurezza=[dict(data=d, tipo=t, descrizione=s) for d, t, s in eventi])


# ------------------------------------------------------------------ andamento nel tempo (settimanale) e storicizzazione
def settimane(c, al=None):
    k = cantiere(c)
    al = al or c.execute("SELECT MAX(data) FROM rapportino").fetchone()[0]
    g = D(k['ripresa']) + dt.timedelta(days=(4 - D(k['ripresa']).weekday()) % 7)   # primo venerdì
    out = []
    while g <= D(al):
        out.append(g.isoformat()); g += dt.timedelta(days=7)
    if not out or out[-1] != al: out.append(al)
    return out


def storicizza(c, al=None):
    """UC9: ricalcola e salva nello storico i KPI principali a fine settimana (kpi_valore)."""
    c.execute("DELETE FROM kpi_valore")
    k = cantiere(c)
    for g in settimane(c, al):
        inizio = max(D(k['ripresa']), D(g) - dt.timedelta(days=6)).isoformat()
        cm = commessa(c, g)['k09']
        o = oee(c, inizio, g)
        s = sostenibilita(c, k['ripresa'], g)
        valori = [('K09_SPI', cm['spi'], cm['semaforo_spi']), ('K09_CPI', cm['cpi'], cm['semaforo_cpi']),
                  ('K09_PV', cm['pv'], 'n.d.'), ('K09_EV', cm['ev'], 'n.d.'), ('K09_AC', cm['ac'], 'n.d.'),
                  ('K09_MARGINE_PCT', cm['margine_pct'], 'n.d.'),
                  ('K04_OEE', o['valore'] if o else None, o['semaforo'] if o else 'n.d.'),
                  ('K14_SICUREZZA', s['k14']['valore'], s['k14']['semaforo']), ('K15_MMC', s['k15']['valore'], s['k15']['semaforo'])]
        c.executemany("INSERT INTO kpi_valore(cantiere_id,data,periodo,kpi,ambito,valore,semaforo) VALUES (1,?,'settimana',?,'cantiere',?,?)",
                      [(g, kk, v, sem) for kk, v, sem in valori])
    c.commit()
