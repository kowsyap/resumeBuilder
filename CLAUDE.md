# Resume Builder — JD Batch Pipeline

This project turns a folder of job descriptions into tailored, ATS-friendly
resume PDFs plus a match/gap report for each — with your explicit approval
before anything is rendered. Read this file in full before running the
pipeline described below.

## Project layout

```
data/master.yaml               canonical resume content — never edited by the pipeline
data/master.example.yaml       filled-in example showing the expected structure
data/cover_letter.yaml         canonical cover letter content (modular paragraphs, same rules as master.yaml)
data/cover_letter.example.yaml filled-in example showing the expected structure
data/profile.yaml              your eligibility facts + candidate identity (candidate.nickname drives output filenames)
data/profile.example.yaml      filled-in example showing the expected structure
src/template/                   HTML/CSS templates: resume.html.j2 + style.css, cover_letter.html.j2 + cover_letter.css,
                                 _icons.html.j2 (shared SVG icon partial used by both)
src/scripts/render.py           data.yaml -> resume PDF, dynamic <firstname>_resume_*.pdf naming (see below)
src/scripts/render_cover_letter.py   cover_letter.yaml -> cover letter PDF, dynamic <firstname>_cover_letter_*.pdf naming
src/scripts/new_job.py          scaffolds generated/<slug>/ from master.yaml AND cover_letter.yaml
jds/                             DROP JD .txt FILES HERE — one job description per file
generated/master/                base resume + cover letter render (no JD tailoring) — kept separate from data/
generated/<slug>/                per-job output:
  jd.txt                           the job description
  data.yaml                        the SUBMITTABLE tailored resume — truthful only, ever
  <firstname>_resume_<slug>.pdf        rendered from data.yaml — this is what you actually submit
  cover_letter.yaml                 the SUBMITTABLE tailored cover letter — paired with data.yaml, same
                                     truthfulness rules
  <firstname>_cover_letter_<slug>.pdf   rendered from cover_letter.yaml
  data.target.yaml                  OPTIONAL, only created if data.yaml can't truthfully reach the
                                     fit target (see "Two files, three scorecards" below) — a projected
                                     resume assuming you complete specific learning items. NOT submittable
                                     until you confirm you've actually done them.
  <firstname>_resume_<slug>_TARGET.pdf   rendered from data.target.yaml — same visual style as
                                     the real resume, distinguished only by the _TARGET filename suffix
  cover_letter.target.yaml          OPTIONAL, paired with data.target.yaml — only created alongside it,
                                     referencing the same projected/not-yet-true achievements
  <firstname>_cover_letter_<slug>_TARGET.pdf   rendered from cover_letter.target.yaml
  report.md                         three scorecards + gap analysis (see below)
```

Output filenames are never hardcoded: `render.py` and `render_cover_letter.py`
both read `data/profile.yaml`'s `candidate.nickname` (falling back to the
first token of `candidate.full_name` if no nickname is set), lowercase it,
and prefix every rendered PDF with `<firstname>_resume_` or
`<firstname>_cover_letter_` respectively (e.g. `kowsyap_resume_master.pdf`,
`kowsyap_cover_letter_Acme_FPGA_Engineer.pdf`). If `candidate.nickname` ever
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
| `python src/scripts/render_cover_letter.py data/cover_letter.yaml` | Render your master cover letter to `generated/master/<firstname>_cover_letter_master.pdf`. |
| `python src/scripts/render_cover_letter.py generated/<slug>/cover_letter.yaml` | Render a tailored job folder's cover letter to `generated/<slug>/<firstname>_cover_letter_<slug>.pdf`. |
| `python src/scripts/new_job.py "Company_Role"` | Scaffold `generated/Company_Role/` with a blank `jd.txt` and copies of both `master.yaml` and `cover_letter.yaml`. |
| `python src/scripts/new_job.py "Company_Role" jds/somejd.txt` | Same, but pre-fills `jd.txt` from an existing file. |
| `deactivate` | Leave the venv. |

### Natural-language requests (just ask me — no need to run these yourself)

