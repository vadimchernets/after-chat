"""Tests for the teaching code of "After Chat" (Appendix C). Standard library only: python3 -m unittest -v"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable


def run(*args, cwd=None):
    return subprocess.run([PY, *map(str, args)], capture_output=True, text=True, cwd=cwd, timeout=120)


class FanoutTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        tools = {
            "fast": [PY, "-c", "import sys; print('answer to: ' + sys.argv[1])", "{prompt}"],
            "slow": [PY, "-c", "import time; print('half an answer', flush=True); time.sleep(60)", "{prompt}"],
            "dead": [PY, "-c", "import sys; print('quota exceeded', file=sys.stderr); sys.exit(3)", "{prompt}"],
            "missing": ["no-such-cli-for-tests", "-p", "{prompt}"],
        }
        (self.tmp / "tools.json").write_text(json.dumps(tools))

    def test_probe_skips_dead_and_missing(self):
        r = run(ROOT / "fanout.py", "Q?", "--tools", self.tmp / "tools.json", "--out", self.tmp / "o",
                "--ceiling", "3", "--probe-seconds", "3")
        s = json.loads((self.tmp / "o" / "summary.json").read_text())
        self.assertEqual(s["results"]["fast"]["status"], "done")
        self.assertIn("dead", s["skipped"]); self.assertIn("missing", s["skipped"])

    def test_ceiling_keeps_partial_answer(self):
        r = run(ROOT / "fanout.py", "Q?", "--tools", self.tmp / "tools.json", "--out", self.tmp / "p",
                "--ceiling", "3", "--no-probe")
        s = json.loads((self.tmp / "p" / "summary.json").read_text())
        self.assertEqual(s["results"]["slow"]["status"], "partial")
        self.assertIn("half an answer", (self.tmp / "p" / "slow.txt").read_text())
        self.assertEqual(s["results"]["missing"]["status"], "not installed")

    def test_unsafe_tool_name_is_refused(self):
        (self.tmp / "bad.json").write_text(json.dumps({"../x": [PY, "-c", "print(1)", "{prompt}"]}))
        r = run(ROOT / "fanout.py", "Q?", "--tools", self.tmp / "bad.json", "--out", self.tmp / "b", "--no-probe")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not a safe file name", r.stderr)
        self.assertFalse((self.tmp / "b" / "summary.json").exists())

    def test_question_from_file_and_leading_dash(self):
        (self.tmp / "q.txt").write_text("-a question that starts with a dash")
        r = run(ROOT / "fanout.py", "--question-file", self.tmp / "q.txt", "--tools", self.tmp / "tools.json",
                "--out", self.tmp / "f", "--ceiling", "3", "--no-probe")
        self.assertIn("answer to: -a question", (self.tmp / "f" / "fast.txt").read_text())
        r = run(ROOT / "fanout.py", "--tools", self.tmp / "tools.json", "--out", self.tmp / "d",
                "--ceiling", "3", "--no-probe", "--", "-dash first")
        self.assertIn("answer to: -dash first", (self.tmp / "d" / "fast.txt").read_text())

    def test_stdin_when_template_has_no_prompt_placeholder(self):
        tools = {"reader": [PY, "-c", "import sys; print('got: ' + sys.stdin.read())"],
                 "fast": [PY, "-c", "import sys; print(sys.argv[1])", "{prompt}"]}
        (self.tmp / "t2.json").write_text(json.dumps(tools))
        run(ROOT / "fanout.py", "long question", "--tools", self.tmp / "t2.json", "--out", self.tmp / "s",
            "--ceiling", "3", "--no-probe")
        self.assertIn("got: long question", (self.tmp / "s" / "reader.txt").read_text())

    def test_each_tool_runs_in_a_fresh_work_folder(self):
        tools = {"writer": [PY, "-c", "import os; open('touched.txt','w').write('x'); print(os.getcwd())", "{prompt}"],
                 "fast": [PY, "-c", "print('ok')", "{prompt}"]}
        (self.tmp / "t3.json").write_text(json.dumps(tools))
        launch = self.tmp / "launch"; launch.mkdir()
        run(ROOT / "fanout.py", "Q", "--tools", self.tmp / "t3.json", "--out", self.tmp / "w",
            "--ceiling", "3", "--no-probe", cwd=launch)
        self.assertTrue((self.tmp / "w" / "work-writer" / "touched.txt").exists())
        self.assertFalse((launch / "touched.txt").exists())


class ProvenanceTest(unittest.TestCase):
    def test_single_source_and_conflicts(self):
        d = Path(tempfile.mkdtemp())
        (d / "a.txt").write_text("- The tool became generally available in May 2025 for everyone.\n- Only model A says this long sentence here.\n")
        (d / "b.txt").write_text("The tool became generally available in June 2025 for everyone.\n")
        r = run(ROOT / "provenance.py", d)
        self.assertEqual(r.returncode, 0, r.stderr)
        report = (d / "provenance.md").read_text()
        self.assertIn("Said by one source only", report)
        self.assertIn("June", report.split("Same claim, different numbers")[1])

    def test_words_are_unicode_aware(self):
        sys.path.insert(0, str(ROOT))
        import provenance
        self.assertEqual(provenance.words("Modèle corrélé, Größe"), {"modèle", "corrélé", "größe"})


class NeffTest(unittest.TestCase):
    def test_formula_and_ceiling(self):
        sys.path.insert(0, str(ROOT))
        import neff
        self.assertAlmostEqual(neff.n_eff(10, 0.5), 10 / 5.5)
        self.assertLess(neff.n_eff(1000, 0.5), 2.0)
        self.assertEqual(neff.n_eff(4, 0.0), 4)

    def test_rejects_bad_inputs(self):
        sys.path.insert(0, str(ROOT))
        import neff
        for n, rho in ((0, 0.5), (3, 1.0), (3, -0.1), (3, 1.5)):
            with self.assertRaises(ValueError):
                neff.n_eff(n, rho)

    def test_demo_runs(self):
        r = run(ROOT / "neff.py", "--demo")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("independent opinions", r.stdout)

    def test_perfectly_correlated_items_do_not_crash(self):
        d = Path(tempfile.mkdtemp())
        (d / "r.csv").write_text("item,a,b\nq1,1,1\nq2,0,0\nq3,1,1\nq4,0,0\n")
        r = run(ROOT / "neff.py", d / "r.csv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("worth one opinion", r.stdout)


class CrossingsTest(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT))
        import crossings
        self.crossings = crossings
        self.check = crossings.check
        self.ok = {"record_id": "r", "person": "P01", "level_from": "chat", "level_to": "safe_agentic_environment",
                   "materials_sent": "2026-09-08", "completed": True, "assisted": False,
                   "artefact": {"type": "folder", "date": "2026-09-09", "produced_by_agent": True}}

    def test_valid_record(self):
        self.assertEqual(self.check(dict(self.ok)), [])

    def test_installation_is_not_a_crossing(self):
        r = dict(self.ok, artefact={"type": "screenshot", "produced_by_agent": False})
        self.assertTrue(any("produced_by_agent" in p for p in self.check(r)))

    def test_skip_must_be_recorded(self):
        r = dict(self.ok, level_to="agent_on_own_computer")
        self.assertTrue(any("skipped" in p for p in self.check(r)))
        r["skipped"] = ["safe_agentic_environment"]
        self.assertEqual(self.check(r), [])

    def test_skip_must_be_exact(self):
        r = dict(self.ok, level_to="agent_on_own_computer", skipped=[])
        self.assertTrue(any("skipped" in p for p in self.check(r)))
        r["skipped"] = ["agent_on_own_computer"]
        self.assertTrue(any("skipped" in p for p in self.check(r)))
        self.assertTrue(any("skipped" in p for p in self.check(dict(self.ok, skipped=["safe_agentic_environment"]))))

    def test_names_refused(self):
        for name in ("Jane", "Peter Smith", "P", "PX1", "p07"):
            self.assertTrue(any("pseudonymous" in p for p in self.check(dict(self.ok, person=name))), name)
        self.assertEqual(self.check(dict(self.ok, person="P123")), [])

    def test_booleans_must_be_real(self):
        self.assertTrue(any("completed" in p for p in self.check(dict(self.ok, completed="yes"))))
        self.assertTrue(any("assisted" in p for p in self.check(dict(self.ok, assisted=1))))
        r = dict(self.ok, artefact={"type": "folder", "produced_by_agent": "no"})
        self.assertTrue(any("produced_by_agent" in p for p in self.check(r)))

    def test_invalid_dates_are_rejections_not_exceptions(self):
        self.assertTrue(any("materials_sent" in p for p in self.check(dict(self.ok, materials_sent="8 Sept"))))
        r = dict(self.ok, artefact={"type": "folder", "date": "yesterday", "produced_by_agent": True})
        self.assertTrue(any("artefact.date" in p for p in self.check(r)))
        self.assertTrue(any("materials_sent" in p for p in self.check(dict(self.ok, materials_sent=None))))

    def test_unknown_keys_rejected(self):
        self.assertTrue(any("unknown fields" in p for p in self.check(dict(self.ok, name="Jane Doe"))))

    def test_stop_needs_own_words(self):
        r = dict(self.ok, completed=False)
        self.assertTrue(any("stop_reason_own_words" in p for p in self.check(r)))

    def test_level_four_needs_two_tools(self):
        r = dict(self.ok, level_from="agent_on_own_computer", level_to="orchestrated_work")
        self.assertTrue(any("level-4" in p for p in self.check(r)))
        r["multi_model"] = {"asked": ["claude", "codex"], "answered": ["claude"]}
        self.assertTrue(any("level-4" in p for p in self.check(r)))
        r["multi_model"] = {"asked": ["claude", "codex"], "answered": ["claude", "codex"]}
        self.assertEqual(self.check(r), [])

    def test_optional_implementation_fields(self):
        r = dict(self.ok, interface_version="agent 2.1", operating_system="macOS 15", network_access=False,
                 permission_mode="plan", policy_constraint="none", acceptance_decision="accept")
        self.assertEqual(self.check(r), [])
        self.assertTrue(any("acceptance_decision" in p for p in self.check(dict(self.ok, acceptance_decision="ok"))))
        self.assertTrue(any("network_access" in p for p in self.check(dict(self.ok, network_access="no"))))

    def test_schema_and_checker_agree(self):
        schema = json.loads((ROOT / "crossings.schema.json").read_text())
        self.assertEqual(set(schema["properties"]), set(self.crossings.ALLOWED))
        self.assertEqual(set(schema["required"]), set(self.crossings.REQUIRED))
        self.assertEqual(schema["properties"]["level_from"]["enum"], list(self.crossings.LEVELS))
        self.assertEqual(schema["properties"]["artefact"]["properties"]["type"]["enum"], list(self.crossings.ARTEFACTS))
        self.assertEqual(schema["properties"]["acceptance_decision"]["enum"], list(self.crossings.DECISIONS))
        self.assertFalse(schema["additionalProperties"])

    def test_malformed_lines_are_rejected_not_crashes(self):
        d = Path(tempfile.mkdtemp())
        (d / "rec.jsonl").write_text(json.dumps(self.ok) + "\n\"just a string\"\n{not json}\n" + json.dumps(dict(self.ok, record_id="r2")) + "\n")
        r = run(ROOT / "crossings.py", d / "rec.jsonl")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("2 of 4 records accepted", r.stdout)
        self.assertNotIn("Traceback", r.stderr)

    def test_demo(self):
        r = run(ROOT / "crossings.py", "--demo")
        self.assertIn("2 of 4 records accepted", r.stdout)


class SafetyConfigTest(unittest.TestCase):
    def test_configs_parse(self):
        json.loads((ROOT / "safety" / "claude-settings.example.json").read_text())
        if sys.version_info >= (3, 11):
            import tomllib
            tomllib.loads((ROOT / "safety" / "codex-config.example.toml").read_text())


class JsonlLogTest(unittest.TestCase):
    def test_demo_writes_three_events(self):
        r = run(ROOT / "jsonl_log.py", "--demo")
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = [json.loads(l) for l in r.stdout.splitlines() if l.strip()]
        self.assertEqual(len(lines), 3)
        self.assertTrue(all("ts" in e and "event" in e for e in lines))


if __name__ == "__main__":
    unittest.main()
