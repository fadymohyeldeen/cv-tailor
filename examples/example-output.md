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

**Missing (3): have you done any of these?**

10. Agile/Scrum team experience
11. Gathering requirements with clients
12. Next.js (nice to have)

Reply: approve all, or numbers (1, 3, 9). For Missing, say which you've done, and where.

---

The user replies: "approve all. 10: yes, at Nilecode we ran 2-week sprints. 11 and 12: no."

> Match score: 21% → 79%
>
> **Add (1), you confirmed**
>
> | # | Where | New line |
> |---|---|---|
> | 13 | Intern, after bullet 5 | Worked in an Agile team with 2-week sprints. |
>
> Reply: approve all, or numbers.

After "approve all", the skill edits the original file, keeps its name and design, and replies:

> Done: Sara_Hassan_CV.pdf. Match score 21% → 79%.
> 8 reworded, 1 added that you confirmed. Read it before you send it.

How the score was counted: 14 key terms in the job post. Found before: TypeScript, reusable components, unit tests with Jest (3 of 14). Found after: those plus React.js, JavaScript, Figma designs, responsive web pages, clients, PostgreSQL, Node.js (10 of 14). Not counted: CI/CD (Check), Agile/Scrum, gathering requirements, Next.js. After the user confirmed Agile/Scrum and approved the line: 11 of 14 (79%).

Note what stayed the same: "Front-End" in the job title, "reusable UI components", "mockups" in the summary, and every number, date and name.
