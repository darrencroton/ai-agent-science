#!/usr/bin/env python3
"""Find the published version of an arXiv preprint, and export its BibTeX.
Python standard library only.

    check <arxiv-id> [...]       what each preprint became, with the evidence
    check --bib refs.bib         the same, for every arXiv-only entry in a .bib
    export <arxiv-id>            BibTeX of the published version, as its source gives it

ADS marks a preprint refereed only when the journal is one it indexes, so a
paper published at a computing conference (ICML, NeurIPS, ICLR, COLM) stays an
e-print there. `check` asks three other sources, none of which needs a key:

    arXiv     the authors' comment ("Accepted to ICML 2025"), journal-ref, DOI
    OpenAlex  a location of the work that is a published version outside a repository
    OpenReview  a note with the same title and first author at a venue, not a
              rejected or withdrawn submission

and prints, per preprint, JSON with a status: `published` (a candidate record
was found), `workshop` (only a workshop record: often non-archival, so the
preprint may stay the reference), `lead` (the authors say it was accepted or published, but no record
was found: check by hand, for instance the authors' own pages, and again later)
or `preprint`. A source that fails (a rate limit, a challenge page) is named in
`errors` and not asked again in that run, and a paper it left undecided is
`unknown`: nothing is guessed in its place; run it again later. An id arXiv
does not hold is `missing`.

`export` takes the best candidate (a DOI, then a proceedings site, then
OpenReview) and prints its BibTeX as that source serves it (a final newline added where it lacks one, as ads.py does): DOI content
negotiation, the `.bib` file of a NeurIPS-style proceedings site, the BibTeX
block of a PMLR page (HTML entities decoded), or OpenReview's `_bibtex`. It
refuses a record whose title or first author's surname differs from the
preprint's, so a wrong paper cannot reach refs.bib quietly. Core rule 2 (skills/_shared/core.md):
the entry is never rekeyed or edited. The published text may differ from the
preprint: re-read every location the paper cites before switching the entry.

Exit codes: 0 fine, 2 a request or the arguments failed, 3 `export` found no
published version it could export, or the record did not match.
"""

import argparse
import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

AGENT = "ai-agent-science-published/1.0"
TIMEOUT = 30
PAUSE = 1.0  # seconds between requests: OpenReview rate-limits a fast run of a whole .bib
ARXIV_API = "https://export.arxiv.org/api/query"
OPENALEX = "https://api.openalex.org/works/doi:10.48550/arxiv.{}"
OPENREVIEW = "https://api2.openreview.net/notes/search"
ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
ARXIV_ID = re.compile(r"^(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?$")

# Words in an arXiv comment that say the paper went somewhere. An acceptance
# word always counts; a venue named with a year ("ICLR 2024"), which is how
# authors often say it, counts unless the comment says it was only submitted.
ACCEPTED = re.compile(r"accepted|to appear|\bpublished|camera[- ]ready", re.IGNORECASE)
VENUE = re.compile(
    r"proceedings|\b(?:ICML|NeurIPS|NIPS|ICLR|COLM|ACL|EMNLP|NAACL|EACL|AAAI|IJCAI|CVPR|ICCV|ECCV|KDD|"
    r"SIGIR|WWW|CHI|AISTATS|UAI|TMLR|JMLR)\b",
    re.IGNORECASE,
)
PENDING = re.compile(r"submitted|under review|unpublished", re.IGNORECASE)
# "CoRR" is DBLP's mirror of arXiv, which OpenReview imports: the preprint itself.
NOT_PUBLISHED = re.compile(r"reject|withdrawn|submitted|submission|under review|desk|^CoRR\b", re.IGNORECASE)
PROCEEDINGS = re.compile(
    r"(https://(?:proceedings\.neurips\.cc|papers\.nips\.cc|proceedings\.iclr\.cc)/paper_files/paper/\d{4})"
    r"/hash/([0-9a-f]+)-Abstract[^/]*\.html$"
)
WORKSHOP = re.compile(r"workshop|@", re.IGNORECASE)


