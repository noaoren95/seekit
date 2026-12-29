---
name: ats-match
description: Score job ads against a role's CV keywords, 0-100, and list the missing keywords.
---

For each job, extract its requirements the same way `extract-keywords` does, with the same English names, into:

```json
[{"board": "jobnet", "url": "...", "title": "...", "company": "...", "posted": "YYYY-MM-DD or null",
  "partial": false, "years": 2, "tools": [], "soft_skills": []}]
```

- Use null or [] for anything the ad doesn't state. Don't guess.
- A CV item that clearly covers a requirement counts: write the requirement using the CV's name for it.

The score is computed by `merge.py`, not by you: tools 50, experience 25, title 15, soft skills 10. A category the ad doesn't state is left out and the rest are rescaled. Matches are 70 and above.
