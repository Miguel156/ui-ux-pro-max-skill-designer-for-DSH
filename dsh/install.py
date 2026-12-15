#!/usr/bin/env python3
"""Install the DSH-adapted UI/UX Pro Max skills into DeepSeek Harness.

Default destination:
    $DSH_SKILLS_DIR, or <DSH_HOME>/skills, or ~/.dsh/skills

Usage:
    python dsh/install.py
    python dsh/install.py --project
    python dsh/install.py --dest "C:/path/to/skills"
    python dsh/install.py --dry-run
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "skills"
SKILL_NAMES = (
    "ui-ux-pro-max",
    "brand",
    "design",
    "design-system",
    "banner-design",
    "slides",
    "ui-styling",
)
PLACEHOLDER = "{{PYTHON}}"


def default_destination() -> Path:
    if os.environ.get("DSH_SKILLS_DIR"):
        return Path(os.environ["DSH_SKILLS_DIR"]).expanduser()
    dsh_home = os.environ.get("DSH_HOME")
    base = Path(dsh_home).expanduser() if dsh_home else Path.home() / ".dsh"
    return base / "skills"


def _works(cmd: list[str]) -> bool:
    try:
        proc = subprocess.run(
            [*cmd, "--version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    output = proc.stdout.decode("utf-8", errors="replace")
    return proc.returncode == 0 and re.search(r"Python 3\.", output) is not None


def detect_python() -> str:
    """Return a shell command that runs Python 3 on this machine."""
    if os.name == "nt":
        candidates = [["python"], ["py", "-3"], ["python3"]]
    else:
        candidates = [["python3"], ["python"], ["py", "-3"]]
    for parts in candidates:
        if _works(parts):
            return " ".join(parts)
    # Fall back to a literal default; the skill text itself explains the
    # `python`/`python3`/`py -3` fallbacks if this guess is unavailable.
    fallback = "python" if os.name == "nt" else "python3"
    print(
        f"warning: could not verify a Python 3 command on PATH; rendering {PLACEHOLDER!r} as {fallback!r}",
        file=sys.stderr,
    )
    return fallback


def render_placeholders(root: Path, python_command: str) -> int:
    replaced = 0
    for path in sorted(root.rglob("*.md")):
        data = path.read_bytes()
        if PLACEHOLDER.encode("utf-8") not in data:
            continue
        updated = data.replace(PLACEHOLDER.encode("utf-8"), python_command.encode("utf-8"))
        path.write_bytes(updated)
        replaced += 1
    return replaced


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install the UI/UX Pro Max skill suite into DeepSeek Harness (DSH).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Default destination: $DSH_SKILLS_DIR, else <DSH_HOME>/skills, else ~/.dsh/skills.\n"
            "Existing copies of these 7 skills are replaced; unrelated skills are untouched."
        ),
    )
    parser.add_argument("--dest", help="explicit destination skills directory")
    parser.add_argument(
        "--project",
        action="store_true",
        help="install into <current-directory>/.dsh/skills for project scope",
    )
    parser.add_argument(
        "--python",
        dest="python_command",
        help="command to render for Python examples (default: auto-detected Python 3)",
    )
    parser.add_argument("--dry-run", action="store_true", help="show the plan without writing files")
    args = parser.parse_args()

    if args.dest and args.project:
        parser.error("use either --dest or --project, not both")

    if args.dest:
        dest = Path(args.dest).expanduser().resolve()
    elif args.project:
        dest = (Path.cwd() / ".dsh" / "skills").resolve()
    else:
        dest = default_destination().resolve()

    missing = [name for name in SKILL_NAMES if not (SOURCE / name / "SKILL.md").is_file()]
    if missing:
        print(
            "error: DSH skill payload is incomplete or not built: "
            + ", ".join(missing)
            + "\nRun 'python dsh/sync_skills.py' from the repository root first.",
            file=sys.stderr,
        )
        return 2

    python_command = args.python_command or detect_python()
    print(f"Repository : {HERE.parent}")
    print(f"Destination: {dest}")
    print(f"Python     : {python_command}")
    print(f"Skills     : {', '.join(SKILL_NAMES)}")

    if args.dry_run:
        print("Dry run only — no files were written.")
        return 0

    try:
        dest.mkdir(parents=True, exist_ok=True)
        for name in SKILL_NAMES:
            target = dest / name
            if target.exists():
                if target.is_dir():
                    shutil.rmtree(target)
                else:
                    target.unlink()
            shutil.copytree(SOURCE / name, target)
            render_placeholders(target, python_command)
            leftover = [
                p.relative_to(dest).as_posix()
                for p in target.rglob("*.md")
                if PLACEHOLDER.encode("utf-8") in p.read_bytes()
            ]
            if leftover:
                raise RuntimeError("unresolved placeholder in: " + ", ".join(leftover))
    except Exception as exc:  # keep the CLI message actionable
        print(f"error: installation failed: {exc}", file=sys.stderr)
        return 1

    print()
    print(f"Installed {len(SKILL_NAMES)} skills into {dest}")
    print("DSH watches the user skill roots, so the catalog should refresh without a restart.")
    if not shutil.which("node"):
        print(
            "note: Node.js 18+ was not found on PATH. The brand, design-system, and ui-styling "
            "helper scripts written in JavaScript need Node.js; Python-only skills still work."
        )
    print("Try a new DSH conversation or invoke /ui-ux-pro-max.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
