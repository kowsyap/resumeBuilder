#!/usr/bin/env python3
"""Render a cover letter data YAML file into a PDF using the shared template.

Usage:
    python src/scripts/render_cover_letter.py data/cover_letter.yaml
        -> generated/master/<firstname>_cover_letter_master.pdf
    python src/scripts/render_cover_letter.py generated/acme_swe/cover_letter.yaml
        -> generated/acme_swe/<firstname>_cover_letter_acme_swe.pdf
    python src/scripts/render_cover_letter.py generated/acme_swe/cover_letter.target.yaml
        -> generated/acme_swe/<firstname>_cover_letter_acme_swe_TARGET.pdf
    python src/scripts/render_cover_letter.py data/cover_letter.yaml some/explicit/output.pdf
        -> explicit path always wins over the default naming

<firstname> is read from data/profile.yaml's candidate.nickname (falling
back to the first token of candidate.full_name). If the data file has no
`date` field, today's date is filled in automatically at render time.
"""
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

# WeasyPrint needs Pango/Cairo/GDK-Pixbuf (installed via Homebrew) on its
# dynamic linker search path; macOS doesn't put Homebrew's lib dir there by
# default, so point dlopen at it before importing weasyprint.
if sys.platform == "darwin" and "DYLD_FALLBACK_LIBRARY_PATH" not in os.environ:
    try:
        brew_prefix = subprocess.run(
            ["brew", "--prefix"], capture_output=True, text=True, check=True
        ).stdout.strip()
        os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = f"{brew_prefix}/lib"
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass

import yaml
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent.parent.parent
TEMPLATE_DIR = ROOT / "src" / "template"

BOLD_RE = re.compile(r"\*\*(.+?)\*\*")


def bold_filter(text: str) -> str:
    return BOLD_RE.sub(r"<b>\1</b>", text)


def filename_prefix() -> str:
    """candidate.nickname from data/profile.yaml, lowercased — e.g. 'kowsyap_cover_letter_'.
    Falls back to the first token of candidate.full_name if no nickname is set."""
    profile_path = ROOT / "data" / "profile.yaml"
    name = "cover_letter"
    if profile_path.exists():
        profile = yaml.safe_load(profile_path.read_text()) or {}
        candidate = profile.get("candidate", {}) or {}
        nickname = (candidate.get("nickname") or "").strip()
        if nickname:
            name = nickname
        else:
            full_name = (candidate.get("full_name") or "").strip()
            name = full_name.split()[0] if full_name else "cover_letter"
    prefix_name = name.strip().split()[0].lower() if name.strip() else "cover_letter"
    return f"{prefix_name}_cover_letter_"


def default_output_path(data_path: Path) -> Path:
    """generated/master/<prefix>master.pdf for the base cover letter,
    <same folder as data_path>/<prefix><folder name>.pdf for a tailored job's
    submittable cover_letter.yaml, or the same with a _TARGET suffix for a
    cover_letter.target.yaml (paired with the target resume — see CLAUDE.md)."""
    prefix = filename_prefix()
    master_path = (ROOT / "data" / "cover_letter.yaml").resolve()

    if data_path.resolve() == master_path:
        out_dir = ROOT / "generated" / "master"
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir / f"{prefix}master.pdf"

    slug = data_path.parent.name
    suffix = "_TARGET" if data_path.name == "cover_letter.target.yaml" else ""
    return data_path.parent / f"{prefix}{slug}{suffix}.pdf"


def render(data_path: Path, out_path: Path | None = None) -> Path:
    data = yaml.safe_load(data_path.read_text())

    if not data.get("date"):
        today = datetime.date.today()
        data["date"] = f"{today.strftime('%B')} {today.day}, {today.year}"

    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=False)
    env.filters["bold"] = bold_filter
    template = env.get_template("cover_letter.html.j2")
    html = template.render(**data)

    if out_path is None:
        out_path = default_output_path(data_path)

    HTML(string=html, base_url=str(TEMPLATE_DIR)).write_pdf(str(out_path))
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    data_path = Path(sys.argv[1]).resolve()
    out_path = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None

    result = render(data_path, out_path)
    print(f"Wrote {result}")
