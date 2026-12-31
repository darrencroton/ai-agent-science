# ai-agent-science

Agent skills for writing a scientific paper with AI agents, so that its author can answer for every sentence in it. Parts of the toolkit can also be used on their own: a literature search, the framing of a question, or an independent reading of a document, claim, or result. The toolkit is a set of Markdown instructions (skills) for an agent harness (the software that hosts the agent), three Python scripts, and a LaTeX package.

This toolkit complements [ai-agent-coder](https://github.com/darrencroton/ai-agent-coder), skills for software engineering with AI agents. Each works without the other. The agent that writes a paper here does not run the analysis that the paper reports. A campaign run with ai-agent-coder is one way to do that work, and it returns findings with their evidence.

## The idea

The toolkit implements the framework proposed in *A proposed framework for writing science with AI agents* (D. J. Croton and L. C. P. Croton, in preparation). Its principle is that the author is accountable for every sentence, regardless of how it was written, provided that the author did the work that the paper reports. The author decides the argument, claims, and wording, a drafter writes, and an independent reader checks. No text counts as checked until such a reader has verified it. Six practices carry this out:

- *Context*: the field's norms and, if wanted, the author's voice are written down for the agents.
- *Shape*: length and narrative are planned before the prose.
- *Source*: every verifiable statement is traced to its primary source or marked as a gap.
- *Check*: an independent reader re-opens each source and tests each claim's strength against its evidence.
- *Record*: git and a log of decisions show who did what.
- *Follow*: the text keeps pace as the science changes.

Together they show what is missing, such as a claim with no test or a number that no output produces, and hand it to the author to act on.

A verifiable statement ([core rule 1](skills/_shared/core.md) says which) needs either a trace or a visible gap. A trace is a LaTeX comment beside it that names its source precisely enough to open in one step. A gap says what is still missing; it prints in red in a draft and fails the build in final mode.

```latex
% src: notes/run-log.md "converged after 200 iterations"
The fit converged after 200 iterations.

The residual is below the noise \gap{number}{command that would measure the residual}.
```

## The skills

| Skill | What it does | Practices | Used alone? |
|---|---|---|---|
| `paper` | Writes a paper in its own git workspace, from the first questions to the reply to the journal's referee, beside science that may still be developing. It calls the other three. | All six | It makes its own workspace |
| `literature` | Answers five questions through ADS/SciX: has this been done; what is the closest prior work and what did it leave open; what supports or contradicts a claim; what values can be compared, under which conventions; and where a dataset or tool came from. It keeps notes that quote what was read, and exports BibTeX from an authority, never composed. | Context, Source | Yes |
| `readers` | Four briefs for independent readers, each run in a fresh context: the checker (does each sentence say what its source says), the challenger (does a claim as worded follow from its evidence), the referee (what would a journal object to), and the stylist (does the text communicate to its reader). | Check, Shape | Yes, on any document, claim, or result |
| `frame` | Turns an idea into a question that could be answered: the claim as one testable sentence, its evidence and what is missing, what the literature says, two or three framings, the test that would settle it, and questions for its owner. | Follow | Yes, with no workspace |

Every agent first reads `skills/_shared/core.md`, the seven rules that apply in any task, in a paper or outside one: trace or gap; references are exported, never composed; the writer does not check itself; a claim is worded no stronger than its test; the author owns the argument and their prose; read, do not run; and shorter, never by silent omission.

## Requirements

You need an agent harness that reads `SKILL.md` skills and a workspace's `AGENTS.md`, works with files and commands, and can give a second, fresh context the role of an independent reader (a subagent, or a second session you open yourself). It has been used in Claude Code, with readers also run in Codex CLI. You also need Python 3.8 or newer and git. Writing a paper needs a LaTeX distribution with `latexmk` and the `xcolor`, `marginnote`, `graphicx`, and `natbib` packages; the procedures also call `curl`, `latexpand`, `latexdiff`, and Ghostscript.

## Installation

1. Clone this repository somewhere permanent, and work from that directory, the *installation root*: `git clone https://github.com/darrencroton/ai-agent-science.git && cd ai-agent-science`.
2. Link, do not copy, each of `skills/paper`, `skills/literature`, `skills/readers`, and `skills/frame` into your harness's skills directory (for Claude Code, `mkdir -p ~/.claude/skills`, then `ln -s "$PWD/skills/paper" ~/.claude/skills/paper`, and so on). The skills read each other's files, `skills/_shared/`, and `tools/` from the installation root, so a copied skill does not work, and `skills/_shared/` needs no link.
3. For literature searches, give `tools/ads.py` an ADS/SciX token: in the macOS Keychain under the service `nasa-ads-api-token`, in `$ADS_API_TOKEN`, or in `~/.ads/dev_key`. `$ADS_DEV_KEY` and `$SCIX_API_TOKEN` are also read, and `$SCI_PAPER_ADS_BASE` points the script at another host serving the same API.
4. Open your harness in the repository that holds your analysis and ask the agent to start a paper, for example: "Start a paper with the paper skill. The analysis is in this repository; two of the three results are final." The agent follows `skills/paper/start.md`: it makes the workspace from `skeleton/paper-workspace/`, links or copies the sources in, and asks why the work was done before it proposes any claim.

## Your own voice

The toolkit can write in your voice, learnt from papers you wrote yourself. It keeps a general style sheet for you in `voices/`, which git ignores, and offers it each time you start a paper; the preferences you confirm as general are added to it. To make one now: "Build my general style sheet with `skills/paper/techniques/style-sheet.md`, from these papers: ...". [`voices/README.md`](voices/README.md) says what it holds and how to back it up.

## Which file to read

| To | Read |
|---|---|
| Start or continue a paper | `skills/paper/SKILL.md`. A session in an existing workspace reads its `AGENTS.md`, then `paper/STATE.md`. |
| Take in a new or changed result | `skills/paper/evidence.md` |
| Apply any reader's points, including a co-author's or a journal's referee's | `skills/paper/revise.md` |
| Ask the literature a question, or export a reference | `skills/literature/SKILL.md` |
| Frame an idea that has no paper yet | `skills/frame/SKILL.md` |
| Commission an independent reader | `skills/readers/SKILL.md`, then the brief |
| See the forms a trace and a gap take, and the files a workspace keeps | `skills/paper/workspace.md` |

## Using one part alone

A reader, a literature question, or a framing takes its inputs from whoever commissions it, such as a person or an agent running an investigation, in plain words. Outside a paper, the commissioner's brief stands in for the workspace: it says what may be cited and at which version, where the output goes, and who decides. Three examples:

- **Frame an idea.** "Frame this with the frame skill: satellites in our model quench too early. The runs are in `results/` at commit `a1b2c3d`: read them, run nothing. Give me the claim as one sentence, its evidence, what the literature has done, two framings, and the test that would answer it. Reply here."
- **Challenge a claim.** "Use `skills/readers/challenger.md` on these two claims as worded: C1 ..., C2 .... Each rests on `findings/ledger.md` and `findings/receipts/` at commit `a1b2c3d`. Report to `reviews/challenge-1.md`, 600 words."
- **Referee a result.** "Use `skills/readers/referee.md` as the specialist for MNRAS on the result in `findings/result.md` at commit `a1b2c3d`, which states the comparison, methods, controls, evidence, and limits. There is no venue or field file: say which judgements that left out. Return the report whole."

Each brief opens with what it must be given.

## The scripts

They use only the Python standard library. Each one's `--help` is its full specification.

- `tools/ads.py` searches ADS/SciX and writes BibTeX as ADS returns it. It needs an [ADS/SciX API token](https://ui.adsabs.harvard.edu/user/settings/token).
- `tools/published.py` finds what an arXiv preprint became (a journal, a conference's proceedings, or a workshop) where ADS still lists it as a preprint, and prints the published record's BibTeX. It refuses a record whose title or first author's surname differs from the preprint's.
- `tools/traces.py` lists the traces and gaps in a manuscript and checks the form of each trace: that its source exists at the recorded version and may be cited. It looks for each quoted phrase in the sources it can read, and reports the traces a change removed, the files changed since their last check, and the traces whose sources a new version changed. It lists every trace with its sentence for the author's reading, and draws a random sample with which to test a reader's check. It does not judge whether a source supports its sentence; that is the reader's job.
- `skeleton/paper-workspace/manuscript/scipaper.sty` provides the gap, and the journal-name macros (`\mnras`, `\apj`, ...) that ADS records use, for a class that does not define them.

## Scope and limits

- **The mechanical checks are narrow.** The author and the readers judge whether a sentence needs a trace, whether its source supports it, and whether a claim is stronger than its evidence. [`docs/VISION.md`](docs/VISION.md) sets out what is guaranteed mechanically, what is left to judgement, and what is not claimed.
- **LaTeX and git.** A trace is a LaTeX comment and the record is a git history. Word, Overleaf, and reference managers are not supported.
- **Astronomy first for literature search.** ADS/SciX also holds arXiv and much of physics. A reference from elsewhere is exported by its DOI or arXiv identifier, where an export is available.
- **It does not make the science right,** and it does not defend against an author who fabricates a coherent record. It makes careless work visible.
- **The readers are only as good as their models.** Where possible, run at least one reader on a different provider's model, or ask a colleague. The author reads the whole paper and opens every source before it is submitted.
- **Material may pass through a model provider.** Whether that is acceptable for unpublished data or a manuscript under review is the author's decision, within the journal's rules.
- **It is in development.** It is being used to write papers, and none has yet been published.

## Developing the toolkit

Edit and commit in a separate clone, and bring the installed copy forward with `git pull --ff-only`. Do not edit the installed copy, except for the sheets in `voices/`, which git ignores. The scripts' tests run from the repository root with `python3 -m unittest discover -s tools -p 'test_*.py'`. Why the toolkit exists and the principles that govern its design are in [`docs/VISION.md`](docs/VISION.md); what waits, and what was decided against, is in [`docs/BACKLOG.md`](docs/BACKLOG.md).

## Citing

Please cite the archived release, [doi:10.5281/zenodo.24649390](https://doi.org/10.5281/zenodo.24649390). This DOI covers every version and leads to the latest.

## Licence

MIT
