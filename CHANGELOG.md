# Changelog

## 1.2.0 (December 2026)

- Aims for the closest honest fit to the job, not the fewest changes. Rewords whole bullets when that fits more of the job's terms.
- Asks about each Missing item. If you say you did it, it writes a line in the job's words, using only what you told it, places it in the right role or in Skills, and asks you to approve it.
- The match score goes up for confirmed lines you approve.
- Missing lines say when your CV has something close that can't be relabelled (a diploma is not a degree).
- The PDF and Word scripts can now add a new line. In a PDF, text below moves down to make room.

## 1.1.0 (December 2026)

- Returns the tailored CV as a file in its original format and design. PDF in, PDF out. Word in, PDF out (and the .docx).
- Keeps the original file name.
- New short report: match score (before → after), changes, up to 3 checks, up to 5 missing terms.
- Words that could change your role ("hiring" to "closing") go to Check, never straight into the CV.
- Never offers to add new facts. Gaps are listed for you to add yourself.
- Smallest possible edits: swaps words, not whole sentences.
- New scripts: scripts/edit_pdf.py and scripts/edit_docx.py.

## 1.0.0 (December 2026)

- First release.
- Rewords CV terms to match the job description, with a change table for approval.
- "Needs your call" list for changes that could stretch a claim.
- Gap list for job terms the CV doesn't cover.
- Banned-words list.
- Paste-in prompt version.
