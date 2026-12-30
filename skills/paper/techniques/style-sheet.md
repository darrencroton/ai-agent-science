# The style sheet

How to build `paper/style.md`, the paper's style sheet, from the author's past writing. Read it once per paper, before the first section is drafted, if the author wants the paper to sound like their own work. Not wanting it is a decision; a paper with no sheet is drafted in plain register. **Outside a paper**, give it samples of the author's writing and a place for the sheet; it returns the same sheet, for any document written in their voice. Read the samples given where the text below names the notebook, and skip what concerns a journal.

A sheet is at most about 2,400 words (`wc -w`), some four pages, because every drafter must read it whole. Voice is carried by examples, not adjectives: "formal but direct" gives a drafter nothing to act on.

## Choosing the papers

Start from the author's general sheet, `<install>/voices/<first>-<last>.md`, where there is one (*The author's general sheet*): it already holds the voice, and what is left is this paper's venue, terms and notation. Otherwise consult the sheets of their earlier papers, where there are any. Carry forward the preferences the author explicitly confirmed as general, and offer those that recur for confirmation. Leave behind the rules of a venue, a subject or a co-author. Where co-authors differ, the author settles whose voice leads on this paper.

**Voice is learnt only from prose the author wrote.** A text an agent drafted or revised gives terms and notation, not voice, except for passages the author rewrote or names as a model. Record who wrote each sample.

Ask the author for the papers, or whether the agent should choose. Where the author has them, use them from wherever they are kept. Where the agent chooses, search by first author or ORCID with the `literature` skill and **write the criteria into the sheet's header**:

- prefer single-author and few-author papers, the genre being written, recent work and well-cited work;
- exclude theses and large-collaboration papers: not every first-author paper is the author's prose;
- **prefer preprints to the journal versions.** Copy-editing changes spelling and punctuation, so the author's own habits survive only in the preprint. Record which version of each was read.

Fetch what is not on hand into `paper/lit/pdf/` (gitignored), named by key, so that each can be fetched again from the sheet's list. Read each in full.

## What to record

Set the rules in the order a stylist reads (the whole paper, its sections, its paragraphs, its sentences, then terms and notation), each stated once.

**Every rule on the sheet carries its own example** (spelling, notation and a list of the paper's own terms, symbols or macros excepted): a verbatim quotation of one to three sentences from the author's papers, with its source key and location (section, figure or equation), that shows the rule at work, so that a drafter imitates it rather than interprets a description. A rule's example may be a pointer into an exemplar paragraph. Where the corpus has no example of a rule the author wants (a rule against a habit, say), the rule carries a before-and-after from the paper's own draft or, before there is one, written for the sheet, labelled as such; a draft is never a source. Whenever the sheet is built or rewritten, a reader that did not choose its quotations checks each against the text, verbatim and at its location. Where the author's own style notes exist (testimony, in `notes/`) they override anything inferred.

- **Register:** person (we, I, passive), contractions, how technical, how a result is first stated.
- **Spelling and number conventions:** the venue's (`paper/venue.md`); where it states none or none is chosen, the author's stated choice, else their observed habit.
- **Tense,** by section role.
- **Sentence and paragraph habits:** typical length; whether a paragraph opens with its claim or builds up to it; where a caveat sits relative to the claim it qualifies; how confidently a result is stated.
- **How the author moves between ideas:** how a paper and a section open, how the prose turns from one idea to the next, how a section and the paper close. The stylist reads for this.
- **Notation rules:** symbols, units, scaling conventions, macros, how a quantity is named at first use.
- **Defined terms:** each term the paper uses, and the one place it is defined.
- **To avoid:** the habits of an agent's default prose that the author does not use, and the author's own stated dislikes.
- **Exemplar paragraphs, verbatim,** each with its source key and location, one per kind of paragraph the paper needs (an opening results paragraph, a methods paragraph with its cuts, a discussion paragraph with a caveat, say). Pick for what a drafter can imitate.

Where the sources disagree (two papers differ in register, a note contradicts what the papers do), say so and put the disagreements to the author in one message, each with a recommendation, then settle the sheet. The sheet is rewritten whole when its sources change.

## The author's edits

What the author changes in the manuscript is the most direct evidence of their voice, and outranks the papers the sheet was built from. Once the author's edits are committed, the session reads them against the sheet. An edit that shows a preference becomes a rule, or amends one, with its before and after as the example, marked on the sheet as the author's own, which overrides the rest. Until the author confirms it, for this paper or for all of theirs (*The author's general sheet*), such a rule is marked provisional and shown to them with the edit it comes from. A rule an edit contradicts is changed or removed, the newer winning; where the intent is unclear, the author is asked, with the two examples side by side. A habit the author has corrected is not written again. The sheet keeps rules, not a log of edits (git holds the edits), so that it stays within its length and is read whole. After each update, count it, merge rules that overlap, and leave a correction that belongs to one passage in the review record; a preference the author has stated stays, even if stated once. A word absent from the corpus is not evidence of a dislike: a *To avoid* entry inferred from absence says so, and the author's own use of the word removes it.

## The author's general sheet

An author usually wants the same voice in every paper, so what is general is kept once, in `<install>/voices/<first>-<last>.md`. Git ignores it there, and nothing from it goes into the toolkit's tracked files. It has the form of a paper's sheet without any paper's venue, terms, notation or subject, and is at most about 1,800 words, which leaves room for those in the paper's copy.

- **Making it.** When a paper's sheet is settled, or an author confirms a preference as general, and they have no general sheet, offer to keep one. Write it from prose they wrote and preferences they confirmed as general. One given for a single paper goes under a heading of its own, *To confirm for other papers*.
- **Using it.** Copy what applies into `paper/style.md`, with its quotations and sources, and add what is this paper's own. The paper's copy is the authority there and is complete without the general one, which co-authors and readers may not have. Ask the author about the preferences still to confirm.
- **Keeping it.** When an author confirms a preference as general, write it in this paper's sheet and in that author's general one, and tell them. Other papers already begun change only if the author asks.
- **Co-authors** have a sheet each. The one whose voice leads gives the paper its sheet; another's is used only with their agreement.

## Testing it

Where the voice is uncertain, offer the author a representative paragraph or section early, and use their corrections to revise the rules or examples where needed. A passage the author rewrites for its voice during revision is the same signal (*The author's edits*).