class ToolError(Exception):
    """Anything that should reach the user as a message rather than a traceback."""

    code = None  # the HTTP status, where the far end answered with one


# --------------------------------------------------------------------------
# requests


def _get(url, accept=None):
    """GET a URL; return the text. A non-2xx answer or a network failure raises."""
    headers = {"User-Agent": AGENT}
    if accept:
        headers["Accept"] = accept
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            if resp.status != 200:  # OpenReview-style challenges answer 202
                raise ToolError(f"{url}: HTTP {resp.status}")
            return resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        error = ToolError(f"{url}: HTTP {err.code}")
        error.code = err.code
        raise error from None
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise ToolError(f"{url}: {getattr(err, 'reason', err)}") from None


def _json(url):
    text = _get(url, accept="application/json")
    try:
        return json.loads(text)
    except ValueError:
        raise ToolError(f"{url}: the answer is not JSON (a challenge page?)") from None


# --------------------------------------------------------------------------
# matching


def _norm(text):
    """Lower case, accents and markup gone, letters and digits only."""
    text = unicodedata.normalize("NFKD", text or "")
    text = re.sub(r"\\[a-zA-Z]+|[{}$]", "", text)
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _surname(name):
    """A surname from 'Kim, Elliot', 'Elliot Kim' or 'E. Kim'."""
    name = (name or "").strip()
    if "," in name:
        return _norm(name.split(",")[0])
    parts = name.split()
    return _norm(parts[-1]) if parts else ""


def _same(paper, title, first_author):
    same_title = _norm(title) and _norm(title) == _norm(paper["title"])
    return bool(same_title and paper["surname"] and _surname(first_author) == paper["surname"])


# --------------------------------------------------------------------------
# sources


def _arxiv(ids):
    """The preprints' own metadata, in one request."""
    url = ARXIV_API + "?" + urllib.parse.urlencode({"id_list": ",".join(ids), "max_results": len(ids)})
    try:
        root = ET.fromstring(_get(url))
    except ET.ParseError:
        raise ToolError(f"{url}: the answer is not Atom XML") from None
    found = {}
    for entry in root.findall("a:entry", ATOM):
        link = entry.findtext("a:id", "", ATOM).rsplit("/abs/", 1)[-1]
        bare, version = re.match(r"(.+?)(v\d+)?$", link).groups()
        title = entry.findtext("a:title", "", ATOM)
        if not title or title == "Error":
            continue
        author = entry.find("a:author/a:name", ATOM)
        found[bare] = {
            "arxiv": bare,
            "version": version,
            "title": " ".join(title.split()),
            "first_author": author.text if author is not None else "",
            "comment": " ".join((entry.findtext("arxiv:comment", "", ATOM)).split()),
            "journal_ref": entry.findtext("arxiv:journal_ref", "", ATOM),
            "doi": entry.findtext("arxiv:doi", "", ATOM),
        }
    return found


def _openalex(paper):
    try:
        work = _json(OPENALEX.format(paper["arxiv"]) + "?select=locations")
    except ToolError as err:
        if err.code == 404:  # OpenAlex does not hold this preprint: no answer, not a failure
            return []
        raise
    out = []
    for loc in work.get("locations") or []:
        source = loc.get("source") or {}
        if loc.get("version") == "publishedVersion" and source.get("type") not in (None, "repository") and loc.get("landing_page_url"):
            out.append({"source": "openalex", "venue": source.get("display_name"), "url": loc.get("landing_page_url")})
    return out


def _bare(field):
    """OpenReview's newer notes wrap each field as {"value": ...}; older ones do not."""
    return field.get("value") if isinstance(field, dict) else field


