"""Stücke aus tools/offiziell_abholen.js (window.__zpChunk(n)) wieder zu einer JSON-Datei zusammensetzen.

Aufruf:  python tools/offiziell_zusammensetzen.py ausgabe.json stueck0.txt stueck1.txt …
Ein Stück darf der rohe Text „ZPCHUNKn:…“ sein oder die gespeicherte Antwort des Browser-Werkzeugs (JSON-Liste mit "text").
"""
import json, re, sys

def raw_chunk(path):
    t = open(path, encoding="utf-8").read()
    if t.lstrip().startswith("["):  # gespeicherte Werkzeug-Antwort
        t = json.loads(t)[0]["text"]
        i = t.rfind("\n\n(captured")
        t = t[:i].strip() if i > 0 else t.strip()
        if t.startswith('"'):
            t = json.loads(t)
    m = re.match(r"ZPCHUNK(\d+):", t)
    if not m:
        raise SystemExit(f"{path}: kein ZPCHUNK-Stück")
    return int(m.group(1)), t[m.end():]

parts = sorted(raw_chunk(p) for p in sys.argv[2:])
if [n for n, _ in parts] != list(range(len(parts))):
    raise SystemExit("Stücke fehlen: " + str([n for n, _ in parts]))
data = json.loads("".join(t for _, t in parts))
json.dump(data, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{len(data.get('animals', {}))} Tierarten, Stand {data.get('stand')}, Update-Hinweise: {len(data.get('updates', []))}")
