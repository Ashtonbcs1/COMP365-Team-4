"""Download the real internship postings listed in data/real/labels.csv and save a dated snapshot.

  python scripts/fetch_real_postings.py            # writes data/real/postings.json

Postings come from the public Greenhouse Job Board API (boards-api.greenhouse.io), which companies use to
publish their open jobs. Postings close over time, so the saved snapshot (not a re-download) is the test set;
re-running only refreshes postings that are still open and keeps the rest.
The HTML ad is converted to plain text, roughly what a student gets when copying the ad from a web page.
"""
import csv, datetime as dt, html, json, re, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LABELS = ROOT / "data/real/labels.csv"
OUT = ROOT / "data/real/postings.json"
API = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{job_id}"


def html_to_text(content):
    t = html.unescape(content)  # Greenhouse returns escaped HTML
    t = re.sub(r"<li[^>]*>", "\n- ", t)
    t = re.sub(r"<(br|/p|/li|/ul|/ol|/h\d|/div)[^>]*>", "\n", t)
    t = html.unescape(re.sub(r"<[^>]+>", "", t)).replace("\xa0", " ")
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in t.splitlines()]
    return "\n".join(ln for ln in lines if ln and ln != "-")


def main():
    old = {p["id"]: p for p in json.loads(OUT.read_text(encoding="utf-8"))} if OUT.exists() else {}
    out = []
    for row in csv.DictReader(open(LABELS, encoding="utf-8")):
        url = API.format(**row)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "internship-match-eval"}),
                                        timeout=30) as r:
                job = json.loads(r.read().decode("utf-8"))
            p = {"id": row["id"], "company": row["company"], "title": job["title"].strip(),
                 "text": html_to_text(job["content"]), "source_url": job.get("absolute_url") or url,
                 "retrieved": dt.date.today().isoformat()}
            print(f"{row['id']} ok   {len(p['text'].split()):5d} words  {p['title']}")
        except Exception as e:  # closed posting: keep the earlier snapshot
            if row["id"] not in old:
                sys.exit(f"{row['id']}: download failed ({e}) and no saved copy exists")
            p = old[row["id"]]
            print(f"{row['id']} kept saved copy from {p['retrieved']} ({e})")
        out.append(p)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=True))
    print(f"wrote {len(out)} postings to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
