# Resume Builder — JD Batch Pipeline

This project turns a folder of job descriptions into tailored, ATS-friendly
resume PDFs plus a match/gap report for each — with your explicit approval
before anything is rendered. Read this file in full before running the
pipeline described below.

## Project layout

```
data/master.yaml            canonical resume content — never edited by the pipeline
data/master.example.yaml    filled-in example showing the expected structure
data/profile.yaml           your eligibility facts + candidate identity (candidate.nickname drives output filenames)
data/profile.example.yaml   filled-in example showing the expected structure
src/template/                HTML/CSS template that renders any data.yaml into the reference-matching PDF layout
src/scripts/render.py        data.yaml -> PDF, with dynamic <firstname>_resume_*.pdf naming (see below)
src/scripts/new_job.py       scaffolds generated/<slug>/ from master.yaml
jds/                          DROP JD .txt FILES HERE — one job description per file
generated/master/             base resume render (from data/master.yaml, no JD tailoring) — kept separate from data/
generated/<slug>/             per-job output: jd.txt, data.yaml, <firstname>_resume_<slug>.pdf, report.md
```

Output filenames are never hardcoded: `src/scripts/render.py` reads `data/profile.yaml`'s
`candidate.nickname` (falling back to the first token of `candidate.full_name`
if no nickname is set), lowercases it, and prefixes every rendered PDF with
`<firstname>_resume_` (e.g. `kowsyap_resume_master.pdf`,
`kowsyap_resume_Acme_FPGA_Engineer.pdf`). If `candidate.nickname` ever
changes, every future render picks that up automatically — nothing else
needs to be updated.

## Commands reference

### Shell commands (run from the project root, with the venv active)

```bash
source .venv/bin/activate   # Mac/Linux, once per terminal session — needed for weasyprint/jinja2/yaml
```

```powershell
.venv\Scripts\Activate.ps1  # Windows PowerShell
```

All `python src/scripts/...` commands below are identical across Mac, Linux,
and Windows once the venv is active — the scripts use `pathlib` throughout,
so file paths work the same regardless of OS. The one platform-specific
bit is WeasyPrint's system dependencies (Pango/Cairo/GDK-Pixbuf): on macOS,
`src/scripts/render.py` auto-detects Homebrew's lib path at runtime; on Windows,
the GTK3 runtime needs to be installed once beforehand (see `README.md`).

| Command | What it does |
|---|---|
| `python src/scripts/render.py data/master.yaml` | Render your master resume to `generated/master/<firstname>_resume_master.pdf` (base copy, no JD tailoring, auto-created folder). |
| `python src/scripts/render.py generated/<slug>/data.yaml` | Render a tailored job folder's data to `generated/<slug>/<firstname>_resume_<slug>.pdf`. |
| `python src/scripts/render.py data/master.yaml some/explicit/path.pdf` | Explicit output path always overrides the automatic naming — use for one-off previews. |
| `python src/scripts/new_job.py "Company_Role"` | Scaffold `generated/Company_Role/` with a blank `jd.txt` and a copy of `master.yaml`. |
| `python src/scripts/new_job.py "Company_Role" jds/somejd.txt` | Same, but pre-fills `jd.txt` from an existing file. |
| `deactivate` | Leave the venv. |

### Natural-language requests (just ask me — no need to run these yourself)

| What to say | What happens |
|---|---|
| "Add \<X\> to the \<role\> bullet in master.yaml" / any direct edit request | I edit `data/master.yaml` directly. |
| "Rerender" / "regenerate the PDF" | I re-run `src/scripts/render.py` on whichever file we were last working on. |
| "Generate a resume from master" / "render my base resume" | I run `src/scripts/render.py` on `data/master.yaml`, landing in `generated/master/`. |
| "Process the JDs" / "run the pipeline" / "go through jds/" | I run the full per-JD pipeline (eligibility screen → clarify → tailor → approve → render → report) from `CLAUDE.md` on every unprocessed file in `jds/`. |
| "Process just \<jds/somefile.txt\>" | Same pipeline, scoped to one JD. |
| "Redo the tailoring for \<slug\>" | I edit that job's `generated/<slug>/data.yaml` in place and re-render (master.yaml untouched). |
| "Run it unattended" / "skip approval for this batch" | I run the pipeline without pausing for per-JD approval, but I still stop on eligibility hard-blockers and genuinely blocking questions. |
| "Update my profile" (citizenship/clearance/prefs) | I edit `data/profile.yaml` for you instead of you hand-editing YAML. |

## Trigger

Run this pipeline when the user says something like "process the JDs",
"run the pipeline", "go through jds/", or points at a specific JD file/folder.
If they name a single file instead of the whole folder, run the pipeline for
just that one file.

## Per-JD pipeline (run this sequentially, one JD at a time)

Do not batch multiple JDs' approval steps together, and do not move to the
next JD until the current one is fully approved, rendered, and reported —
unless the user explicitly says to run everything unattended.

For each `jds/<file>.txt` that doesn't already have a matching folder under
`generated/`:

### 1. Read the JD and derive a slug

