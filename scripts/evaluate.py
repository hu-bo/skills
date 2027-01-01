#!/usr/bin/env python3
"""Statically validate and evaluate repository skills with the OpenCode CLI."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
REPORT_PATH = ROOT / "evaluations" / "latest.json"
RESERVED_DIRS = {"scripts", "evaluations", "tests"}
NAME_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def load_dotenv(path: Path) -> dict[str, str]:
    """Read simple KEY=VALUE dotenv entries without overriding process env."""
    values: dict[str, str] = {}
    if not path.exists():
        return values

    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, separator, value = line.partition("=")
        key = key.strip()
        if not separator or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            raise ValueError(f"{path}:{line_number}: expected KEY=VALUE")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        elif " #" in value:
            value = value.split(" #", 1)[0].rstrip()
        values[key] = value
    return values


def skill_directories() -> list[Path]:
    if not SKILLS_DIR.is_dir():
        return []
    return sorted(
        entry
        for entry in SKILLS_DIR.iterdir()
        if entry.is_dir() and not entry.name.startswith(".") and entry.name not in RESERVED_DIRS
    )


def read_front_matter(skill_file: Path) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    lines = skill_file.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, ["SKILL.md must start with YAML front matter delimited by ---"]

    try:
        end = next(index for index in range(1, len(lines)) if lines[index].strip() == "---")
    except StopIteration:
        return {}, ["SKILL.md is missing the closing --- for front matter"]

    metadata: dict[str, str] = {}
    for line_number, line in enumerate(lines[1:end], 2):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, value = line.partition(":")
        if not separator:
            errors.append(f"front matter line {line_number} must be a key: value pair")
            continue
        key = key.strip()
        value = value.strip()
        if key in metadata:
            errors.append(f"front matter contains duplicate {key!r} field")
        if value.startswith(("'", '"')) and len(value) >= 2 and value[-1] == value[0]:
            value = value[1:-1]
        metadata[key] = value
    return metadata, errors


def validate_case_file(skill_dir: Path) -> list[str]:
    case_file = skill_dir / "cases.json"
    if not case_file.is_file():
        return ["cases.json is required and must define good and bad arrays"]
    try:
        data = json.loads(case_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return [f"cases.json is not valid JSON: {error}"]
    if not isinstance(data, dict):
        return ["cases.json must contain a JSON object"]

    errors: list[str] = []
    seen_ids: set[str] = set()
    for category in ("good", "bad"):
        cases = data.get(category)
        if not isinstance(cases, list) or not cases:
            errors.append(f"cases.json must have a non-empty {category} array")
            continue
        for index, case in enumerate(cases):
            label = f"{category}[{index}]"
            if not isinstance(case, dict):
                errors.append(f"{label} must be an object")
                continue
            case_id = case.get("id")
            prompt = case.get("prompt")
            if not isinstance(case_id, str) or not case_id.strip():
                errors.append(f"{label}.id must be a non-empty string")
            elif case_id in seen_ids:
                errors.append(f"duplicate case id {case_id!r}")
            else:
                seen_ids.add(case_id)
            if not isinstance(prompt, str) or not prompt.strip():
                errors.append(f"{label}.prompt must be a non-empty string")
            assertions = case.get("assert_contains", [])
            if not isinstance(assertions, list) or any(
                not isinstance(item, str) or not item for item in assertions
            ):
                errors.append(f"{label}.assert_contains must be an array of non-empty strings")
    return errors


def static_check(selected_skill: str | None = None) -> tuple[list[dict[str, str]], list[Path]]:
    findings: list[dict[str, str]] = []
    candidates = skill_directories()
    if selected_skill:
        candidates = [path for path in candidates if path.name == selected_skill]
        if not candidates:
            findings.append(
                {"skill": selected_skill, "message": f"skill directory {selected_skill!r} not found"}
            )
            return findings, []

    for skill_dir in candidates:
        skill_file = skill_dir / "SKILL.md"
        if not skill_file.is_file():
            findings.append({"skill": skill_dir.name, "message": "SKILL.md is required"})
            continue
        if not NAME_PATTERN.fullmatch(skill_dir.name):
            findings.append(
                {"skill": skill_dir.name, "message": "directory name must use lowercase letters, digits, and hyphens"}
            )
        metadata, metadata_errors = read_front_matter(skill_file)
        for error in metadata_errors:
            findings.append({"skill": skill_dir.name, "message": error})
        name = metadata.get("name", "")
        description = metadata.get("description", "")
        if not name:
            findings.append({"skill": skill_dir.name, "message": "front matter requires a non-empty name"})
        elif name != skill_dir.name:
            findings.append(
                {"skill": skill_dir.name, "message": f"front matter name {name!r} must match directory"}
            )
        if not description:
            findings.append(
                {"skill": skill_dir.name, "message": "front matter requires a non-empty description"}
            )
        elif len(description) > 1024:
            findings.append(
                {"skill": skill_dir.name, "message": "front matter description must be at most 1024 characters"}
            )
        for error in validate_case_file(skill_dir):
            findings.append({"skill": skill_dir.name, "message": error})
    return findings, candidates


def walk_values(value: Any):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_values(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_values(child)


def parse_opencode_output(stdout: str, skill_name: str) -> tuple[str, bool]:
    events: list[Any] = []
    non_json: list[str] = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            non_json.append(line)

    response_parts: list[str] = []
    invoked = False
    for event in events:
        for item in walk_values(event):
            part_type = item.get("type")
            text = item.get("text")
            if isinstance(text, str) and (part_type == "text" or "text" in item):
                response_parts.append(text)
            tool = item.get("tool")
            if isinstance(tool, str) and tool.lower() in {"skill", "skill.load", "load_skill"}:
                invoked_names = [
                    nested.get(key)
                    for nested in walk_values(item)
                    for key in ("name", "skill")
                    if isinstance(nested.get(key), str)
                ]
                if skill_name in invoked_names or not invoked_names:
                    invoked = True
    response = "\n".join(dict.fromkeys(part for part in response_parts if part.strip()))
    if not response:
        response = "\n".join(non_json) if non_json else stdout
    return response.strip(), invoked


def evaluate_case(
    skill_dir: Path, case: dict[str, Any], category: str, model: str, env: dict[str, str], timeout: int
) -> dict[str, Any]:
    expected_trigger = category == "good"
    with tempfile.TemporaryDirectory(prefix="skill-eval-") as temp_dir:
        workspace = Path(temp_dir)
        installed_skill = workspace / ".opencode" / "skills" / skill_dir.name
        installed_skill.parent.mkdir(parents=True)
        shutil.copytree(skill_dir, installed_skill, symlinks=True)
        (workspace / skill_dir.name).symlink_to(
            Path(".opencode") / "skills" / skill_dir.name,
            target_is_directory=True,
        )
        command = [
            "opencode",
            "run",
            "--format",
            "json",
            "--model",
            model,
            case["prompt"],
        ]
        try:
            result = subprocess.run(
                command,
                cwd=workspace,
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            return {
                "id": case["id"],
                "category": category,
                "expected_trigger": expected_trigger,
                "passed": False,
                "error": f"OpenCode timed out after {timeout} seconds",
                "response": (error.stdout or "")[-4000:] if isinstance(error.stdout, str) else "",
            }
        response, invoked = parse_opencode_output(result.stdout, skill_dir.name)
        assertions = case.get("assert_contains", [])
        missing = [
            expected
            for expected in assertions
            if expected.casefold() not in response.casefold()
        ]
        passed = result.returncode == 0 and invoked == expected_trigger and not missing
        record: dict[str, Any] = {
            "id": case["id"],
            "category": category,
            "expected_trigger": expected_trigger,
            "skill_invoked": invoked,
            "passed": passed,
            "response": response,
        }
        if result.returncode:
            record["exit_code"] = result.returncode
            record["stderr"] = result.stderr[-4000:]
        if missing:
            record["missing_assertions"] = missing
        return record


def write_report(report: dict[str, Any], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".tmp")
    temporary.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(destination)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    check_parser = subparsers.add_parser("check", help="run static checks only")
    check_parser.add_argument("--skill", help="check only one skill directory")
    run_parser = subparsers.add_parser("run", help="check and evaluate cases with OpenCode")
    run_parser.add_argument("--skill", help="evaluate only one skill directory")
    run_parser.add_argument("--model", help="override OPENCODE_MODEL for this run")
    run_parser.add_argument("--output", type=Path, default=REPORT_PATH, help="JSON report path")
    args = parser.parse_args(argv)

    try:
        dotenv = load_dotenv(ROOT / ".env")
    except (OSError, ValueError) as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 2
    env = os.environ.copy()
    for key, value in dotenv.items():
        env.setdefault(key, value)

    findings, skills = static_check(args.skill)
    if findings:
        for finding in findings:
            print(f"FAIL [{finding['skill']}]: {finding['message']}", file=sys.stderr)
    else:
        print(f"PASS: static checks for {len(skills)} skill(s)")
    if args.command == "check":
        return 1 if findings else 0

    model = args.model or env.get("OPENCODE_MODEL", "")
    report: dict[str, Any] = {
        "schema_version": 1,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "runner": "opencode",
        "model": model or None,
        "status": "blocked" if findings else "completed",
        "static_check": {"passed": not findings, "findings": findings},
        "skills": [],
    }
    if findings:
        report["status"] = "blocked"
    elif not model:
        report["status"] = "error"
        report["error"] = "Set OPENCODE_MODEL in .env or pass --model provider/model"
    elif not shutil.which("opencode"):
        report["status"] = "error"
        report["error"] = "OpenCode CLI was not found on PATH"
    else:
        try:
            timeout = int(env.get("OPENCODE_TIMEOUT_SECONDS", "180"))
            if timeout < 1:
                raise ValueError
        except ValueError:
            report["status"] = "error"
            report["error"] = "OPENCODE_TIMEOUT_SECONDS must be a positive integer"
        else:
            for skill_dir in skills:
                cases = json.loads((skill_dir / "cases.json").read_text(encoding="utf-8"))
                skill_report = {"name": skill_dir.name, "cases": []}
                for category in ("good", "bad"):
                    for case in cases[category]:
                        print(f"Running {skill_dir.name}/{category}/{case['id']}...")
                        skill_report["cases"].append(
                            evaluate_case(skill_dir, case, category, model, env, timeout)
                        )
                skill_report["passed"] = all(case["passed"] for case in skill_report["cases"])
                report["skills"].append(skill_report)
            report["passed"] = all(skill["passed"] for skill in report["skills"])
            if not report["passed"]:
                report["status"] = "failed"

    try:
        destination = args.output if args.output.is_absolute() else ROOT / args.output
        write_report(report, destination)
    except OSError as error:
        print(f"Could not write evaluation report: {error}", file=sys.stderr)
        return 2
    print(f"Report: {destination}")
    if report["status"] == "error":
        print(report["error"], file=sys.stderr)
        return 2
    if report["status"] == "blocked":
        return 1
    return 0 if report.get("passed") else 1


if __name__ == "__main__":
    raise SystemExit(main())
