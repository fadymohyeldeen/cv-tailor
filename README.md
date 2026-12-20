# CV Tailor

A free Claude skill that tailors your CV to a job description. It only rewords. It never adds skills, numbers or experience. You get your CV back as a PDF, in your own design and with the same file name.

![Before and after: same facts, the job's words](assets/readme-before-after.png)

Your CV says "React". The job says "React.js". The skill changes it to "React.js". That's it.

## What you get

```
Match score: 21% → 71%
(job terms found in your CV, before → after)

Changes (8)      a short before/after table
Check (1)        swaps that could change your claim, only if you say yes
Missing (3)      what the job wants that your CV doesn't say

Reply: approve all, or numbers (1, 3, 9).
```

After you approve, it edits your original file and sends it back.

## What it never does

- Never adds a skill, tool, duty or result you didn't already list.
- Never changes numbers, dates, job titles, your headline, company names or degrees.
- Never makes your role bigger. "Helped build" stays "helped build".
- Never removes anything, and never renames your file.
- Never uses padding words like "leverage", "spearheaded" or "results-driven".

Full example: [examples/example-output.md](examples/example-output.md)

## File formats

| Your CV | You get back | How close |
|---|---|---|
| Word (.docx) | PDF and .docx | Exact design |
| PDF | PDF | Close. If your PDF is missing a letter in its font, or the new words don't fit a line, the skill tells you. Send the Word version for an exact match. |
| Pasted text | Text | n/a |

Canva or Google Docs CV? Download it as Word (.docx) first for the best result.

## Install (Claude, free plan works)

1. Download `cv-tailor.zip` from [Releases](../../releases/latest). Don't unzip it.
2. In Claude, go to **Settings > Capabilities**. If you see **Code execution and file creation** or **Create and edit files**, turn it on. If you see neither, skip this step.
3. Upload the zip:
   - If your sidebar or Settings shows **Plugins**: go to **Plugins > Add > Upload plugin**.
   - If you see **Customize** instead: go to **Customize > Skills**, click **+**, then **Create skill > Upload a skill**.
4. Make sure the skill is switched on.

## Use

Start a new chat, attach your CV and paste the job description, and type:

> Tailor my CV to this job description.

## No skills? Use the prompt

Copy everything in [prompt.md](prompt.md) into any AI chat, then paste your CV and the job description. Same rules, no install. The prompt gives text back, not a file.

## What's in this repo

```
cv-tailor/
  SKILL.md                  the skill
  references/
    banned-words.md         words the skill won't add
  scripts/
    edit_pdf.py             edits a PDF CV in place
    edit_docx.py            edits a Word CV in place
examples/                   sample CV, job description and output
prompt.md                   paste-in version
```

## Good to know

- Free plan usage limits apply. Making the PDF uses more of your limit than a text reply.
- The match score counts the job's key terms your CV uses. It is not an ATS score.
- It's a wording tool. It won't fix a CV that doesn't fit the job.
- Read every line before you send. You're the one applying.

## Feedback

Spotted a word that should be banned, or a change that went too far? Open an issue.

## License

MIT. Free to use, share and change.

Made by Fady Mohy El-Deen, Technical Recruitment Specialist.
