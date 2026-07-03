# Resume Builder

This project turns your main resume and cover letter files into
ready-to-use PDFs — either your normal versions, or ones changed slightly
to match a specific job, plus a report showing how well you match that
job. Every PDF looks the same (same fonts, spacing, one page) no matter
what content goes in, because they're all built from the same design.

## How it works

```
data/master.yaml         →  your real resume content, written once, always true
data/cover_letter.yaml   →  your real cover letter content, same idea
        │
        ├─ turns into  →  generated/master/<name>_resume_master.pdf
        │              →  generated/master/<name>_cover_letter_master.pdf
        │
        └─ for each job you give it:
              generated/<job_name>/
                ├── jd.txt                     the job description you gave it
                ├── data.yaml                  a copy of your resume, changed a bit for this job
                ├── cover_letter.yaml          a copy of your cover letter, changed to match
                ├── <name>_resume_<job_name>.pdf
                ├── <name>_cover_letter_<job_name>.pdf
                └── report.md                  how well you match, and what's missing
```

`data/master.yaml` and `data/cover_letter.yaml` never get changed
automatically — only you (or by directly asking for a change) update your
real content.

## What's in this folder

```
data/master.yaml                  your real resume content
data/master.example.yaml          a filled-in example, showing what the file should look like
data/cover_letter.yaml            your real cover letter content
data/cover_letter.example.yaml    a filled-in example, showing what the file should look like
data/profile.yaml                  facts about you (citizenship, clearance, degree, pay expectations,
                                    what roles you want) — used to skip jobs you're not eligible for
data/profile.example.yaml         a filled-in example, showing what the file should look like
src/template/                      the design (fonts, spacing, layout) every resume/cover letter is built from
src/scripts/render.py              turns a resume file into a PDF
src/scripts/render_cover_letter.py   turns a cover letter file into a PDF
src/scripts/new_job.py             sets up a new folder for a job you want to apply to
jds/                                put job description .txt files here
generated/                          every PDF/report this project makes, one folder per job
CLAUDE.md                           the detailed rules an AI assistant follows when changing things for a job
```

If this is your first time setting this up, copy the example files and
fill them in with your own information:

```bash
cp data/master.example.yaml data/master.yaml
cp data/cover_letter.example.yaml data/cover_letter.yaml
cp data/profile.example.yaml data/profile.yaml
```

Then open all three and replace the example content with your real resume,
cover letter, and facts.

## Setup

**Mac / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Windows (Command Prompt):**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt
```

PDF-making also needs a few extra pieces installed once, separately from
Python:

- **Mac:** `brew install pango cairo gdk-pixbuf`
- **Linux:** install `pango`, `cairo`, and `gdk-pixbuf` through your package
  manager (e.g. `apt install libpango-1.0-0 libcairo2 libgdk-pixbuf2.0-0`
  on Ubuntu/Debian)
- **Windows:** install the GTK3 runtime. Search "WeasyPrint Windows
  installation" for the current official installer, since the exact link
  changes between versions — follow their instructions once, then the
  Python steps above work the same as on Mac/Linux.

## Add your job descriptions

Drop all the jobs you want to apply to as `.txt` files into the `jds/`
folder — one plain text file per job, just paste the job description in.
No special format needed.

## How to use it

This project is meant to be used by just asking an AI assistant (like
Claude Code, with this folder open) to do things — it reads `CLAUDE.md` for
the exact rules to follow. Short things you can say:

| Say this | What happens |
|---|---|
| "Render my base resume" | Turns `data/master.yaml` into `generated/master/<name>_resume_master.pdf`. |
| "Add \<X\> to the \<role\> bullet in master.yaml, then rerender" | Changes your real resume content and makes a new PDF. |
| "Set up a job folder for \<Company\_Role\> from jds/jd.txt" | Makes a `generated/Company_Role/` folder with the job description and copies of your resume and cover letter ready to change. |
| "Tailor the resume and cover letter for \<Company\_Role\>" | Changes that job's copy of both as little as possible to match the job, then shows you what changed before doing anything else. |
| "Looks good, render it" | Turns the approved changes into PDFs (resume and cover letter). |
| "Process the JDs" / "run the pipeline" | Runs the full process below on every job description in `jds/` that hasn't been done yet. |

The `<name>` at the start of every PDF's filename comes from
`data/profile.yaml` (`candidate.nickname`), so it stays correct even if you
change it later.

## Going through many jobs at once

Put several job description `.txt` files in `jds/` and ask an AI assistant
to "process the JDs" or "run the pipeline." For each job, in order, it will:

1. Check `data/profile.yaml` for anything that would rule you out
   (citizenship, clearance, degree needed) and stop before doing any other
   work if you don't qualify.
2. Ask you questions only when it's genuinely unsure about something in the
   job description.
3. Change a copy of your resume and cover letter as little as possible —
   just enough to match the job better — without ever adding a skill or
   achievement you don't actually have.
4. Make sure the resume still fits on one page by trimming content, never
   by shrinking the text or margins (the cover letter aims for one page too,
   but isn't held to quite as strict a rule).
5. Show you what it changed in both documents and wait for you to approve
   it before making any PDFs.
6. Make the PDFs and write a report — whether you qualify, how your skills
   match the job, what you should learn to do better in an interview, and
   an overall opinion on how strong a match this job is.

The full rules for each step are in `CLAUDE.md`.

## Keeping your profile up to date

`data/profile.yaml` holds facts about you — your eligibility, the roles you
want, and your pay expectations. Edit it yourself, or ask an assistant to
update it for you. It's checked every time a resume is made (for the
filename) and every time a job is checked (to see if you qualify), so keep
it current.
