"""Exercise the reviewed delivery bundle in a disposable project with synthetic inputs."""
import base64
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def check(source):
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / "SnapZen"

        def run(*command):
            subprocess.run(command, cwd=app, check=True)

        subprocess.run([ROOT / "zen", "create", "SnapZen", "--output", app], check=True)
        shutil.copyfile(source / "LICENSE", app / "LICENSE")
        (app / "NOTICE").write_text("SPDX-License-Identifier: GPL-3.0-only\n")
        spec = app / "ZenApp.json"
        metadata = json.loads(spec.read_text())
        metadata.update(symbol="camera", capabilities=["login", "updates"])
        spec.write_text(json.dumps(metadata))
        plist = app / "Info.plist"
        info = plistlib.loads(plist.read_bytes())
        info["SUPublicEDKey"] = base64.b64encode(bytes(range(32))).decode()
        plist.write_bytes(plistlib.dumps(info, sort_keys=False))
        run(sys.executable, "-B", "-c", 'import release; release.bump(release.ROOT, "0.1.0")')
        original = plist.read_bytes()
        sdk, workflows = "a" * 40, "b" * 40
        run(ROOT / "zen", "enroll", app, "--source", source, "--sdk", sdk, "--workflows", workflows)
        assert original == plist.read_bytes()
        folder = app / ".github/workflows"
        for path in folder.glob("*.yml"):
            text = path.read_text()
            assert "thezensuite/snap-zen" in text and "ShelfZen" not in text and "shelf-zen" not in text
            if path.name != "registry.yml":
                assert "@" + workflows in text
            if path.name in ("build.yml", "plugin.yml"):
                assert "ref: " + sdk in text
        assert '"snap-zen"' in (folder / "registry.yml").read_text()
        assert f'SDK = "{sdk}"' in (app / "ci/paired.py").read_text()
        for script in (app / "ci").glob("*.sh"):
            run("bash", "-n", script)
        run(sys.executable, "-B", "Tests/test_delivery.py")
        run(sys.executable, "-B", "Tests/test_release.py")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(strict=True))
