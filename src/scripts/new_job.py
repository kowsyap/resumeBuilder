#!/usr/bin/env python3
"""Scaffold a new tailored-resume job folder from the master data.

Usage:
    python src/scripts/new_job.py "Company_RoleName"
    python src/scripts/new_job.py "Company_RoleName" path/to/jd.txt
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
MASTER_DATA = ROOT / "data" / "master.yaml"
MASTER_COVER_LETTER = ROOT / "data" / "cover_letter.yaml"
GENERATED = ROOT / "generated"

# Characters not allowed in Windows file/folder names.
INVALID_CHARS_RE = re.compile(r'[<>:"/\\|?*]')


def slugify(name: str) -> str:
    cleaned = INVALID_CHARS_RE.sub("", name.strip())
    return "_".join(cleaned.split())


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    slug = slugify(sys.argv[1])
    job_dir = GENERATED / slug
    job_dir.mkdir(parents=True, exist_ok=False)

    shutil.copy(MASTER_DATA, job_dir / "data.yaml")
    if MASTER_COVER_LETTER.exists():
        shutil.copy(MASTER_COVER_LETTER, job_dir / "cover_letter.yaml")

    jd_dest = job_dir / "jd.txt"
    if len(sys.argv) > 2:
        shutil.copy(Path(sys.argv[2]), jd_dest)
    else:
        jd_dest.write_text("Paste the job description here.\n")

    print(f"Created {job_dir}")
    print(f"  - {jd_dest.name} (paste/fill the job description)")
    print(f"  - data.yaml (copy of master.yaml — tailor this per the JD)")
    if MASTER_COVER_LETTER.exists():
        print(f"  - cover_letter.yaml (copy of data/cover_letter.yaml — tailor this per the JD)")
    print(f"Then render with: python src/scripts/render.py {job_dir / 'data.yaml'}")
    if MASTER_COVER_LETTER.exists():
        print(f"  and: python src/scripts/render_cover_letter.py {job_dir / 'cover_letter.yaml'}")
