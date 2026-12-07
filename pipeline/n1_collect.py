"""Stage 1: list candidate articles for a journal, with their reuse licence.

Source A (offline): PMC-ids.csv.gz, the full PMCID <-> DOI <-> journal map from the PMC FTP
service. Filtering it needs no API calls at all.
Source B (one small request per article): <bucket>/metadata/<PMCID>.<v>.json, which carries the
title, the DOI and PMC's own `license_code`.

Output: CACHE/work/papers_<key>.jsonl  (one row per article, licence included)
Usage: python n1_collect.py natcommun --from-year 2020 [--limit N]
"""
import argparse, concurrent.futures as cf, csv, gzip, json, random, sys
import requests
from common import BUCKET, CACHE, JOURNALS, UA, polite_get, short_license, write_jsonl

IDS = CACHE / "raw" / "PMC-ids.csv.gz"


def select(journal, from_year):
    """Rows of PMC-ids.csv.gz for one journal. The file is ~250 MB gzipped; one streaming pass."""
    out = []
    with gzip.open(IDS, "rt", newline="") as f:
        for r in csv.DictReader(f):
            if r["Journal Title"] != journal or r["Release Date"] != "live" or not r["PMCID"]:
                continue
            try:
                year = int(r["Year"])
            except ValueError:
                continue
            if year < from_year:
                continue
            out.append({"pmcid": r["PMCID"], "doi": r["DOI"] or None, "year": year,
                        "volume": r["Volume"] or None, "journal": journal})
    return out


def fetch_meta(session, pmcid):
    """The bucket keys articles as PMC<id>.<version>; version 1 covers all but a few revisions."""
    for v in (1, 2, 3):
        r = polite_get(session, f"{BUCKET}/metadata/{pmcid}.{v}.json", tries=3)
        if r is None or r.status_code != 200:
            if v == 1:
                return None
            break
        last = (v, r.json())
    return last


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("key", choices=sorted(JOURNALS))
    ap.add_argument("--from-year", type=int, default=2020)
    ap.add_argument("--limit", type=int, help="sample this many at random (for pilots)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=12)
    a = ap.parse_args()

    if not IDS.exists():
        sys.exit(f"missing {IDS}: curl -o {IDS} https://ftp.ncbi.nlm.nih.gov/pub/pmc/PMC-ids.csv.gz")
    cands = select(JOURNALS[a.key], a.from_year)
    print(f"{len(cands)} {JOURNALS[a.key]} articles in PMC from {a.from_year}", flush=True)
    if a.limit and len(cands) > a.limit:
        random.Random(a.seed).shuffle(cands)
        cands = cands[:a.limit]
        print(f"sampled {len(cands)} (seed {a.seed})", flush=True)

    session = requests.Session(); session.headers["User-Agent"] = UA
    rows, misses = [], 0
    with cf.ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(fetch_meta, session, c["pmcid"]): c for c in cands}
        for i, fu in enumerate(cf.as_completed(futs), 1):
            c, got = futs[fu], fu.result()
            if not got:
                misses += 1; continue
            v, m = got
            if m.get("is_retracted") or not m.get("is_pmc_openaccess") or m.get("is_manuscript"):
                continue
            rows.append({**c, "version": v, "title": m.get("title"), "pmid": m.get("pmid"),
                         "citation": m.get("citation"), "doi": m.get("doi") or c["doi"],
                         "license_raw": m.get("license_code"), "license": short_license(m.get("license_code")),
                         "media": [u.split("/")[-1].split("?")[0] for u in m.get("media_urls") or []]})
            if i % 500 == 0:
                print(f"  {i}/{len(cands)}", flush=True)
    rows.sort(key=lambda r: (-r["year"], r["pmcid"]))
    write_jsonl(CACHE / "work" / f"papers_{a.key}.jsonl", rows)
    from collections import Counter
    print(f"kept {len(rows)}  (not in the OA bucket: {misses})")
    for k, n in Counter(r["license"] for r in rows).most_common():
        print(f"  {k:12s} {n:6d}  {n / len(rows):5.1%}")


if __name__ == "__main__":
    main()
