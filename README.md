# CV Tailor

A free Claude skill that tailors your CV to a job description. It only rewords. It never adds skills, numbers or experience.

Your CV says "React". The job says "React.js". The skill changes it to "React.js". That's it.

## What it does

- Finds things your CV already says in different words from the job description.
- Rewords only those parts, using the job's words.
- Shows you every change, before and after, and waits for your approval.
- Lists what the job asks for that your CV doesn't cover. It does not add those.
- Asks you when a change might stretch the truth, instead of guessing.

## What it never does

- Never adds a skill, tool, duty or result you didn't already list.
- Never changes numbers, dates, job titles, company names or degrees.
- Never makes your role bigger. "Helped build" stays "helped build".
- Never removes anything.
- Never uses padding words like "leverage", "spearheaded" or "results-driven".

## Example

| # | Before | After | Job description term |
|---|---|---|---|
| 1 | React and JS | React.js and JavaScript | React.js, JavaScript |
| 2 | Postgres database | PostgreSQL database | PostgreSQL |
| 3 | 4 small business customers | 4 small business clients | clients |

**Needs your call:** The job asks for CI/CD. Your CV says GitHub Actions. Confirm it's accurate before the term goes in.

**Gaps (not added):** Next.js, Agile/Scrum.

Full example: [examples/example-output.md](examples/example-output.md)

## Install (Claude, free plan works)

1. Download `cv-tailor.zip` from [Releases](../../releases/latest). Don't unzip it.
2. In Claude, go to **Settings > Capabilities** and turn on **Code execution and file creation** (it may be called **Create and edit files**). Skills need this.
3. Go to **Customize > Skills**, click **+**, then **Create skill > Upload a skill**, and upload the zip.
   If your account shows a **Plugins** page instead, go to **Plugins > Add > Upload plugin** and upload the same zip.
4. Make sure the skill is switched on.

## Use

Start a new chat, attach or paste your CV and the job description, and type:

> Tailor my CV to this job description.

Read the change list, approve what you want, then copy the changes into your own CV file so your design stays the same.

## No skills? Use the prompt

Copy everything in [prompt.md](prompt.md) into any AI chat, then paste your CV and the job description. Same rules, no install.

## What's in this repo

```
cv-tailor/
  SKILL.md                  the skill
  references/
    banned-words.md         words the skill won't add
examples/                   sample CV, job description and output
prompt.md                   paste-in version
```

## Good to know

- Free plan usage limits apply.
- It's a wording tool. It won't fix a CV that doesn't fit the job.
- Read every line before you send. You're the one applying.

## Feedback

Spotted a word that should be banned, or a change that went too far? Open an issue.

## License

MIT. Free to use, share and change.

Made by Fady Mohy El-Deen, Technical Recruitment Specialist.
