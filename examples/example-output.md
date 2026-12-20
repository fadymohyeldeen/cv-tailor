# Example output

What the skill sends for [sample-cv.md](sample-cv.md) and [sample-job-description.md](sample-job-description.md), before it changes anything.

---

Match score: 21% → 71%
(job terms found in your CV, before → after)

**Changes (8)**

| # | Section | Before | After |
|---|---|---|---|
| 1 | Summary | React and JS | React.js and JavaScript |
| 2 | Intern, bullet 1 | in React | in React.js |
| 3 | Intern, bullet 4 | Figma mockups into responsive pages | Figma designs into responsive web pages |
| 4 | Freelance, bullet 1 | customers | clients |
| 5 | Freelance, bullet 1 | React and Node | React.js and Node.js |
| 6 | Freelance, bullet 2 | Postgres database | PostgreSQL database |
| 7 | Projects | Built with React | Built with React.js |
| 8 | Skills | React, JS, Node, Postgres | React.js, JavaScript, Node.js, PostgreSQL |

**Check (1)**

9. "GitHub Actions" → "GitHub Actions (CI/CD)"? Only if it ran a CI/CD pipeline.

**Missing (3)**

1. Agile/Scrum team experience
2. Gathering requirements with clients
3. Next.js (nice to have)

Reply: approve all, or numbers (1, 3, 9). Check items go in only if you name them.

---

After "approve all", the skill edits the original file, keeps its name and design, and replies:

> Done: Sara_Hassan_CV.pdf (8 of 8 changes).
> Only wording changed. Read it before you send it.

How the score was counted: 14 key terms in the job post. Found before: TypeScript, reusable components, unit tests with Jest (3 of 14). Found after: those plus React.js, JavaScript, Figma designs, responsive web pages, clients, PostgreSQL, Node.js (10 of 14). Not counted: CI/CD (Check), Agile/Scrum, gathering requirements, Next.js.

Note what stayed the same: "Front-End" in the job title, "reusable UI components", "mockups" in the summary, and every number, date and name.
