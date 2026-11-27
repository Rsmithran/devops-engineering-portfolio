#!/usr/bin/env python3
"""Best-effort, no-install project test runner for BuildBot.

Usage:
  python tools/auto_test.py <path>
  python tools/auto_test.py <path> --json

It detects common project types, runs existing local test commands, and never
installs dependencies automatically. Unknown projects receive a static review.
"""
from __future__ import annotations

import argparse
import json
import os
import py_compile
import subprocess
import sys
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass
class Check:
    name: str
    status: str
    command: str = ""
    detail: str = ""


def run(cmd: list[str], cwd: Path, timeout: int = 300) -> Check:
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        out = (p.stdout + "\n" + p.stderr).strip()
        detail = out[-4000:] if out else "No command output."
        return Check(" ".join(cmd), "PASS" if p.returncode == 0 else "FAIL", " ".join(cmd), detail)
    except FileNotFoundError:
        return Check(" ".join(cmd), "NOT RUN", " ".join(cmd), f"Command not available: {cmd[0]}")
    except subprocess.TimeoutExpired:
        return Check(" ".join(cmd), "FAIL", " ".join(cmd), f"Timed out after {timeout}s")


def detect(root: Path) -> list[str]:
    names = {p.name.lower() for p in root.iterdir()} if root.is_dir() else {root.name.lower()}
    kinds = []
    if "pyproject.toml" in names or "pytest.ini" in names or "setup.py" in names or list(root.rglob("*.py")):
        kinds.append("python")
    if "package.json" in names:
        kinds.append("node")
    if list(root.glob("*.sln")) or list(root.glob("*.csproj")):
        kinds.append("dotnet")
    if "pom.xml" in names:
        kinds.append("maven")
    if "build.gradle" in names or "build.gradle.kts" in names:
        kinds.append("gradle")
    if "go.mod" in names:
        kinds.append("go")
    if "cargo.toml" in names:
        kinds.append("rust")
    if "cmakelists.txt" in names:
        kinds.append("cmake")
    if list(root.rglob("*.ps1")):
        kinds.append("powershell")
    return kinds


def static_checks(root: Path, kinds: list[str]) -> list[Check]:
    checks: list[Check] = []
    if "python" in kinds:
        files = list(root.rglob("*.py"))
        bad = []
        for f in files:
            try:
                py_compile.compile(str(f), doraise=True)
            except Exception as exc:
                bad.append(f"{f}: {exc}")
        checks.append(Check("Python syntax", "PASS" if not bad else "FAIL", "py_compile", "\n".join(bad) or f"Compiled {len(files)} Python file(s)."))
    return checks


def project_checks(root: Path, kinds: list[str]) -> list[Check]:
    checks: list[Check] = []
    if "python" in kinds:
        if (root / "pytest.ini").exists() or list(root.rglob("test_*.py")) or list(root.rglob("*_test.py")):
            checks.append(run([sys.executable, "-m", "pytest", "-q"], root))
        elif list(root.rglob("tests")):
            checks.append(Check("Python tests", "NOT RUN", "pytest", "No pytest configuration/tests were detected."))
    if "node" in kinds:
        pkg = root / "package.json"
        try:
            data = json.loads(pkg.read_text(encoding="utf-8"))
            scripts = data.get("scripts", {})
            if "test" in scripts:
                checks.append(run(["npm", "test", "--", "--runInBand"], root, 600))
            else:
                checks.append(Check("Node tests", "NOT RUN", "npm test", "package.json has no test script."))
        except Exception as exc:
            checks.append(Check("package.json", "FAIL", "json parse", str(exc)))
    if "dotnet" in kinds:
        checks.append(run(["dotnet", "test", "--nologo"], root, 600))
    if "maven" in kinds:
        mvnw = root / "mvnw.cmd"
        cmd = [str(mvnw), "test", "-q"] if mvnw.exists() else ["mvn", "test", "-q"]
        checks.append(run(cmd, root, 600))
    if "gradle" in kinds:
        wrapper = root / "gradlew.bat"
        cmd = [str(wrapper), "test"] if wrapper.exists() else ["gradle", "test"]
        checks.append(run(cmd, root, 600))
    if "go" in kinds:
        checks.append(run(["go", "test", "./..."], root, 600))
    if "rust" in kinds:
        checks.append(run(["cargo", "test"], root, 600))
    if "cmake" in kinds:
        checks.append(Check("CMake", "NOT RUN", "ctest", "CMake detected. Configure/build/CTest policy should be supplied by the repository."))
    if "powershell" in kinds:
        checks.append(Check("PowerShell", "NOT RUN", "Pester", "PowerShell files detected. Install/use Pester when the project provides Pester tests."))
    return checks


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    root = Path(args.path).resolve()
    if not root.exists():
        print(f"Path not found: {root}", file=sys.stderr)
        return 2
    if root.is_file():
        root = root.parent
    kinds = detect(root)
    checks = static_checks(root, kinds) + project_checks(root, kinds)
    if not checks:
        checks.append(Check("Project detection", "NOT RUN", "", "No supported native test runner was detected. Static review only."))
    result = {"path": str(root), "project_types": kinds or ["unknown"], "checks": [asdict(c) for c in checks]}
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Project: {root}")
        print(f"Detected: {', '.join(result['project_types'])}")
        for c in checks:
            print(f"[{c.status}] {c.name} :: {c.command}")
            if c.detail:
                print(c.detail)
        failed = sum(c.status == "FAIL" for c in checks)
        print(f"\nSummary: {len(checks)} checks, {failed} failure(s).")
    return 1 if any(c.status == "FAIL" for c in checks) else 0


if __name__ == "__main__":
    raise SystemExit(main())
