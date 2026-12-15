import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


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

    def test_identity_and_lock(self):
        self.invoke("SnapZen")
        app = self.directory / "SnapZen"
        spec = json.loads((app / "ZenApp.json").read_text())
        info = plistlib.loads((app / "Info.plist").read_bytes())
        self.assertEqual(spec["repository"], "libreyn/snap-zen")
        self.assertEqual(info["CFBundleName"], "SnapZen")
        self.assertEqual(info["CFBundleIdentifier"], "io.github.libreyn.SnapZen")
        self.assertEqual(info["CFBundleIdentifier"], spec["bundleID"])
        self.assertFalse(info["SUPublicEDKey"])
        self.assertFalse(info["SUEnableAutomaticChecks"])
        self.assertFalse(info["SUAutomaticallyUpdate"])
        self.assertNotIn("accessibility", spec["capabilities"])
        self.assertNotIn("updates", spec["capabilities"])
        self.assertFalse((app / ".git").exists())
        self.assertFalse((app / ".build").exists())
        self.assertTrue((app / ".github/workflows/build.yml").is_file())
        lock = json.loads((app / "Package.resolved").read_text())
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
        self.assertIn("sw_vers -productVersion", workflow)
        self.assertIn("ZEN_SNAPSHOT_OUTPUT", workflow)
        self.assertIn("ZenCompatibility", (app / "Tests/SettingsTests/SettingsTests.swift").read_text())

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

    def test_refuses_symlink_destination(self):
        link = self.directory / "SnapZen"
        link.symlink_to(self.directory / "not-created")
        self.invoke("SnapZen", success=False)
        self.assertTrue(link.is_symlink())

    def test_invalid_inputs_leave_no_files(self):
        for args in [("Zen",), ("../HiZen",), ("snapZen",), ("CmdVZen",),
                     ("SnapZen", "--tab", "General"), ("SnapZen", "--tab", "System"),
                     ("SnapZen", "--owner", "owner/repo"), ("SnapZen", "--bundle-id", "dev.chanjeon.CmdVZen")]:
            with self.subTest(args=args):
                self.invoke(*args, success=False)
        self.assertEqual(list(self.directory.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
