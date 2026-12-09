"""Unit tests for published.py, limited to failures that are silent: a result that
looks right and is not, with nothing to say so.

  * `export` prints a published record for a different paper (a merged or
    mistaken record upstream), which would go into refs.bib unremarked;
  * `export` takes an HTML page answered with 200 for BibTeX;
  * `check` counts a rejected submission, or arXiv's own mirror (CoRR), as a
    publication, or a workshop as a journal or conference;
  * `check --bib` skips an entry because a DOI export starts with a space.

The far end is replaced by canned answers to the tool's two request functions,
so nothing here touches the network. Run from the repository root:

    python3 -m unittest discover -s tools -p 'test_*.py'
"""

import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import published

ATOM = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
<entry><id>http://arxiv.org/abs/2506.07962v1</id><title>Correlated Errors in
  Large Language Models</title><author><name>Elliot Kim</name></author>
<arxiv:comment>Accepted to ICML 2025</arxiv:comment></entry></feed>"""

PMLR = "https://proceedings.mlr.press/v267/kim25e.html"


def far_end(openalex=None, openreview=None, pages=None):
    """Canned `_get` and `_json`: arXiv answers ATOM, the rest as given."""
    pages = pages or {}

    def get(url, accept=None):
        if url.startswith(published.ARXIV_API):
            return ATOM
        return pages[url]

    def as_json(url):
        if url.startswith("https://api.openalex.org/"):
            return {"locations": openalex or []}
        return {"notes": openreview or []}

    return mock.patch.multiple(published, _get=get, _json=as_json, time=mock.Mock())


def location(url, kind="conference", version="publishedVersion"):
    return {"version": version, "landing_page_url": url, "source": {"type": kind, "display_name": "ICML"}}


def note(venue, venueid, title="Correlated Errors in Large Language Models", author="Elliot Kim"):
    return {"id": "x", "forum": "x", "content": {
        "venue": {"value": venue}, "venueid": {"value": venueid},
        "title": {"value": title}, "authors": {"value": [author]},
        "_bibtex": {"value": f"@inproceedings{{x, title={{{title}}}, author={{{author}}}}}"}}}


def run_export(arxiv_id="2506.07962"):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = published.main(["export", arxiv_id])
    return code, out.getvalue(), err.getvalue()


class Export(unittest.TestCase):
    def test_matching_record_is_printed_as_served(self):
        bib = "@InProceedings{pmlr-v267-kim25e,\n  booktitle = {Proceedings of ICML},\n  title = {Correlated Errors in Large Language Models},\n  author = {Kim, Elliot and Garg, Avi}\n}\n"
        page = '<code class="citecode" id="bibtex">' + bib.replace("{", "&#123;").replace("}", "&#125;") + "</code>"
        with far_end(openalex=[location(PMLR)], pages={PMLR: page}):
            code, out, _ = run_export()
        self.assertEqual((code, out), (0, bib))

    def test_a_different_paper_is_refused(self):
        bib = "@InProceedings{other, title = {Something Else Entirely}, author = {Kim, Elliot}}"
        page = '<code id="bibtex">' + bib + "</code>"
        with far_end(openalex=[location(PMLR)], pages={PMLR: page}):
            code, out, err = run_export()
        self.assertEqual((code, out), (3, ""))
        self.assertIn("differs", err)

    def test_a_different_first_author_is_refused(self):
        bib = "@InProceedings{other, title = {Correlated Errors in Large Language Models}, author = {Garg, Avi and Kim, Elliot}}"
        with far_end(openalex=[location(PMLR)], pages={PMLR: '<code id="bibtex">' + bib + "</code>"}):
            code, out, _ = run_export()
        self.assertEqual((code, out), (3, ""))

    def test_an_html_answer_is_not_bibtex(self):
        doi = "https://doi.org/10.1234/x"
        with far_end(openalex=[location(doi)], pages={"https://doi.org/10.1234/x": "<!DOCTYPE html><title>Error</title>"}):
            code, out, _ = run_export()
        self.assertEqual((code, out), (3, ""))


class Choice(unittest.TestCase):
    def test_the_conference_record_is_preferred_to_a_workshop_one(self):
        notes = [note("Instruction Workshop @ NeurIPS 2023", "NeurIPS.cc/2023/Workshop/Instruction"), note("ICML 2025 poster", "ICML.cc/2025/Conference")]
        notes[0]["content"]["_bibtex"]["value"] = notes[0]["content"]["_bibtex"]["value"].replace("{x,", "{workshop,")
        with far_end(openreview=notes):
            code, out, _ = run_export()
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("@inproceedings{x,"))

    def test_a_failed_source_leaves_the_status_unknown(self):
        def refuse(url):
            raise published.ToolError(f"{url}: HTTP 429")
        with far_end(), mock.patch.object(published, "_json", refuse):
            (result,) = published.check(["2506.07962"])
            code, out, _ = run_export()
        self.assertEqual((result["status"], code, out), ("unknown", 2, ""))


class Check(unittest.TestCase):
    def status(self, **kw):
        with far_end(**kw):
            (result,) = published.check(["2506.07962"])
        return result["status"]

    def test_rejected_submission_and_corr_are_not_publications(self):
        notes = [note("Submitted to ICLR 2025", "ICLR.cc/2025/Conference/Rejected_Submission"), note("CoRR 2025", "dblp.org/journals/CORR/2025")]
        self.assertEqual(self.status(openreview=notes), "lead")  # the comment still says ICML

    def test_a_repository_copy_is_not_a_publication(self):
        self.assertEqual(self.status(openalex=[location("https://hal.science/x", kind="repository")]), "lead")

    def test_workshop_only_is_not_published(self):
        self.assertEqual(self.status(openreview=[note("Instruction Workshop @ NeurIPS 2023", "NeurIPS.cc/2023/Workshop/Instruction")]), "workshop")

    def test_a_same_titled_note_by_someone_else_is_ignored(self):
        self.assertEqual(self.status(openreview=[note("ICML 2025 poster", "ICML.cc/2025/Conference", author="Ada Lovelace")]), "lead")


class Bib(unittest.TestCase):
    def test_an_entry_after_a_space_prefixed_doi_export_is_found(self):
        text = " @article{Doi_2024, title={A}, journal={J}}\n@ARTICLE{2024arXiv240401268L,\n  journal = {arXiv e-prints},\n  eprint = {2404.01268},\n}\n"
        with tempfile.NamedTemporaryFile("w", suffix=".bib", delete=False) as handle:
            handle.write(text)
        self.addCleanup(os.unlink, handle.name)
        self.assertEqual(published._from_bib(handle.name), {"2404.01268": "2024arXiv240401268L"})


if __name__ == "__main__":
    unittest.main()
