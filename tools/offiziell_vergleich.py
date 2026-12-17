"""Abgleich: offizielle Zoopedia (aus tools/offiziell_abholen.js) ↔ unsere Daten (data/*.json aus der Excel).

Aufruf (im Projektordner):  python tools/offiziell_vergleich.py offiziell.json [bericht.md]
Schreibt einen Bericht mit
  • neuen Tierarten (alle Werte in Excel-Schreibweise),
  • geänderten Werten je Tierart (vorher → offiziell),
  • geänderten Farbmorphen und Beziehungen (Zusammenleben),
  • Tierarten, die es offiziell nicht mehr gibt,
  • den offiziellen Update-Hinweisen.
Bewusste Abweichungen aus dem Excel-Blatt „Abweichungen“ (Spalten Tierart | Spalte | Dein Wert | Offizielle Zoopedia | Schlüssel) werden
als „bekannt“ gekennzeichnet und nicht als Änderung gezählt (Schlüssel = Feld aus dem Bericht, z. B. lifecycle.interval oder Farbmorphen).
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import zoopedia_schema as Z  # noqa: E402

TYPES = {"HabitatTerrestrial": "land", "HabitatFlying": "flying", "HabitatAquarium": "aquarium", "Exhibit": "vivarium"}
STATUS = {"ExtinctInTheWild": "ew", "CriticallyEndangered": "cr", "Endangered": "en", "Vulnerable": "vu", "NearThreatened": "nt",
          "LeastConcern": "lc", "Domesticated": "dom", "DataDeficient": "dd", "NotEvaluated": "ne"}
BIOME = {"Rainforest": "tropical", "LakesAndRivers": "lakesRivers", "OpenSea": "openSea"}
CONT = {"Australasia": "oceania"}
ENCL = {"Box": "box", "Cylinder": "cylinder", "BoxLarge": "boxLarge", "CylinderLarge": "cylinderLarge", "BoxLargeAngled": "boxLargeAngled", "Walkthrough": "walkthrough"}
PACK = {"BaseGame": "base", "Deluxe": "deluxe"}
lc = lambda s: s[:1].lower() + s[1:] if s else s


def life(v):
    """Jahre (Zahl) -> wie in der Excel: ab 2 Jahren ganze Jahre, darunter Monate, unter 1 Monat Wochen (jeweils abgerundet),
    unter 1 Woche Tage (gerundet, mindestens 1). Am Datenbestand vom 17.12.2026 geprüft."""
    if v is None:
        return None
    if v >= 2:
        return [int(v), "years"]
    if int(v * 12 + 1e-9) >= 1:
        return [int(v * 12 + 1e-9), "months"]
    if int(v * 52 + 1e-9) >= 1:
        return [int(v * 52 + 1e-9), "weeks"]
    return [max(1, round(v * 365)), "days"]


def convert(o, name_of):
    L, z = o["list"], o.get("zoo") or {}
    zh = z.get("zooHabitat") or {}
    req = zh.get("minimumHabitatRequirements") or {}
    sp, env = req.get("space") or {}, req.get("environment") or {}
    grp, soc = zh.get("preferredGroupRanges") or {}, zh.get("socialInteractions") or {}
    ls = (z.get("lifecycle") or {}).get("social") or {}
    a = {"name": o["name"], "sci": o.get("sci") or None, "dlc": PACK.get(L.get("ContentPack"), L.get("ContentPack")),
         "status": STATUS.get(L.get("ConservationStatus"), L.get("ConservationStatus")),
         "taxonomy": {"class": L.get("Class"), "order": L.get("Order"), "family": L.get("Family"), "genus": L.get("Genus")},
         "types": sorted({TYPES.get(t, t) for t in (L.get("EnclosureTypes") or [])}),
         "roles": sorted({lc(t) for t in ((z.get("summary") or {}).get("releaseTags") or [])}),
         "continents": sorted({CONT.get(c, lc(c)) for c in L.get("Continents") or []}),
         "biomes": sorted({BIOME.get(b, lc(b)) for b in L.get("Biomes") or []}),
         "tempMin": env.get("minTemperature"), "tempMax": env.get("maxTemperature")}
    if "minHumidity" in env:
        a["humidity"] = [env.get("minHumidity"), env.get("maxHumidity")]
    if "salinity" in env:
        a["salinity"] = env["salinity"]
    area1, area2 = {}, {}
    for our, m, per in (("land", "minimumLandSpace", "landSpacePerAdditionalAnimal"), ("water", "minimumAquaticSpace", "aquaticSpacePerAdditionalAnimal"),
                        ("deep", "minimumDeepSwimmingSpace", "deepSwimmingSpacePerAdditionalAnimal"), ("climb", "minimumClimbableSpace", "climbableSpacePerAdditionalAnimal"),
                        ("flight", "minimumFlightSpace", "flightSpacePerAdditionalAnimal")):
        if sp.get(m):
            area1[our], area2[our] = sp[m], sp[m] + (sp.get(per) or 0)
    if sp.get("minimumShelterAreaPerAnimal"):
        area1["shelter"], area2["shelter"] = sp["minimumShelterAreaPerAnimal"], 2 * sp["minimumShelterAreaPerAnimal"]
    if area1:
        a["area1"], a["area2"] = area1, area2
    b = L.get("Barrier") or {}
    if b:
        a["fence"] = {"climbProof": b.get("ClimbProof"), "strength": b.get("Grade") or None, "height": b.get("MinHeight") or None}
        if b.get("AllowWaterBarrier") and b.get("WaterBarrierWidth"):
            a["fence"]["moat"] = {"width": b["WaterBarrierWidth"], "depth": b.get("WaterBarrierDepth") or 0}
    a["social"] = {"min": grp.get("minimumPopulation"), "max": grp.get("maximumPopulation"),
                   "maxMales": grp.get("maximumMalesInMixedGroup"), "maxFemales": grp.get("maximumFemalesInMixedGroup"),
                   "maleOnly": [1, grp["maximumBachelorMale"]] if grp.get("maximumBachelorMale") else None,
                   "femaleOnly": [1, grp["maximumBachelorFemale"]] if grp.get("maximumBachelorFemale") else None}
    if "canGuestsWalkThrough" in soc:
        a["walkthrough"] = soc["canGuestsWalkThrough"]
    a["lifecycle"] = {"maturity": life(ls.get("sexualMaturityAge")), "sterility": life(ls.get("ageOfSexualSterility")),
                      "litter": [ls["minimumLitterSize"], ls["maximumLitterSize"]] if ls.get("maximumLitterSize") else None,
                      "gestation": life(ls.get("gestationIncubationPeriod")), "interval": life(ls.get("interBirthPeriod"))}
    a["enclosures"] = [ENCL.get(e, e) for e in req.get("enclosureTypes") or []]
    a["neutral"] = sorted(name_of(i) for i in zh.get("neutralRelationships") or [])
    a["thriving"] = sorted(name_of(i) for i in zh.get("thrivingRelationships") or [])
    a["morphs"] = [[t, (re.search(r"headshot_([A-Za-z]+)\.", s) or [None, ""])[1], s] for t, s in o.get("morphs") or []]
    return a


def flat(d, p=""):
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            out.update(flat(v, p + k + "."))
        else:
            out[p + k] = v
    return out


def norm(v):
    if isinstance(v, list) and len(v) == 2 and v[0] == v[1] and isinstance(v[0], (int, float)):
        return [v[0], v[1]]
    return v


def main():
    off = json.load(open(sys.argv[1], encoding="utf-8"))
    out_path = sys.argv[2] if len(sys.argv) > 2 else "abgleich_bericht.md"
    ours = Z.load_json("data/tiere.json")["animals"]
    compat = Z.load_json("data/compat.json").get("pairs", [])
    by_name = {a["name"]: a for a in ours}
    oid2name = {k: v["name"] for k, v in off["animals"].items()}
    name_of = lambda i: oid2name.get(i, "?" + i)
    rel = {a["name"]: {"neutral": set(), "thriving": set()} for a in ours}
    id2name = {a["id"]: a["name"] for a in ours}
    for p in compat:
        a_, b_ = id2name.get(p.get("a")), id2name.get(p.get("b"))
        if not a_ or not b_:
            continue
        if p.get("type") == "benefit":
            rel[a_]["thriving"].add(b_)
        else:
            rel[a_]["neutral"].add(b_); rel[b_]["neutral"].add(a_)
    known = set()
    try:
        from openpyxl import load_workbook
        wb = load_workbook(os.path.join(Z.ROOT, "daten", "Zoopedia_PZ2_Daten.xlsx"), read_only=True)
        if "Abweichungen" in wb.sheetnames:
            for r in list(wb["Abweichungen"].iter_rows(values_only=True))[1:]:
                if r and r[0] and len(r) > 4 and r[4]:
                    known.add((str(r[0]).strip(), str(r[4]).strip()))
    except Exception as e:  # noqa: BLE001
        print("Hinweis: Blatt „Abweichungen“ nicht gelesen:", e)
    lines, new, changed, gone, known_hits = [], [], [], [], []
    for iname, o in sorted(off["animals"].items(), key=lambda x: x[1]["name"]):
        c = convert(o, name_of)
        mine = by_name.get(c["name"])
        if not mine:
            new.append((iname, c, o)); continue
        diffs = []
        fo, fm = flat({k: v for k, v in c.items() if k not in ("neutral", "thriving", "morphs", "name")}), flat(mine)
        for k, v in fo.items():
            if k in ("sci",) and not v:
                continue
            mv = fm.get(k)
            if isinstance(v, list) and isinstance(mv, list) and k in ("types", "roles", "continents", "biomes"):
                mv = sorted(mv)
            if v in (None, [], 0) and mv in (None, [], 0, False) and not (v is False or mv is False):
                continue
            if k.startswith("area") and not v and not mv:
                continue
            if norm(v) != norm(mv):
                diffs.append((k, mv, v))
        thr = sorted(set(c["thriving"]))
        neu = sorted(set(c["neutral"]) - set(c["thriving"]))  # wie in der Excel: neutral ohne die „erfolgreichen“
        if thr != sorted(rel[c["name"]]["thriving"]):
            diffs.append(("Zusammenleben (Bonus)", sorted(rel[c["name"]]["thriving"]), thr))
        if neu != sorted(rel[c["name"]]["neutral"] - rel[c["name"]]["thriving"]):
            diffs.append(("Zusammenleben", sorted(rel[c["name"]]["neutral"] - rel[c["name"]]["thriving"]), neu))
        om = [(t, ty) for t, ty, _ in c["morphs"]]
        mm = [(m["text"], (re.search(r"headshot_([A-Za-z]+)\.", m.get("img", "")) or [None, ""])[1]) for m in mine.get("morphs", [])
              if "saisonal" not in m.get("img", "")]
        if om != mm:
            diffs.append(("Farbmorphen", mm, om))
        keep = [d for d in diffs if (c["name"], d[0]) not in known]
        known_hits += [(c["name"], d[0]) for d in diffs if (c["name"], d[0]) in known]
        if keep:
            changed.append((c["name"], keep))
    names_off = {o["name"] for o in off["animals"].values()}
    gone = [a["name"] for a in ours if a["name"] not in names_off]
    w = lines.append
    w(f"# Abgleich mit der offiziellen Zoopedia – Stand {off.get('stand')}\n")
    w("## Offizielle Update-Hinweise\n" + "\n".join(f"- https://www.planetzoogame.com{u}" for u in off.get("updates", [])) + "\n")
    w(f"## Neue Tierarten ({len(new)})\n")
    for iname, c, o in new:
        w(f"### {c['name']} ({iname}) – erschienen {o['list'].get('RevealDate', '')[:10]}, Inhaltspaket {o['list'].get('ContentPack')}\n```json\n{json.dumps(c, ensure_ascii=False, indent=1)}\n```\nBild: {o.get('img')}\n")
    w(f"## Geänderte Tierarten ({len(changed)})\n")
    for n, diffs in changed:
        w(f"### {n}")
        for k, a_, b_ in diffs:
            w(f"- **{k}**: {json.dumps(a_, ensure_ascii=False)} → {json.dumps(b_, ensure_ascii=False)}")
        w("")
    w(f"## Bekannte Abweichungen (Blatt „Abweichungen“, übersprungen: {len(known_hits)})\n" + "\n".join(f"- {n}: {k}" for n, k in known_hits) + "\n")
    w(f"## Offiziell nicht mehr vorhanden ({len(gone)})\n" + "\n".join("- " + g for g in gone) + "\n")
    open(out_path, "w", encoding="utf-8").write("\n".join(lines))
    print(f"{len(new)} neu, {len(changed)} geändert, {len(gone)} nicht mehr offiziell – Bericht: {out_path}")


if __name__ == "__main__":
    main()
