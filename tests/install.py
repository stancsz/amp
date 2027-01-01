"""Offline installation and migration tests using disposable homes."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("amp_installer", ROOT / "tools/install.py")
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class Installation(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.home = self.base / "home with spaces"
        self.binary = self.base / installer.EXE
        self.binary.write_bytes(b"new executable fixture")
        self.paths = installer.targets(self.home)
        self.bundle = self.base / "bundle"
        self.bundle.mkdir()
        (self.bundle / "SKILL.md").write_text("name: amp\nnew skill\n", encoding="utf8")
        self.addCleanup(patch.stopall)
        patch.object(installer, "validate_binary", return_value="amp fixture").start()
        patch.object(installer, "ROOT", self.base).start()
        shutil.copytree(self.bundle, self.base / "skills/amp")
        for name in installer.COMPANIONS:
            shutil.copytree(ROOT / "skills" / name, self.base / "skills" / name)

    def test_preserves_custom_companion(self):
        installer.install(self.home, self.binary)
        (self.paths["project-goals"] / "SKILL.md").write_text("personal", encoding="utf8")
        before = self.state()
        with self.assertRaisesRegex(ValueError, "project-goals"):
            installer.install(self.home, self.binary, True)
        self.assertEqual(before, self.state())

    def legacy(self):
        binary, skill, hooks = (self.paths[k] for k in ("binary", "skill", "hooks"))
        binary.parent.mkdir(parents=True)
        binary.write_bytes(b"old executable")
        (skill / "scripts").mkdir(parents=True)
        (skill / "SKILL.md").write_text("legacy skill", encoding="utf8")
        for name in set(installer.EVENTS.values()):
            (skill / "scripts" / name).write_text("legacy script", encoding="utf8")
        patch.object(installer, "LEGACY", installer.normalized_files(skill)).start()
        hooks.parent.mkdir(parents=True)
        groups = {}
        for event, name in installer.EVENTS.items():
            script = skill / "scripts" / name
            argv = [sys.executable, "-I", "-B", str(script)]
            if event == "PostToolUse":
                argv += ["--mode", "detect"]
            command = subprocess.list2cmdline(argv) if os.name == "nt" else __import__("shlex").join(argv)
            groups[event] = [{"hooks": [dict(type="command", command=command,
                                            timeout=150 if event == "PostToolUse" else 10,
                                            statusMessage="AMP " + event)]}]
        groups["Stop"][0]["hooks"].append(dict(type="command", command="personal-tool"))
        hooks.write_text(json.dumps({"hooks": groups, "other": "keep"}), encoding="utf8")
        (hooks.parent / "config.toml").write_text("[features]\nhooks = true\n", encoding="utf8")

    def state(self):
        return {key: installer.fingerprint(path) for key, path in self.paths.items()}

    def test_clean_repeat_restore(self):
        before = self.state()
        backup = installer.install(self.home, self.binary)
        self.assertIsNotNone(backup)
        self.assertFalse(self.paths["hooks"].exists())
        self.assertIsNone(installer.install(self.home, self.binary, True))
        with self.assertRaises(ValueError):
            installer.install(self.home, self.binary)
        installer.restore(self.home, backup)
        self.assertEqual(self.state(), before)

    def test_migrate_and_independent_restore(self):
        self.legacy()
        before = self.state()
        config = (self.home / ".codex/config.toml").read_bytes()
        backup = installer.install(self.home, self.binary, True)
        data = json.loads(self.paths["hooks"].read_bytes())
        self.assertEqual(data, {"hooks": {"Stop": [{"hooks": [dict(type="command", command="personal-tool")]}]},
                                "other": "keep"})
        self.assertEqual((self.home / ".codex/config.toml").read_bytes(), config)
        self.assertIsNone(installer.install(self.home, self.binary, True))
        subprocess.run([sys.executable, "-B", str(backup / "restore.py")], check=True)
        self.assertEqual(self.state(), before)

    def test_customized_skill_or_hook_refused(self):
        self.legacy()
        self.paths["skill"].joinpath("personal.md").write_text("keep", encoding="utf8")
        before = self.state()
        with self.assertRaisesRegex(ValueError, "Customized"):
            installer.install(self.home, self.binary, True)
        self.assertEqual(self.state(), before)
        self.paths["skill"].joinpath("personal.md").unlink()
        data = json.loads(self.paths["hooks"].read_bytes())
        data["hooks"]["Stop"][0]["hooks"][0]["command"] += " --custom"
        self.paths["hooks"].write_text(json.dumps(data), encoding="utf8")
        before = self.state()
        with self.assertRaisesRegex(ValueError, "Customized AMP hook"):
            installer.install(self.home, self.binary, True)
        self.assertEqual(self.state(), before)

    def test_failed_replacement_rolls_back(self):
        self.legacy()
        before = self.state()
        rename = Path.rename

        # Fail both detachment and placement for each affected target.
        for target in ("displaced-hooks", "displaced-binary", "displaced-skill",
                       installer.EXE, "amp", "hooks.json"):
            with self.subTest(target=target):
                failed = False

                def fail_once(source, destination):
                    nonlocal failed
                    if not failed and destination.name == target:
                        failed = True
                        raise OSError("injected failure")
                    if source.name == "displaced-hooks":
                        for key in ("binary", "skill"):
                            self.assertEqual(installer.fingerprint(self.paths[key]), before[key])
                    return rename(source, destination)

                with patch.object(Path, "rename", fail_once):
                    with self.assertRaisesRegex(OSError, "injected failure"):
                        installer.install(self.home, self.binary, True)
                self.assertEqual(self.state(), before)

    def test_ambiguous_hook_file_refused_without_changes(self):
        self.legacy()
        self.paths["hooks"].write_bytes(b'{"hooks": {}, "hooks": {}}')
        before = self.state()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            installer.install(self.home, self.binary, True)
        self.assertEqual(self.state(), before)

    def test_clean_install_does_not_copy_personal_hooks(self):
        hooks = self.paths["hooks"]
        hooks.parent.mkdir(parents=True)
        personal = b'{"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "personal"}]}]}}'
        hooks.write_bytes(personal)
        backup = installer.install(self.home, self.binary)
        self.assertEqual(hooks.read_bytes(), personal)
        self.assertFalse((backup / "hooks").exists())
        self.assertNotIn("hooks", json.loads((backup / "manifest.json").read_bytes())["before"])
        hooks.write_bytes(personal + b"\n")
        installer.restore(self.home, backup)
        self.assertEqual(hooks.read_bytes(), personal + b"\n")

    def test_installed_probe_failure_rolls_back(self):
        self.legacy()
        before = self.state()
        def probe(path):
            if path == self.paths["binary"]:
                raise ValueError("installed probe failed")
            return "amp fixture"
        with patch.object(installer, "validate_binary", side_effect=probe):
            with self.assertRaisesRegex(ValueError, "installed probe failed"):
                installer.install(self.home, self.binary, True)
        self.assertEqual(self.state(), before)

    def test_personal_instructions_are_flagged_and_preserved(self):
        from contextlib import redirect_stdout
        from io import StringIO
        path = self.home / ".codex/AGENTS.md"
        path.parent.mkdir(parents=True)
        path.write_text("Use amp task and amp swarm for every task.", encoding="utf8")
        output = StringIO()
        with redirect_stdout(output):
            installer.install(self.home, self.binary)
        self.assertIn(str(path), output.getvalue())
        self.assertEqual(path.read_text(encoding="utf8"), "Use amp task and amp swarm for every task.")

    def test_restore_refuses_later_changes(self):
        self.legacy()
        backup = installer.install(self.home, self.binary, True)
        self.paths["hooks"].write_text('{"hooks": {}, "personal": true}', encoding="utf8")
        before = self.state()
        with self.assertRaisesRegex(ValueError, "changed since migration"):
            installer.restore(self.home, backup)
        self.assertEqual(self.state(), before)


class RealBinary(unittest.TestCase):
    def test_offline_contract_and_clean_install(self):
        binary = Path(os.environ.get("AMP_BIN", ROOT / "target/debug" / installer.EXE)).resolve()
        installer.validate_binary(binary)
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp).resolve()
            backup = installer.install(home, binary)
            paths = installer.targets(home)
            installer.validate_binary(paths["binary"])
            entry = paths["skill"] / "SKILL.md"
            default, ondemand = entry.read_text(encoding="utf8").split("## On-demand skills")
            self.assertIn("](../continuous-improvement/SKILL.md)", default)
            for name in ("design-principles", "project-goals", "empirical-research"):
                self.assertIn(f"](../{name}/SKILL.md)", ondemand)
            expected = {entry}
            for name in installer.COMPANIONS:
                link = f"../{name}/SKILL.md"
                self.assertIn(f"]({link})", entry.read_text(encoding="utf8"))
                companion = (entry.parent / link).resolve()
                self.assertIn(f"\nname: {name}\n", companion.read_text(encoding="utf8"))
                expected.add(companion)
            self.assertEqual(set((home / ".agents/skills").rglob("SKILL.md")), expected)
            self.assertFalse(paths["hooks"].exists())
            subprocess.run([sys.executable, "-B", str(ROOT / "tests/solo.py"),
                            "--bin", str(paths["binary"]), "--skill", str(paths["skill"] / "SKILL.md")],
                           stdout=subprocess.PIPE, check=True)
            self.assertIsNone(installer.install(home, binary, True))
            subprocess.run([sys.executable, "-B", str(backup / "restore.py")], check=True)
            self.assertFalse(installer.targets(home)["binary"].exists())


if __name__ == "__main__":
    unittest.main()
