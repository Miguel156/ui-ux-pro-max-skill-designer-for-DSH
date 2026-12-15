#!/usr/bin/env python3
"""Smoke-test the installed DSH skill suite (offline; no API keys needed)."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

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
CLAUDE_ONLY_MARKERS = (
    "AskUserQuestion",
    "$ARGUMENTS",
    "CLAUDE_PLUGIN_ROOT",
    "/slides:create",
    "/brand:update",
)


def default_destination() -> Path:
    if os.environ.get("DSH_SKILLS_DIR"):
        return Path(os.environ["DSH_SKILLS_DIR"]).expanduser()
    dsh_home = os.environ.get("DSH_HOME")
    base = Path(dsh_home).expanduser() if dsh_home else Path.home() / ".dsh"
    return base / "skills"


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=120,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", help="installed skills directory to verify")
    parser.add_argument("--project", action="store_true", help="verify <current-directory>/.dsh/skills")
    args = parser.parse_args()
    if args.dest:
        dest = Path(args.dest).expanduser().resolve()
    elif args.project:
        dest = (Path.cwd() / ".dsh" / "skills").resolve()
    else:
        dest = default_destination().resolve()

    failures: list[str] = []
    passed = 0
    skipped = 0

    def check(label: str, condition: bool, detail: str = "") -> None:
        nonlocal passed
        if condition:
            passed += 1
            print(f"PASS  {label}")
        else:
            failures.append(label if not detail else f"{label}: {detail}")
            print(f"FAIL  {label}" + (f" — {detail}" if detail else ""))

    print(f"Verifying DSH skills in: {dest}")
    missing = [name for name in SKILL_NAMES if not (dest / name / "SKILL.md").is_file()]
    check("all 7 skill directories and SKILL.md files exist", not missing, ", ".join(missing))
    if missing:
        print("\nRe-run: python dsh/install.py")
        return 1

    for name in SKILL_NAMES:
        skill_file = dest / name / "SKILL.md"
        content = skill_file.read_text(encoding="utf-8")
        frontmatter = content.split("---", 2)[1] if content.startswith("---") else ""
        check(
            f"{name}: frontmatter names the skill",
            f"name: {name}" in frontmatter and "description:" in frontmatter,
        )

    bad_markers: list[str] = []
    placeholders: list[str] = []
    for md in dest.rglob("*.md"):
        text = md.read_text(encoding="utf-8")
        rel = md.relative_to(dest).as_posix()
        if PLACEHOLDER in text:
            placeholders.append(rel)
        for marker in CLAUDE_ONLY_MARKERS:
            if marker in text:
                bad_markers.append(f"{rel} ({marker})")
    check("no unrendered {{PYTHON}} placeholders", not placeholders, ", ".join(placeholders[:5]))
    check("no Claude-only tool/argument markers in Markdown", not bad_markers, ", ".join(bad_markers[:5]))

    py = sys.executable

    def smoke(label: str, cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None, output_file: Path | None = None) -> None:
        try:
            proc = run(cmd, cwd=cwd, env=env)
        except Exception as exc:
            check(label, False, str(exc))
            return
        out = proc.stdout.decode("utf-8", errors="replace")
        ok = proc.returncode == 0 and (output_file is None or output_file.is_file())
        check(label, ok, f"exit={proc.returncode}; {out.strip()[:240]}")

    smoke(
        "ui-ux-pro-max: domain search",
        [py, str(dest / "ui-ux-pro-max/scripts/search.py"), "glassmorphism", "--domain", "style", "-n", "1"],
    )
    smoke(
        "ui-ux-pro-max: design-system generation",
        [py, str(dest / "ui-ux-pro-max/scripts/search.py"), "fintech dashboard", "--design-system", "-f", "markdown"],
    )
    smoke(
        "design-system: slide search",
        [py, str(dest / "design-system/scripts/search-slides.py"), "investor pitch", "-n", "1"],
    )
    smoke(
        "design: logo brief search",
        [py, str(dest / "design/scripts/logo/search.py"), "tech startup modern", "--design-brief", "-p", "DSH Verify"],
    )
    smoke(
        "design: CIP brief search",
        [py, str(dest / "design/scripts/cip/search.py"), "tech startup", "--cip-brief", "-b", "DSH Verify"],
    )

    with tempfile.TemporaryDirectory(prefix="dsh-uiux-verify-") as tmp_name:
        tmp = Path(tmp_name)
        smoke(
            "design-system: demo slide generation",
            [
                py,
                str(dest / "design-system/scripts/generate-slide.py"),
                "--demo",
                "--output",
                str(tmp / "slide-demo.html"),
            ],
            output_file=tmp / "slide-demo.html",
        )
        tw_dir = tmp / "tw"
        tw_dir.mkdir()
        smoke(
            "ui-styling: Tailwind config generator",
            [
                py,
                str(dest / "ui-styling/scripts/tailwind_config_gen.py"),
                "--colors",
                "brand:blue",
                "--fonts",
                "display:Inter",
            ],
            cwd=tw_dir,
            output_file=tw_dir / "tailwind.config.ts",
        )

        node = shutil.which("node")
        if not node:
            skipped += 2
            print("SKIP  brand: Node.js 18+ not found on PATH")
        else:
            project = tmp / "brand-project"
            (project / "docs").mkdir(parents=True)
            shutil.copy(
                dest / "brand/templates/brand-guidelines-starter.md",
                project / "docs/brand-guidelines.md",
            )
            smoke(
                "brand: context injection",
                [node, str(dest / "brand/scripts/inject-brand-context.cjs"), "--json"],
                cwd=project,
            )
            smoke(
                "brand + design-system: token sync across siblings",
                [node, str(dest / "brand/scripts/sync-brand-to-tokens.cjs")],
                cwd=project,
                output_file=project / "assets/design-tokens.css",
            )

        # Verify the DSH_HOME/.env discovery added to the image generators.
        dsh_home = tmp / "dshhome"
        dsh_home.mkdir()
        (dsh_home / ".env").write_text("GEMINI_API_KEY=dsh-verify-key\n", encoding="utf-8")
        env_probe = (
            "import importlib.util, sys; "
            "spec = importlib.util.spec_from_file_location('dsh_logo_generate', sys.argv[1]); "
            "mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); "
            "print(mod.GEMINI_API_KEY)"
        )
        env = dict(os.environ)
        env["DSH_HOME"] = str(dsh_home)
        env.pop("GEMINI_API_KEY", None)
        smoke(
            "design: generators load keys from $DSH_HOME/.env",
            [py, "-c", env_probe, str(dest / "design/scripts/logo/generate.py")],
            env=env,
        )

    print()
    if failures:
        print(f"{len(failures)} check(s) failed; {passed} passed; {skipped} skipped.")
        return 1
    print(f"All checks passed ({passed} passed, {skipped} skipped).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