| What to say | What happens |
|---|---|
| "Add \<X\> to the \<role\> bullet in master.yaml" / any direct edit request | I edit `data/master.yaml` directly. |
| "Rerender" / "regenerate the PDF" | I re-run `src/scripts/render.py` on whichever file we were last working on. |
| "Generate a resume from master" / "render my base resume" | I run `src/scripts/render.py` on `data/master.yaml`, landing in `generated/master/`. |
| "Add \<X\> to my cover letter" / edit request | I edit `data/cover_letter.yaml` directly. |
| "Process the JDs" / "run the pipeline" / "go through jds/" | I run the full per-JD pipeline (eligibility screen → clarify → tailor resume + cover letter → approve → render both → report) from `CLAUDE.md` on every unprocessed file in `jds/`. |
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

This copies `data/master.yaml` into `generated/<slug>/data.yaml`, copies
`data/cover_letter.yaml` into `generated/<slug>/cover_letter.yaml`, and
copies the JD into `generated/<slug>/jd.txt`. Neither master file is ever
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

### 5a. Tailor `generated/<slug>/cover_letter.yaml` — same rules, plus placeholders

Do this alongside step 5, keeping the cover letter consistent with whatever
the tailored resume ends up saying (same job title, same emphasis) — the
two documents are a matched pair, not independent.

**Fill in the placeholders first:** replace every `[Role Title]` and
`[Company Name]` in `cover_letter.yaml` with the real values from the JD —
these are plain-text placeholders (find-and-replace), not template syntax.

**Then apply the same minimal-change principle as step 5:**
- Reorder the `paragraphs` list so the achievement most relevant to this JD
  comes first among the experience paragraphs (the opening/background/
  closing/thank-you paragraphs stay in their structural position — only
  the achievement-specific paragraphs in the middle are reorderable).
- Reword a sentence to mirror the JD's terminology for something already
  true, exactly as in step 5.
- Trim a paragraph describing an achievement that's irrelevant to this JD
  if the letter is running long — a cover letter should stay to about one
  page, same spirit as the resume's single-page rule, though it's judged
  by feel (a short paragraph spilling one line onto a second page isn't
  worth agonizing over the way resume overflow is).
- **Never** invent an achievement, reference a company/technology not in
  `master.yaml`, or claim something the resume doesn't also support — if
  the resume doesn't say it, the cover letter can't either.

### 6. Layout constraints (hard rules — enforce before approval)

