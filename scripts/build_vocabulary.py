"""Build data/vocabulary.json from the team skill spec + O*NET 30.0 + ESCO.

Downloads (once, cached in data/sources/):
  O*NET 30.0 Technology Skills and Occupation Data (CC BY 4.0, onetcenter.org)
  ESCO skill labels via the public ESCO API (ec.europa.eu/esco/api)
Run:  python scripts/build_vocabulary.py
"""
import csv, json, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from skill_spec import SKILLS, ESCO_TITLES, OCCUPATIONS  # noqa: E402

SRC = ROOT / "data" / "sources"
ONET = "https://www.onetcenter.org/dl_files/database/db_30_0_text/"
ESCO_API = "https://ec.europa.eu/esco/api/"
MAX_ALIAS_WORDS = 4
# ESCO labels judged too broad or misleading during manual review (they would match unrelated text)
ESCO_REJECT = {"ml", "it", "data", "use of data", "analogic transmission digital transmission"}


def fetch(url, dest):
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(urllib.request.urlopen(url, timeout=60).read())
    return dest


def esco_json(path, params, cache):
    f = SRC / "esco" / cache
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        url = ESCO_API + path + "?" + urllib.parse.urlencode(params)
        f.write_text(urllib.request.urlopen(url, timeout=60).read().decode())
    return json.loads(f.read_text())


def main():
    tech = fetch(ONET + "Technology%20Skills.txt", SRC / "onet_30_0_Technology_Skills.txt")
    occ_f = fetch(ONET + "Occupation%20Data.txt", SRC / "onet_30_0_Occupation_Data.txt")
    rows = list(csv.DictReader(open(tech, encoding="utf-8"), delimiter="\t"))
    occ = {r["O*NET-SOC Code"]: r["Title"] for r in csv.DictReader(open(occ_f, encoding="utf-8"), delimiter="\t")}
    examples = {r["Example"] for r in rows}
    hot = {}
    for r in rows:
        if r["Hot Technology"] == "Y":
            hot.setdefault(r["Example"], set()).add(r["O*NET-SOC Code"])
    target_codes = {c for codes in OCCUPATIONS.values() for c in codes}

    vocab, report = {}, []
    for key, s in SKILLS.items():
        missing = [e for e in s["onet"] if e not in examples]
        if missing:
            raise SystemExit(f"{key}: O*NET example not found: {missing}")
        aliases = list(dict.fromkeys(s["aliases"] + [e for e in s["onet"] if e.lower() != s["label"].lower()]))
        hot_in = sorted({occ[c] for e in s["onet"] for c in hot.get(e, ()) if c in target_codes})
        hot_by_domain = {d: sorted({occ[c] for e in s["onet"] for c in hot.get(e, ()) if c in codes})
                         for d, codes in OCCUPATIONS.items()}
        hot_by_domain = {d: v for d, v in hot_by_domain.items() if v}
        esco_info = None
        if key in ESCO_TITLES:
            title = ESCO_TITLES[key]
            res = esco_json("search", {"text": title, "type": "skill", "language": "en", "limit": 10},
                            f"search_{key.replace(' ', '_').replace('/', '_').replace('&', 'and')}.json")
            hits = [h for h in res["_embedded"]["results"] if h["title"].lower() == title.lower()]
            if not hits:
                raise SystemExit(f"ESCO title not found: {title}")
            uri = hits[0]["uri"]
            det = esco_json("resource/skill", {"uri": uri, "language": "en"},
                            f"skill_{key.replace(' ', '_').replace('/', '_').replace('&', 'and')}.json")
            alts = [a for a in det.get("alternativeLabel", {}).get("en", [])]
            labels = [det["preferredLabel"]["en"]] + alts
            added = []
            for a in labels:
                al = a.strip()
                if len(al.split()) <= MAX_ALIAS_WORDS and al.lower() not in ESCO_REJECT \
                        and al.lower() != s["label"].lower() and al.lower() not in {x.lower() for x in aliases}:
                    aliases.append(al)
                    added.append(al)
            esco_info = {"uri": uri, "title": det["preferredLabel"]["en"], "aliases_added": added}
        vocab[key] = {
            "label": s["label"],
            "aliases": aliases,
            "case_sensitive": bool(s.get("case")),
            "case_sensitive_aliases": s.get("case_aliases", []),
            "onet_examples": s["onet"],
            "onet_hot_technology_in": hot_in,
            "onet_hot_technology_by_domain": hot_by_domain,
            "esco": esco_info,
            "source": "O*NET 30.0" if s["onet"] else ("ESCO + team" if esco_info else "team-curated"),
        }
        report.append((key, len(aliases), "onet" if s["onet"] else "", "esco" if esco_info else ""))

    (ROOT / "data" / "vocabulary.json").write_text(json.dumps(vocab, indent=1))
    n_onet = sum(1 for v in vocab.values() if v["onet_examples"])
    n_esco = sum(1 for v in vocab.values() if v["esco"])
    print(f"{len(vocab)} skills | {n_onet} grounded in O*NET examples | {n_esco} enriched from ESCO | "
          f"{sum(len(v['aliases']) for v in vocab.values())} aliases")


if __name__ == "__main__":
    main()
