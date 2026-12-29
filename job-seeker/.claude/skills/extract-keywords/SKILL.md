---
name: extract-keywords
description: Extract years of experience, titles, tools and soft skills from a role's CV and job descriptions into keywords.json. Run only when a CV or JD is new or changed.
---

Read the role's CV and every JD. Write `keywords.json`:

```json
{
  "sources": [{"title": "cv.pdf", "id": "...", "modifiedTime": "..."}],
  "cv":  {"years": 3, "titles": [], "tools": [], "soft_skills": []},
  "jds": [{"file": "jd_role1_acme", "years": 2, "titles": [], "tools": [], "soft_skills": []}]
}
```

- `sources`: copy `files.json` as is.
- `tools`: programming languages, AI tools, API platforms, databases, products.
- Use one English name per item, the same in CV and JDs ("PostgreSQL", not "postgres"). Translate Hebrew.
- `years`: a number, or null if not stated. For the CV, total relevant years from its dates.
- List only what the text says. Never add a skill the CV doesn't show.
- No names, contact details or employers.