**Single page is non-negotiable for the resume.** After any tailoring edit,
render the in-progress `data.yaml` to a scratch PDF and check the page count
(read the rendered PDF back and confirm it's one page). If it's more than
one page:
- Trim further — cut the least JD-relevant bullet(s) or project(s) first,
  same rule as step 5 (never delete a whole experience/education entry).
- Do **not** fix overflow by shrinking font size, margins, or line-height in
  `src/template/style.css` — those are the fixed visual design and must stay
  identical across every generated resume. Overflow is a content problem,
  solved with content trimming, never a template/styling change.
- Repeat trim → re-render → re-check until it fits on one page. Only then
  proceed to step 7 with a layout that already fits.

**One page is the target, not a hard rule, for the cover letter.** Render
the in-progress `cover_letter.yaml` to a scratch PDF the same way. If a
paragraph or two spills onto a second page, trim the least-relevant
achievement paragraph rather than agonize over it — but don't burn multiple
iteration passes on a single spilled line the way you would for the resume.

**Visual balance.** Don't let trimming leave a section looking stranded or
lopsided — e.g. a Certificates or Publications section with only one short
line dangling alone while other sections are dense. If trimming creates that
kind of imbalance, prefer trimming an extra bullet from a bullet-heavy
Experience entry over leaving a short section looking sparse. All standard
sections (Summary, Experience, Education, Skills, Projects, Publications,
Certificates) stay present unless a section is genuinely empty in
`master.yaml`.

### 7. Get explicit approval before rendering

Show the user a concise before/after summary of the proposed edits to
**both** `data.yaml` and `cover_letter.yaml` (not the whole files) — e.g.
"Reordered Skills to lead with X, Y; reworded bullet 3 under Infosys to say
'CI/CD automation' instead of 'deployment pipelines'; moved Project Z above
Project W. Cover letter: filled in the role/company, led with the Y
achievement paragraph instead of Z." Wait for approval. If the user asks
for changes, revise the relevant file(s) and show the updated diff again
before proceeding (re-verify the layout constraints from step 6 again if
the requested changes add content). Do not render until approved.

### 8. Render

```
python src/scripts/render.py generated/<slug>/data.yaml
python src/scripts/render_cover_letter.py generated/<slug>/cover_letter.yaml
```

### 9. Score it — multi-agent, three scorecards, two files

Don't write the report from a single pass, and don't stop at one score.
This step produces **three scorecards** (Baseline, Submission, and
optionally Target) and can produce a **second file**, `data.target.yaml`,
when the real resume can't truthfully hit the fit target. Read this whole
section before starting — the ordering matters.

**Specialist roles (spawn as Agent tool calls, general-purpose subagent,
each with a self-contained prompt — they don't see this conversation, so
include the JD text and the relevant resume content directly in each
prompt):**

1. **Eligibility Screener** — reads `profile.yaml` and the JD only. Finds
   hard blockers (`deal_breakers` matches, quoted from the JD) and
   borderline items (degree, years of experience, visa stance). Returns an
   **Eligibility Score (0–100)**: 100 = fully eligible now, 50 = borderline
   or profile is missing needed info, 0 = a hard deal-breaker is matched.
   Run once per JD — doesn't change between scorecards.
2. **Technical Fit Analyst** — reads the JD and a resume (which resume
   depends on which scorecard, see below). Produces a Match/Partial/Missing
   table per JD skill and a **Technical Skill Match Score (0–100)**, plus
   the raw list of genuinely missing items.
3. **ATS Keyword Auditor** — reads the JD and the same resume as role 2.
   Extracts key terms/phrases and checks verbatim presence. Returns an
   **ATS Keyword Score (0–100)** plus present/missing term lists.
4. **Career Coach** — runs *after* role 2. Feed it role 2's missing-items
   list plus the JD text. Returns concrete, specific prep recommendations
   and an **Interview Readiness Score (0–100)**.

Run roles 2–3 in parallel against a given resume (`run_in_background:
false`, you need results before continuing), then role 4 sequentially
using role 2's output. Role 1 can run any time, independently.

**Fit Score formula**, used identically for every scorecard below (only
the resume being checked changes):

```
Fit Score = round(0.6 × Technical Skill Match + 0.4 × ATS Keyword Match)
```

Eligibility and Interview Readiness are **never** folded into the Fit
Score — Eligibility is a legal gate (shown as its own banner: ✅ ≥80,
⚠️ BORDERLINE 30–79, 🚫 BLOCKED <30, with the quoted JD line if blocked),
and Readiness is about interview prep, not resume-JD matching.

**9a. Scorecard A — Baseline Fit.** Run roles 2–3 against `data/master.yaml`
directly (as if submitted with zero tailoring). This shows where the
candidate stands with no tailoring at all — pure informational baseline,
not iterated on, not shown to the user unless asked (it's mainly a
reference point for how much tailoring actually helped).

**9b. Scorecard B — Submission Fit (the real target).** Run roles 2–3
against the tailored `data.yaml` from step 5. **Target: Fit Score ≥ 95.**
If below 95, go back to step 5 and look for more truthful tailoring
headroom — sharper JD-language alignment, any real content from
`master.yaml` not yet surfaced, better emphasis/ordering — re-check the
step 6 layout constraint, and re-score. Repeat up to ~3 tailoring passes.

**9c. If Scorecard B is still below 95 after exhausting truthful tailoring
— create `data.target.yaml`.** This only happens when the gap is a genuine
missing skill/experience, not a wording problem. Rules for this file:

- Copy `data.yaml` as the starting point.
- Add new bullets/skills/projects representing **completion of specific
  Career Coach recommendations** — each addition must be a close, believable
  extension of something the candidate already has (e.g. "add a MicroBlaze
  soft-core to the existing Zynq project," not an unrelated invented
  project). Every addition must trace back to a specific Career Coach
  recommendation — never add anything that doesn't.
- No visual banner — the target PDF is styled identically to the real one.
  It's distinguished only by the `_TARGET` filename suffix and by being
  tracked explicitly in `report.md` (see below). (The template still
  supports an optional `target_notice` field that renders a red banner, if
  ever asked for again — just don't set it by default.)
- Re-run roles 2–3 against `data.target.yaml` for **Scorecard C — Target
  Fit**. Iterate the additions (still bounded by "believable and close to
  what's already there") until Fit Score ≥ 95, capped at ~3 passes.
- **Show the user the target additions as a separate approval step from
  the real tailoring diff** (step 7 covers the real `data.yaml` changes;
  the target additions need their own explicit sign-off, since the user
  needs to understand exactly what's aspirational vs. true before I render
  a PDF with a claim on it).
- Render both: `python src/scripts/render.py generated/<slug>/data.yaml`
  and `python src/scripts/render.py generated/<slug>/data.target.yaml`.

**9d. If `data.target.yaml` was created, also create
`cover_letter.target.yaml`** — copy `cover_letter.yaml` and add a sentence
or two referencing the *same* projected achievements you added to
`data.target.yaml`, so the two documents stay consistent (the cover letter
should never claim something the paired target resume doesn't). Show this
addition in the same approval step as 9c. No banner here either — same as
the resume, the target cover letter is styled identically to the real one,
distinguished only by the `_TARGET` filename suffix; never set
`target_notice`. Render it too:
`python src/scripts/render_cover_letter.py generated/<slug>/cover_letter.target.yaml`.
Cover letters aren't independently scored (Fit Score applies to the resume)
— its job here is just to stay in sync with whichever resume version it's
paired with.

**Never add anything to `data.target.yaml` or `cover_letter.target.yaml`
that isn't traceable to a Career Coach recommendation, and never add it to
the real `data.yaml`/`cover_letter.yaml` until the user explicitly confirms
they've actually done it** — see "Promoting a completed target item" below.

**Report structure (`generated/<slug>/report.md`), in this order:**

1. **Eligibility banner** — impossible to miss, states the quoted blocking
   requirement if any.
2. **Scorecard B (Submission Fit)** — Technical, ATS, Fit Score, plus
   Eligibility and Readiness for context. This is the headline scorecard —
   it reflects the resume that actually gets submitted.
3. **Scorecard C (Target Fit)** — only present if `data.target.yaml` was
   created. Same format, plus an explicit list of "Additions in the TARGET
   version — not yet true" so the user knows exactly what to complete.
4. **Scorecard A (Baseline Fit)** — one line/small table, for context only
   ("without any tailoring, this JD would score X — tailoring improved it
   to Y").
5. **Skill match table** (from the Technical Fit Analyst on Scorecard B) —
   Match/Partial/Missing per JD skill, against both `data.yaml` and
   `master.yaml`. Call out tailoring misses separately from genuine gaps.
6. **Gaps and what to learn** (from the Career Coach) — specific,
   actionable, and cross-referenced to what's already been added to
   `data.target.yaml` (if any).
7. **ATS/keyword notes** — present vs. missing key terms, checked against
   `data.yaml` (the submittable version).
8. **Overall verdict** — one short paragraph tying Eligibility and
   Scorecard B together.

Keep every section factual and specific to this JD — no boilerplate, no
padding. Numbers over adjectives wherever possible.

## Promoting a completed target item

When the user says they've actually completed something from
`data.target.yaml` (a project, a cert, hands-on practice with a tool):

1. Move that specific addition from `data.target.yaml` into `data.yaml`,
   worded the same way it's actually true now (don't just copy the
   aspirational wording verbatim if the real outcome differs). Do the same
   for `cover_letter.target.yaml` → `cover_letter.yaml` if it references the
   same item.
2. Re-run the step 6 layout check and re-score Scorecard B.
3. If `data.target.yaml` has no remaining un-true additions, delete it and
   its rendered PDF — the real `data.yaml` has caught up. Same for
   `cover_letter.target.yaml` if it's now fully caught up too.
4. Re-render `data.yaml` and `cover_letter.yaml`, and update `report.md`.

Never do this automatically — only on the user's explicit confirmation
that the specific item is actually done.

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
edit that folder's `data.yaml` and/or `cover_letter.yaml` in place (never
touch `master.yaml` or `cover_letter.yaml` at the `data/` root) and
re-render. Re-generate `report.md` only if the JD or the tailoring changed
meaningfully.
