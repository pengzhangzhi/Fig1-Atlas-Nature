"""Shared paths and helpers for the Nature-family build pipeline.

Unlike the arXiv pipeline there is no title matching and no PDF cropping: the PMC Open Access
Subset on AWS (s3://pmc-oa-opendata, no credentials) serves, per article, a JATS XML file with
every figure caption, each figure as its own image file, the publisher PDF, and a JSON metadata
record carrying the reuse licence.
"""
import json, os, re, time, unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("FIG1N_CACHE", "/work/zp70/fig1-nature-cache"))
UA = "Fig1-Atlas-Nature/0.1 (research dataset builder)"
BUCKET = "https://pmc-oa-opendata.s3.amazonaws.com"
for d in ["raw", "work", "figs", "xml", "meta", "pdf"]:
    (CACHE / d).mkdir(parents=True, exist_ok=True)

# Journals we build from, by the abbreviation PMC-ids.csv uses. Fully-OA ones only: the hybrid
# titles (Nature, Nature Methods, ...) are ~70-80% subscription, so PMC holds too thin a slice.
JOURNALS = {
    "natcommun": "Nat Commun",
    "scirep": "Sci Rep",
    "commsbio": "Commun Biol",
    "natnpjsysbio": "NPJ Syst Biol Appl",
    "natnpjdigmed": "NPJ Digit Med",
}


def read_jsonl(p):
    p = Path(p)
    if not p.exists():
        return []
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(p, rows):
    tmp = Path(str(p) + ".tmp")
    with open(tmp, "w") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, p)


def polite_get(session, url, tries=5, delay=2.0, **kw):
    for i in range(tries):
        try:
            r = session.get(url, timeout=180, **kw)
        except Exception:
            time.sleep(delay * (i + 1)); continue
        if r.status_code == 200:
            return r
        if r.status_code in (429, 503):
            time.sleep(int(r.headers.get("Retry-After", 5 * (i + 1)))); continue
        if r.status_code in (401, 403, 404, 410):
            return r
        time.sleep(delay * (i + 1))
    return None


def short_license(s):
    """'CC BY-NC-ND' -> 'cc-by-nc-nd'; 'CC0' -> 'cc0'; anything else -> 'none'/'other'."""
    l = " ".join((s or "").split()).upper()
    if not l or l.startswith("NO-CC") or l == "NONE":
        return "none"
    if l in ("CC0", "CC 0"):
        return "cc0"
    m = re.match(r"^CC\s+(BY(?:-(?:NC|SA|ND))*)$", l)
    return "cc-" + m.group(1).lower() if m else "other"


_CAP_PREFIX = re.compile(r"^\s*(?:Fig(?:ure)?\.?)\s*\d+\s*[:.|\-–—]?\s*", re.I)


def strip_fig_prefix(c):
    return _CAP_PREFIX.sub("", " ".join((c or "").split()), count=1)


def norm_title(t):
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t.lower()).split())


_TEX_BLOCK = re.compile(r"\\documentclass.*?\\begin\{document\}(?:.*?)\\end\{document\}", re.S)
_TEX_CMD = re.compile(r"\\[a-zA-Z]+\s*(?:\[[^\]]*\])?(?:\{[^{}]*\})*")


def clean_jats(s):
    """PMC inlines a whole LaTeX preamble for every inline equation and then repeats the rendered
    glyphs immediately after it, e.g.

        bonds {\\documentclass[12pt]{minimal} ... \\begin{document}$${k}_{b}$$\\end{document}kb and

    Drop the source and keep the rendered glyphs that follow it, which are the readable form the
    publisher itself produced. This is the only change made to the authors' own words.
    """
    if not s or "\\documentclass" not in s:
        return s
    s = _TEX_BLOCK.sub(" ", s)
    s = _TEX_CMD.sub(" ", s)                 # any stray commands left behind
    for ch in ("$$", "{", "}"):
        s = s.replace(ch, " ")
    return " ".join(s.split())
