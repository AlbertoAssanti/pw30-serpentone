"""Calendario lavorativo del cantiere: festività e chiusura natalizia (non sono sospensioni).
Usato dal generatore dello scenario e dal controllo dei rapportini mancanti."""
import datetime as dt

FESTIVI = {dt.date(2026, 12, 8), dt.date(2026, 12, 25), dt.date(2026, 12, 26), dt.date(2027, 1, 1), dt.date(2027, 1, 6),
           dt.date(2027, 3, 29), dt.date(2027, 4, 25), dt.date(2027, 5, 1), dt.date(2027, 6, 2), dt.date(2027, 8, 15)}
CHIUSURA = (dt.date(2026, 12, 24), dt.date(2027, 1, 6))                    # ferie natalizie


def lavorativo(g):
    """Giorno feriale, non festivo, fuori dalla chiusura natalizia."""
    return g.weekday() < 5 and g not in FESTIVI and not (CHIUSURA[0] <= g <= CHIUSURA[1])
