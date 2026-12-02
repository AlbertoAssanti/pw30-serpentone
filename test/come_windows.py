"""PW 30 – Test di portabilità: esegue un altro test facendo comportare i file di database come su Windows.
Su Windows un file aperto da una connessione SQLite non si può cancellare (PermissionError, WinError 32); su altri
sistemi sì. Questo script riproduce la regola di Windows su qualunque sistema, così un errore di questo tipo emerge
anche dove Windows non c'è.
Uso:  python test/come_windows.py test/test_api.py   (oppure con gli altri due test)"""
import os, sys, sqlite3, weakref, runpy, pathlib
aperte = []                                  # (percorso assoluto, riferimento debole alla connessione, stato)
_connect = sqlite3.connect
class Conn(sqlite3.Connection):
    def close(self):
        self._chiusa = True
        super().close()
def connect(db, *a, **k):
    k.setdefault('factory', Conn)
    c = _connect(db, *a, **k)
    c._chiusa = False
    if str(db) != ':memory:':
        aperte.append((os.path.abspath(str(db)), weakref.ref(c)))
    return c
sqlite3.connect = connect
def occupato(p):
    p = os.path.abspath(str(p))
    for q, r in aperte:
        c = r()
        if q == p and c is not None and not c._chiusa:
            return True
    return False
def protetto(orig):
    def f(p, *a, **k):
        if occupato(p):
            raise PermissionError(32, "[WinError 32] Impossibile accedere al file. Il file è utilizzato da un altro processo", str(p))
        return orig(p, *a, **k)
    return f
os.remove = protetto(os.remove); os.unlink = protetto(os.unlink)
_pu = pathlib.Path.unlink
def punlink(self, missing_ok=False):
    if occupato(self):
        raise PermissionError(32, "[WinError 32] file in uso", str(self))
    return _pu(self, missing_ok=missing_ok)
pathlib.Path.unlink = punlink
script = sys.argv[1]; sys.argv = sys.argv[1:]
runpy.run_path(script, run_name='__main__')