Extract company + role from the JD text (e.g. `Google_FPGA_Engineer`). If it
can't be determined confidently, ask the user in one line rather than
guessing at a slug that will be hard to find later.

### 2. Hard-blocker eligibility screen (do this FIRST, before any tailoring work)

Read `data/profile.yaml` and scan the JD for hard requirements. The authoritative
check is `location.deal_breakers` — if the JD contains a requirement matching
any of those phrases (citizenship, active clearance, clearance eligibility),
**stop and tell the user before doing any further work**: quote the specific
line from the JD, state which deal-breaker it trips, and ask whether to skip
this JD entirely or proceed anyway (some postings overstate requirements —
the user decides, never skip silently).

Also cross-check against the rest of the profile, since some JD phrasing
won't literally match a `deal_breakers` string:
- Visa sponsorship stance in the JD ("no sponsorship available", "must be
  authorized to work without sponsorship") vs. `location.visa_status` /
  `location.citizenship`.
- Minimum completed degree (e.g. "PhD required", "Master's degree required")
  vs. `education.has_phd` / `education.highest_completed_degree` /
  `education.in_progress_degree`.
- Minimum years of experience that clearly exceeds what `data/master.yaml`
  can truthfully support.
- Compensation floor in the JD (if listed) vs. `compensation.minimum` /
  `compensation.target_range` — flag as a caveat (not a blocker) if the JD's
  range is clearly below `compensation.minimum`.
- Location/work-mode requirement (e.g. "onsite only in X") vs.
  `compensation.location_flexibility`.

If any field this check depends on is still a placeholder or empty, flag
that explicitly ("data/profile.yaml doesn't have X filled in, and this JD
requires Y — fill it in or tell me how to proceed") rather than guessing.

If no hard blockers, or the user says to proceed anyway, continue to step 3.

### 3. Clarify ambiguity before editing anything

If the JD is vague about seniority, uses unfamiliar acronyms/tools, or you're
unsure which of two overlapping skill areas to emphasize, ask the user a
short, specific question. Don't ask about things you can reasonably infer
(e.g. don't ask "should I include your FPGA experience for an FPGA role" —
obviously yes). Only ask when a wrong guess would materially change the
tailoring direction.

### 4. Scaffold the job folder

```
python src/scripts/new_job.py "<slug>" jds/<file>.txt
```

This copies `data/master.yaml` into `generated/<slug>/data.yaml` and copies
the JD into `generated/<slug>/jd.txt`. `data/master.yaml` itself is never
touched by this pipeline.

### 5. Tailor `generated/<slug>/data.yaml` — minimal-change principle

The goal is the best truthful ATS match for this JD, not a rewrite. Apply
the smallest set of changes that materially improves keyword/skill
alignment:

**Allowed:**
- Reorder `skills` groups and the items within a group so JD-relevant ones
  lead.
- Reorder `projects` and `experience` bullets so the most relevant ones for
  this JD lead within each entry (never reorder company/experience blocks
  themselves — chronology stays intact).
- Reword a bullet to use the JD's terminology for something you already did
  (e.g. JD says "CI/CD automation", resume says "deployment pipelines" for
  the same work — align the phrasing).
- Adjust `summary` to foreground the subset of the candidate's real
  background that matches this JD.
- Trim a bullet or project that is clearly irrelevant to this JD if space
  is tight — but never delete an entire experience/education entry.
- Add a skill/tool to a bullet's bold emphasis if it's already truthfully
  present elsewhere in `master.yaml` (don't just add emphasis to something
  not actually there).

**Never allowed:**
- Inventing a skill, tool, metric, or achievement not present in
  `master.yaml` in some form.
- Changing dates, titles, companies, degrees, or GPA.
- Claiming years of experience or seniority not supported by the actual
  history.

If a JD requires something genuinely missing from `master.yaml`, do not
paper over it — leave it out and let the report (step 9) surface it as a
gap instead.

### 6. Layout constraints (hard rules — enforce before approval)

**Single page is non-negotiable.** After any tailoring edit, render the
in-progress `data.yaml` to a scratch PDF and check the page count (read the
rendered PDF back and confirm it's one page). If it's more than one page:
- Trim further — cut the least JD-relevant bullet(s) or project(s) first,
  same rule as step 5 (never delete a whole experience/education entry).
- Do **not** fix overflow by shrinking font size, margins, or line-height in
  `src/template/style.css` — those are the fixed visual design and must stay
  identical across every generated resume. Overflow is a content problem,
  solved with content trimming, never a template/styling change.
- Repeat trim → re-render → re-check until it fits on one page. Only then
  proceed to step 7 with a layout that already fits.

**Visual balance.** Don't let trimming leave a section looking stranded or
lopsided — e.g. a Certificates or Publications section with only one short
line dangling alone while other sections are dense. If trimming creates that
kind of imbalance, prefer trimming an extra bullet from a bullet-heavy
Experience entry over leaving a short section looking sparse. All standard
sections (Summary, Experience, Education, Skills, Projects, Publications,
Certificates) stay present unless a section is genuinely empty in
`master.yaml`.

### 7. Get explicit approval before rendering

Show the user a concise before/after summary of the proposed edits (not the
whole file) — e.g. "Reordered Skills to lead with X, Y; reworded bullet 3
under Infosys to say 'CI/CD automation' instead of 'deployment pipelines';
moved Project Z above Project W." Wait for approval. If the user asks for
changes, revise `data.yaml` and show the updated diff again before
proceeding (re-verify the single-page constraint from step 6 again if the
requested changes add content). Do not render until approved.

### 8. Render

```
python src/scripts/render.py generated/<slug>/data.yaml
```

### 9. Generate `generated/<slug>/report.md` — multi-agent, scored

Don't write this report from a single pass. Split it across four
specialist roles, each scoring one dimension independently, then combine
their output. This catches things a single pass tends to blend together or
soften, and gives the user a real number instead of vague prose.

**Roles (spawn as Agent tool calls, general-purpose subagent, each with a
self-contained prompt — they don't see this conversation, so include the
JD text, the tailored `data.yaml`, and relevant `master.yaml`/`profile.yaml`
content directly in each prompt):**

1. **Eligibility Screener** — reads `profile.yaml` and the JD only. Finds
   hard blockers (`deal_breakers` matches, quoted from the JD) and
   borderline items (degree, years of experience, visa stance). Returns an
   **Eligibility Score (0–100)**: 100 = fully eligible now, 50 = borderline
   or profile is missing needed info, 0 = a hard deal-breaker is matched.
2. **Technical Fit Analyst** — reads the JD, the tailored `data.yaml`, and
   `master.yaml`. Produces the Match/Partial/Missing table (per JD skill,
   checked against *both* sources — this is where tailoring misses surface:
   Match in `master.yaml` but Missing/Partial in the tailored resume).
   Returns a **Technical Skill Match Score (0–100)** based on the tailored
   resume as submitted, plus the raw list of genuinely missing items (not
   tailoring misses) for the Career Coach role to use next.
3. **ATS Keyword Auditor** — reads the JD and the tailored `data.yaml`
   only (this is what actually gets scanned). Extracts the JD's key
   terms/phrases and checks verbatim presence. Returns an **ATS Keyword
   Score (0–100)** plus present/missing term lists.

   Run roles 1–3 in parallel (single message, multiple Agent calls,
   `run_in_background: false` since you need the results before continuing) —
   they don't depend on each other.

4. **Career Coach** — runs *after* role 2 returns. Feed it role 2's list of
   genuinely-missing items plus the JD text. Returns concrete, specific
   prep recommendations (not generic advice) and an **Interview Readiness
   Score (0–100)**. This is the "agents communicating" step: the Coach's
   input is another agent's output, not something you re-derive yourself.

**Synthesis (you do this part, not an agent):** combine the four scores
into the report:

```
Final Match Score = round(0.5 × Technical + 0.3 × ATS + 0.2 × Readiness)
```

The Eligibility Score is **not** folded into that formula — it's a gate,
not a weight, and averaging it in would let a high technical score quietly
paper over a hard citizenship/clearance blocker. Instead, show it as its
own loud banner at the very top of the report:

- Eligibility ≥ 80 → `✅ ELIGIBLE`
- Eligibility 30–79 → `⚠️ BORDERLINE — <reason>`
- Eligibility < 30 → `🚫 BLOCKED — <quoted JD requirement>`

**Report structure, in this order:**

1. **Eligibility banner** (see above) — impossible to miss, states the
   quoted blocking requirement if any.
2. **Scorecard** — a table: Eligibility, Technical Skill Match, ATS Keyword
   Match, Interview Readiness, each with its score /100 and a one-line
   verdict, plus the **Final Match Score /100** as the last row, bolded.
3. **Skill match table** (from the Technical Fit Analyst) — Match/Partial/
   Missing per JD skill, against both the tailored resume and
   `master.yaml`. Call out tailoring misses separately from genuine gaps.
4. **Gaps and what to learn** (from the Career Coach) — specific to this
   JD's genuinely missing items.
5. **ATS/keyword notes** (from the ATS Keyword Auditor) — present vs.
   missing key terms, checked against the tailored resume.
6. **Overall verdict** — one short paragraph tying the Final Match Score
   and the eligibility banner together, e.g. "strong technical match but
   blocked on citizenship" or "moderate match, genuinely open, focus prep
   on X/Y."

Keep every section factual and specific to this JD — no boilerplate, no
padding. Numbers over adjectives wherever possible.

## Batch runs

When told to process the whole `jds/` folder, repeat steps 1–9 for each
unprocessed file in order, pausing for approval each time as described
above. If the user explicitly asks for an unattended/autonomous run, skip
the approval pause (step 7) but still stop hard on eligibility blockers
(step 2), still ask genuinely blocking clarifying questions (step 3), and
still enforce the single-page layout constraint (step 6) — none of those
are optional even in autonomous mode.

## Re-running a JD

If the user wants to redo tailoring for an existing `generated/<slug>/`,
edit that folder's `data.yaml` in place (never touch `master.yaml`) and
re-render. Re-generate `report.md` only if the JD or the tailoring changed
meaningfully.
