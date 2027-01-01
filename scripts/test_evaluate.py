import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).parent))

import evaluate


class EvaluateTests(unittest.TestCase):
    def test_static_check_accepts_repository_skills(self):
        findings, skills = evaluate.static_check()

        self.assertEqual(findings, [])
        self.assertIn("example-hello", [skill.name for skill in skills])

    def test_static_check_requires_both_case_categories(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            skill_dir = Path(temp_dir)
            (skill_dir / "cases.json").write_text(json.dumps({"good": []}), encoding="utf-8")

            findings = evaluate.validate_case_file(skill_dir)

        self.assertEqual(
            findings,
            [
                "cases.json must have a non-empty good array",
                "cases.json must have a non-empty bad array",
            ],
        )

    def test_json_event_parser_finds_skill_invocation_and_response(self):
        output = "\n".join(
            [
                json.dumps({"type": "tool_use", "part": {"type": "tool", "tool": "skill",
                    "state": {"input": {"name": "example-hello"}}}}),
                json.dumps({"type": "text", "part": {"type": "text", "text": "Hello, Agent!"}}),
            ]
        )

        response, invoked = evaluate.parse_opencode_output(output, "example-hello")

        self.assertTrue(invoked)
        self.assertEqual(response, "Hello, Agent!")

    def test_json_event_parser_does_not_count_another_skill(self):
        output = json.dumps(
            {
                "type": "tool_use",
                "part": {
                    "type": "tool",
                    "tool": "skill",
                    "state": {"input": {"name": "another-skill"}},
                },
            }
        )

        _, invoked = evaluate.parse_opencode_output(output, "example-hello")

        self.assertFalse(invoked)

    def test_evaluate_case_installs_skill_into_isolated_opencode_project(self):
        skill_dir = evaluate.SKILLS_DIR / "example-hello"
        case = {
            "id": "greet-agent",
            "prompt": "Say hello to Agent",
            "assert_contains": ["Hello, Agent!"],
        }
        output = "\n".join(
            [
                json.dumps(
                    {
                        "type": "tool_use",
                        "part": {
                            "type": "tool",
                            "tool": "skill",
                            "state": {"input": {"name": "example-hello"}},
                        },
                    }
                ),
                json.dumps({"type": "text", "part": {"type": "text", "text": "Hello, Agent!"}}),
            ]
        )

        def fake_run(command, cwd, **kwargs):
            self.assertEqual(command[0:2], ["opencode", "run"])
            self.assertTrue((cwd / ".opencode/skills/example-hello/SKILL.md").is_file())
            self.assertTrue((cwd / "example-hello/scripts/hello.sh").is_file())
            return SimpleNamespace(returncode=0, stdout=output, stderr="")

        with patch.object(evaluate.subprocess, "run", side_effect=fake_run):
            result = evaluate.evaluate_case(
                skill_dir,
                case,
                "good",
                "test/provider-model",
                {},
                10,
            )

        self.assertTrue(result["passed"])
        self.assertTrue(result["skill_invoked"])

    def test_run_writes_passed_json_report_with_stubbed_opencode(self):
        def fake_run(command, **kwargs):
            is_good_case = "Agent" in command[-1]
            events = []
            if is_good_case:
                events.append(
                    {
                        "type": "tool_use",
                        "part": {
                            "type": "tool",
                            "tool": "skill",
                            "state": {"input": {"name": "example-hello"}},
                        },
                    }
                )
                response = "Hello, Agent!"
            else:
                response = "391"
            events.append({"type": "text", "part": {"type": "text", "text": response}})
            return SimpleNamespace(
                returncode=0,
                stdout="\n".join(json.dumps(event) for event in events),
                stderr="",
            )

        with tempfile.TemporaryDirectory() as temp_dir:
            report_path = Path(temp_dir) / "report.json"
            with (
                patch.object(sys, "argv", [
                    "evaluate.py", "run", "--skill", "example-hello",
                    "--output", str(report_path),
                ]),
                patch.dict(os.environ, {"OPENCODE_MODEL": "test/provider-model"}),
                patch.object(evaluate.shutil, "which", return_value="/usr/bin/opencode"),
                patch.object(evaluate.subprocess, "run", side_effect=fake_run) as mock_run,
            ):
                exit_code = evaluate.main()
            report = json.loads(report_path.read_text(encoding="utf-8"))

        self.assertEqual(exit_code, 0)
        self.assertEqual(report["status"], "completed")
        self.assertTrue(report["passed"])
        self.assertEqual(len(report["skills"][0]["cases"]), 2)
        self.assertEqual(mock_run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
