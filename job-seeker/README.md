# job-seeker

A daily multi-agent job search. A lead agent starts one search agent per role per board (JobNet, AllJobs), scores each job against that role's CV and emails you the new matches.

```
lead-agent ─ extract-keywords (only when a CV or JD changes)
  ├─ role × jobnet-agent  ─ ats-match
  ├─ role × alljobs-agent ─ ats-match
  └─ merge → email + Drive matches/<date>.md, seen_jobs.json
```

## Setup

In the Google Drive folder `job-seeker`, add to each `roles/<role>/`:

- one CV, named `cv...` (PDF or DOCX)
- one or more job descriptions, named `jd_<role>_<company>`

`keywords.json` is created by the first run. Connect Gmail and Google Drive.

Name each role folder after the role, such as `ai_automation`.

**Keep real CVs out of git.** `roles/role1` and `roles/role2` here are fictional examples of the layout. `.gitignore` excludes every other file under `roles/`.

## Run

On your computer, from this folder:

```bash
claude --agent lead-agent
```

As a daily cloud scheduled task (this repo, Gmail and Drive connectors), with the prompt:

> Work in `job-seeker/`. Read `.claude/agents/lead-agent.md` and follow it as the lead agent. Email the results to my own Gmail address.

## Limits

- Both boards are searched with web search, so very new ads can be missing and old ones can appear.
- AllJobs blocks automated visitors, so its jobs are scored from search text only and marked as partial.
- Jobs that state no tools are not scored.

## Test

```bash
python3 -m unittest discover -s tests
```
