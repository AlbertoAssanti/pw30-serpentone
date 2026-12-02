"""PW 30 – Robustezza della proiezione: confronto tra dieci inverni simulati (semi 2026-2035).
Per ogni seme genera la proiezione fino a fine lavori e misura, dal 15/12 in poi, l'indice dei tempi (SPI) più basso e le
settimane con un semaforo rosso o giallo sui tempi; poi SPI al 31/03, margine e data di fine lavori. Prova anche la previsione dei
costi del KPI 10: il margine stimato a fine lavori calcolato al 31/03 è confrontato con il margine finale dello stesso inverno. Lo scenario centrale
(SEME_PRINCIPALE in generatore/genera.py) è il seme con il sesto SPI minimo in ordine crescente (mediana superiore).
Uso, dalla cartella del progetto:  python strumenti/confronta_semi.py"""
import sys, datetime as dt, tempfile, pathlib, statistics
RADICE = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RADICE / d) for d in ('backend', 'generatore', 'database')]
import genera as G, kpi                                            # noqa: E402

db = str(pathlib.Path(tempfile.gettempdir()) / 'pw30_semi.db')
righe = []
for seme in range(2026, 2036):
    c = G.genera(seme, dt.date(2027, 9, 30), db)
    sett = [kpi.commessa(c, g) for g in kpi.settimane(c) if g >= '2026-12-15']
    rossa = lambda k: k['k10']['semaforo'] == 'rosso' or k['k09']['semaforo_spi'] == 'rosso'
    gialla = lambda k: not rossa(k) and (k['k10']['semaforo'] == 'giallo' or k['k09']['semaforo_spi'] == 'giallo')
    fine = c.execute("SELECT MAX(r.data) FROM rapportino r JOIN presenza p ON p.rapportino_id=r.id").fetchone()[0]
    righe.append(dict(seme=seme, spi_min=min(k['k09']['spi'] for k in sett), rosse=sum(map(rossa, sett)), gialle=sum(map(gialla, sett)),
                      spi_31_03=kpi.commessa(c, '2027-03-31')['k09']['spi'], margine=kpi.commessa(c, fine)['k09']['margine_pct'], fine=fine,
                      stima=kpi.commessa(c, '2027-03-31')['k10']['margine_finale_pct']))
    c.close()
# il margine finale è sul valore prodotto, la stima sul budget residuo: a fine lavori le due basi coincidono (EV ≈ BAC)
print(f"{'seme':>5} {'SPI min':>8} {'sett. rosse':>11} {'gialle':>6} {'SPI 31/03':>9} {'stima 31/03':>11} {'margine':>8}  fine lavori")
for r in righe:
    st = f"{r['stima']:>11.1%}" if r['stima'] is not None else f"{'in avvio':>11}"
    print(f"{r['seme']:>5} {r['spi_min']:>8.3f} {r['rosse']:>11} {r['gialle']:>6} {r['spi_31_03']:>9.3f} {st} {r['margine']:>8.1%}  {r['fine']}")
err = [abs(r['stima'] - r['margine']) for r in righe if r['stima'] is not None]
print(f"\nprevisione del margine fatta al 31/03: scarto medio dal margine finale {statistics.mean(err):.1%} del budget, "
      f"massimo {max(err):.1%} ({len(err)} inverni su 10 con la stima disponibile)")
centrale = sorted(righe, key=lambda r: r['spi_min'])[5]
print(f"\ninverni senza settimane rosse: {sum(r['rosse'] == 0 for r in righe)} su 10; "
      f"margine da {min(r['margine'] for r in righe):.1%} a {max(r['margine'] for r in righe):.1%} (mediana {statistics.median(r['margine'] for r in righe):.1%})")
print(f"seme centrale (sesto SPI minimo): {centrale['seme']}  ·  SEME_PRINCIPALE nel generatore: {G.SEME_PRINCIPALE}",
      'ok' if centrale['seme'] == G.SEME_PRINCIPALE else 'DA AGGIORNARE')