def _openreview(paper):
    data = _json(OPENREVIEW + "?" + urllib.parse.urlencode({"term": paper["title"], "limit": 10}))
    out = []
    for note in data.get("notes") or []:
        content = note.get("content") or {}
        venue, venueid = _bare(content.get("venue")) or "", _bare(content.get("venueid")) or ""
        authors = _bare(content.get("authors")) or [""]
        if not isinstance(venue, str) or not isinstance(authors, list):
            continue
        if not venue or NOT_PUBLISHED.search(f"{venue} {venueid}"):
            continue
        title = _bare(content.get("title"))
        first = authors[0].get("fullname") if isinstance(authors[0], dict) else authors[0]
        if not isinstance(title, str) or not isinstance(first, str):
            continue
        if not _same(paper, title, first):
            continue
        out.append({
            "source": "openreview",
            "venue": venue,
            "url": f"https://openreview.net/forum?id={note.get('forum') or note.get('id')}",
            "workshop": bool(WORKSHOP.search(f"{venue} {venueid}")),
            "bibtex": _bare(content.get("_bibtex")),
        })
    return out


def check(ids):
    """One record per id: the preprint, the candidates, a status, and any errors."""
    papers = _arxiv(ids)
    down = {}  # a source that failed is not asked again in this run
    results = []
    for arxiv_id in ids:
        paper = papers.get(arxiv_id)
        if paper is None:
            results.append({"arxiv": arxiv_id, "status": "missing", "candidates": [], "errors": []})
            continue
        paper["surname"] = _surname(paper["first_author"])
        candidates, errors = [], []
        for name, ask in (("openalex", _openalex), ("openreview", _openreview)):
            if name in down:
                errors.append(f"{name}: not asked ({down[name]})")
                continue
            try:
                candidates += ask(paper)
            except ToolError as err:
                down[name] = "failed earlier in this run"
                errors.append(f"{name}: {err}")
            time.sleep(PAUSE)
        comment = paper["comment"]
        said = (
            paper["journal_ref"] or paper["doi"] or ACCEPTED.search(comment)
            or (VENUE.search(comment) and not PENDING.search(comment))
        )
        if any(not c.get("workshop") for c in candidates):
            status = "published"
        elif errors:  # a source did not answer: what it holds is not known
            status = "unknown"
        else:
            status = "workshop" if candidates else ("lead" if said else "preprint")
        results.append({**paper, "status": status, "candidates": candidates, "errors": errors})
    return results


# --------------------------------------------------------------------------
# export


def _bibtex_from(candidate):
    """The candidate's BibTeX as its source serves it, or None where there is no route."""
    url = candidate.get("url") or ""
    if candidate.get("bibtex"):
        return candidate["bibtex"]
    doi = re.match(r"https?://(?:dx\.)?doi\.org/(10\..+)$", url)
    if doi:
        return _get("https://doi.org/" + doi.group(1), accept="application/x-bibtex")
    proceedings = PROCEEDINGS.match(url)
    if proceedings:  # NeurIPS and ICLR proceedings share this layout
        return _get(f"{proceedings.group(1)}/file/{proceedings.group(2)}-Bibtex.bib")
    if re.match(r"https?://proceedings\.mlr\.press/", url):
        block = re.search(r'<code[^>]*id="bibtex"[^>]*>(.*?)</code>', _get(url), re.DOTALL)
        return html.unescape(block.group(1)) if block else None
    return None


def _field(bibtex, name):
    """A loose read of one field, enough to compare a title or an author."""
    match = re.search(r"(?<![a-z])" + name + r"\s*=\s*[{\"]((?:[^{}]|\{[^{}]*\})*)[}\"]", bibtex, re.IGNORECASE)
    return match.group(1) if match else ""


def _preference(candidate):
    """A DOI first, then a proceedings site, then OpenReview."""
    if "doi.org/" in (candidate.get("url") or ""):
        return 0
    return 2 if candidate["source"] == "openreview" else 1


