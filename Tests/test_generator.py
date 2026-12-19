import base64
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import sparkle_key


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)

    def invoke(self, *args, success=True):
        result = subprocess.run([str(ROOT / "zen"), "create", *args], text=True,
                                capture_output=True, cwd=self.directory)
        self.assertEqual(result.returncode == 0, success, result.stderr)
        return result

    def check_module(self, app, spec):
        product = spec["product"]
        module = product + "Module"
        self.assertEqual(spec["module"], module)
        manifest = (app / "Package.swift").read_text()
        self.assertIn(f'.library(name: "{module}", targets: ["{module}"])', manifest)
        self.assertIn(f'name: "{product}Core"', manifest)
        self.assertIn(f"ZenApplication.run({module}())", (app / "Sources/Launcher/main.swift").read_text())
        descriptor = (app / "Sources/App/Module.swift").read_text()
        self.assertIn(f"public struct {module}: ZenModule", descriptor)
        self.assertIn(f'public let id = "{spec["bundleID"]}"', descriptor)

    def test_identity_and_lock(self):
        self.invoke("SnapZen")
        app = self.directory / "SnapZen"
        spec = json.loads((app / "ZenApp.json").read_text())
        info = plistlib.loads((app / "Info.plist").read_bytes())
        self.check_module(app, spec)
        self.assertEqual(spec["repository"], "thezensuite/snap-zen")
        self.assertEqual(info["CFBundleName"], "SnapZen")
        self.assertEqual(info["CFBundleIdentifier"], "com.thezensuite.SnapZen")
        self.assertEqual(info["CFBundleIdentifier"], spec["bundleID"])
        self.assertEqual(info["SUFeedURL"], "https://github.com/thezensuite/snap-zen/releases/latest/download/appcast.xml")
        self.assertIn("--account com.thezensuite.SnapZen", (app / "README.md").read_text())
        self.assertFalse(info["SUPublicEDKey"])
        self.assertFalse(info["SUEnableAutomaticChecks"])
        self.assertFalse(info["SUAutomaticallyUpdate"])
        self.assertNotIn("accessibility", spec["capabilities"])
        self.assertNotIn("updates", spec["capabilities"])
        self.assertFalse((app / ".git").exists())
        self.assertFalse((app / ".build").exists())
        self.assertTrue((app / ".github/workflows/build.yml").is_file())
        lock = json.loads((app / "Package.resolved").read_text())
        kit = next(pin for pin in lock["pins"] if pin["identity"] == "zen-kit")
        self.assertEqual(kit["location"], "https://github.com/thezensuite/zen-kit.git")
        self.assertEqual(lock["originHash"], hashlib.sha256((app / "Package.swift").read_bytes()).hexdigest())
        for entry in ("build.sh", "release.py", "sign-release.sh", "Tests/Live/smoke.sh"):
            self.assertTrue(os.access(app / entry, os.X_OK), entry)
        for file in app.rglob("*"):
            if file.is_file() and file.suffix != ".png":
                self.assertNotIn("StarterZen", file.read_text(), file)
                self.assertNotIn("starter-zen", file.read_text(), file)

    def test_compatibility_and_ci(self):
        self.invoke("SnapZen")
        app = self.directory / "SnapZen"
        self.assertIn('name: "ZenCompatibility"', (app / "Package.swift").read_text())
        workflow = (app / ".github/workflows/build.yml").read_text()
        for host in ("macos-15", "macos-26", "xcode-27"):
            self.assertIn(host, workflow)
        self.assertIn("on: [pull_request, workflow_dispatch]", workflow)
        self.assertRegex(workflow, r"thezensuite/zen-workflows/app-ci@[a-f0-9]{40}\s")
        self.assertIn("major: ${{ matrix.major }}", workflow)
        self.assertIn("arch: arm64", workflow)
        self.assertIn("ZenSnapshots/", workflow)
        self.assertNotIn("secrets.", workflow)
        self.assertIn("ZenCompatibility", (app / "Tests/SettingsTests/SettingsTests.swift").read_text())

    def test_owner_namespace(self):
        for owner, prefix in [("TheZenSuite", "com.thezensuite"), ("Other-Org", "io.github.other-org")]:
            self.invoke("SnapZen", "--owner", owner, "--output", owner)
            app = self.directory / owner
            spec = json.loads((app / "ZenApp.json").read_text())
            self.assertEqual(spec["bundleID"], prefix + ".SnapZen")
            self.check_module(app, spec)
            self.assertEqual(spec["repository"], owner + "/snap-zen")

    def test_generated_settings_references_match_each_os(self):
        self.invoke("SnapZen")
        refs = Path("Tests/References")
        expected = {f"{tab}-{theme}.png" for tab in ("primary", "system") for theme in ("light", "dark")}
        for suffix in ("", "macos-26", "macos-27"):
            with self.subTest(folder=suffix or "macos-15"):
                generated = self.directory / "SnapZen" / refs / suffix
                self.assertEqual({p.name for p in generated.glob("*.png")}, expected)
                for name in expected:
                    original = ROOT / "Starter" / refs / suffix / name
                    self.assertEqual((generated / name).read_bytes(), original.read_bytes(), name)

    def test_custom_project(self):
        self.invoke("CmdKZen", "--owner", "example-org", "--bundle-id", "org.example.cmdk",
                    "--tab", "Commands", "--output", "New App")
        app = self.directory / "New App"
        spec = json.loads((app / "ZenApp.json").read_text())
        info = plistlib.loads((app / "Info.plist").read_bytes())
        self.check_module(app, spec)
        self.assertEqual(spec["repository"], "example-org/cmd-k-zen")
        self.assertEqual(info["CFBundleIdentifier"], "org.example.cmdk")
        self.assertIn("/example-org/cmd-k-zen/", info["SUFeedURL"])
        self.assertIn('ZenTabs("Commands")', (app / "Sources/Features/Controls.swift").read_text())
        self.assertIn("**Commands**", (app / "Tests/E2E.md").read_text())
        self.assertIn('REPO = "example-org/cmd-k-zen"', (app / "release.py").read_text())

    def test_refuses_collisions(self):
        self.invoke("SnapZen")
        marker = self.directory / "SnapZen/README.md"
        marker.write_text("Preserve this")
        self.invoke("SnapZen", success=False)
        self.assertEqual(marker.read_text(), "Preserve this")

    def test_ci_never_provisions(self):
        with patch.dict(os.environ, {"CI": "true"}):
            result = self.invoke("SnapZen", "--sparkle-key", success=False)
        self.assertIn("local signing Mac", result.stderr)
        self.assertFalse((self.directory / "SnapZen").exists())

    def test_metadata_after_provisioning(self):
        self.invoke("SnapZen")
        root = self.directory / "SnapZen"
        login = Path.home() / "Library/Keychains/login.keychain-db"
        value = base64.b64encode(bytes(range(32))).decode()
        with patch.dict(os.environ, {"CI": "", "GITHUB_ACTIONS": ""}), \
                patch.object(subprocess, "run", side_effect=[
                    subprocess.CompletedProcess([], 0, f'    "{login}"', ""),
                    subprocess.CompletedProcess([], 0)]), \
                patch.object(sparkle_key, "public_key", return_value=value) as key:
            sparkle_key.provision(root)
            self.assertEqual(key.call_args.args[1], "com.thezensuite.SnapZen")
            with self.assertRaisesRegex(ValueError, "unprovisioned"):
                sparkle_key.provision(root)
            key.assert_called_once()
        info = plistlib.loads((root / "Info.plist").read_bytes())
        self.assertEqual(info["SUPublicEDKey"], value)
        self.assertFalse(info["SUEnableAutomaticChecks"])
        self.assertFalse(info["SUAutomaticallyUpdate"])
        self.assertEqual(json.loads((root / "ZenApp.json").read_text())["capabilities"], ["login", "updates"])

    def test_sparkle_keychain_boundaries(self):
        tool = self.directory / "generate_keys"
        tool.write_bytes(b"fixture")
        account = "com.thezensuite.SnapZen"
        command = [str(tool), "--account", account]
        value = base64.b64encode(bytes(range(32)))

        def result(status, out=b""):
            return subprocess.CompletedProcess([], status, out, b"")

        found = result(0, value + b"\n")
        missing = result(1, b"ERROR: No existing signing key found!\n")
        with patch.object(subprocess, "run") as run:
            with self.assertRaisesRegex(ValueError, "Unexpected Sparkle"):
                sparkle_key.public_key(tool, account)
            run.assert_not_called()
        with patch.object(sparkle_key, "TOOL_SHA256", hashlib.sha256(tool.read_bytes()).hexdigest()):
            with patch.object(subprocess, "run", return_value=found) as run:
                self.assertEqual(sparkle_key.public_key(tool, account), value.decode())
                run.assert_called_once_with(command + ["-p"], capture_output=True)
            with patch.object(subprocess, "run", side_effect=[missing, result(44), result(0), found]) as run:
                self.assertEqual(sparkle_key.public_key(tool, account), value.decode())
                self.assertEqual([call.args[0] for call in run.call_args_list],
                                 [command + ["-p"], ["/usr/bin/security", "find-generic-password", "-a", account],
                                  command, command + ["-p"]])
            for replies in ([result(1, b"Access denied")], [result(0, b"invalid")],
                            [missing, result(0)], [missing, result(1)]):
                with patch.object(subprocess, "run", side_effect=replies) as run:
                    with self.assertRaises(ValueError):
                        sparkle_key.public_key(tool, account)
                    self.assertNotIn(command, [call.args[0] for call in run.call_args_list])

    def test_refuses_symlink_destination(self):
        link = self.directory / "SnapZen"
        link.symlink_to(self.directory / "not-created")
        self.invoke("SnapZen", success=False)
        self.assertTrue(link.is_symlink())

    def test_invalid_inputs_leave_no_files(self):
        for args in [("Zen",), ("../HiZen",), ("snapZen",), ("CmdVZen",), ("SwitchZen",), ("AltTabZen",),
                     ("SnapZen", "--tab", "General"), ("SnapZen", "--tab", "System"),
                     ("SnapZen", "--owner", "owner/repo"), ("SnapZen", "--bundle-id", "dev.chanjeon.CmdVZen"),
                     ("SnapZen", "--bundle-id", "com.thezensuite.CmdVZen"),
                     ("SnapZen", "--bundle-id", "com.thezensuite.altTabZen"),
                     ("SnapZen", "--bundle-id", "com.thezensuite.SwitchZen"),
                     ("SnapZen", "--bundle-id", "com.thezensuite.BarZen")]:
            with self.subTest(args=args):
                self.invoke(*args, success=False)
        self.assertEqual(list(self.directory.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