def export(arxiv_id):
    """The published record's BibTeX, checked against the preprint."""
    (result,) = check([arxiv_id])
    if result["status"] == "unknown" and result.get("errors"):
        raise ToolError(f"{arxiv_id}: a source failed, so nothing is known: " + "; ".join(result["errors"]))
    if result["status"] not in ("published", "workshop"):
        raise LookupError(f"{arxiv_id}: no published version found (status {result['status']})")
    refused = []
    for candidate in sorted(result["candidates"], key=lambda c: (bool(c.get("workshop")), _preference(c))):
        try:
            bibtex = _bibtex_from(candidate)
        except ToolError as err:
            refused.append(str(err))
            continue
        if not bibtex or not bibtex.lstrip().startswith("@"):
            refused.append(f"{candidate.get('url')}: no BibTeX there")
            continue
        authors = re.split(r"\s+and\s+", _field(bibtex, "author"))
        if not _same(result, _field(bibtex, "title"), authors[0]):
            refused.append(f"{candidate.get('url')}: title or first author differs from the preprint's")
            continue
        if candidate.get("workshop"):
            print(f"published.py: {arxiv_id}: a workshop record, often non-archival: the author's call", file=sys.stderr)
        return bibtex if bibtex.endswith("\n") else bibtex + "\n"
    raise LookupError(f"{arxiv_id}: nothing exportable; " + "; ".join(refused))


# --------------------------------------------------------------------------
# command line


def _from_bib(path):
    """{arXiv id: key} for entries that are preprints only (no journal, or 'arXiv e-prints')."""
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    ids = {}
    for entry in re.split(r"\n\s*(?=@)", text):  # a DOI export may start with a space
        eprint = re.search(r"\beprint\s*=\s*[{\"]([^}\"]+)", entry, re.IGNORECASE)
        journal = re.search(r"\b(?:journal|booktitle)\s*=\s*[{\"]+([^}\"]+)", entry, re.IGNORECASE)
        key = re.match(r"\s*@\w+\s*\{\s*([^,\s]+)", entry)
        arxiv = eprint and ARXIV_ID.match(eprint.group(1).strip())  # not a bioRxiv or other eprint
        if arxiv and key and (not journal or "arxiv" in journal.group(1).lower()):
            ids[eprint.group(1).strip()] = key.group(1)
    return ids


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    chk = sub.add_parser("check", help="what each preprint became")
    chk.add_argument("ids", nargs="*", help="arXiv ids")
    chk.add_argument("--bib", help="a .bib file: check its arXiv-only entries")
    exp = sub.add_parser("export", help="BibTeX of the published version")
    exp.add_argument("id", help="an arXiv id")
    args = parser.parse_args(argv)

    try:
        if args.command == "check":
            keys = _from_bib(args.bib) if args.bib else {}
            ids = list(args.ids) + list(keys)
            bad = [i for i in ids if not ARXIV_ID.match(i)]
            if not ids or bad:
                raise ToolError("give arXiv ids (2404.13076) or --bib with arXiv entries" + (f"; not ids: {bad}" if bad else ""))
            ids = list(dict.fromkeys(re.sub(r"v\d+$", "", i) for i in ids))
            keys = {re.sub(r"v\d+$", "", k): v for k, v in keys.items()}
            results = check(ids)
            for result in results:  # the .bib key, so the entry to replace is named
                if result["arxiv"] in keys:
                    result["key"] = keys[result["arxiv"]]
            print(json.dumps(results, indent=1, ensure_ascii=False))
            return 0
        if not ARXIV_ID.match(args.id):
            raise ToolError(f"not an arXiv id: {args.id}")
        sys.stdout.write(export(re.sub(r"v\d+$", "", args.id)))
        return 0
    except (ToolError, OSError) as err:
        print(f"published.py: {err}", file=sys.stderr)
        return 2
    except LookupError as err:
        print(f"published.py: {err}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    sys.exit(main())
