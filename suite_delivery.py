"""Install reviewed GPL delivery scripts in an existing standalone Zen Suite app."""
import base64
import hashlib
import json
from pathlib import Path
import plistlib
import re

WORKFLOW = ".github/workflows/build.yml"
AUTOMATION = ".github/workflows/automation.yml"
PLUGIN = ".github/workflows/plugin.yml"
REGISTRY = ".github/workflows/registry.yml"
WORKFLOWS = (WORKFLOW, AUTOMATION, PLUGIN, REGISTRY)
FILES = (*WORKFLOWS, "ci/paired.py", "ci/plugin_parallel.py", "ci/sign-plugin.sh", "Tests/test_delivery.py",
         "ci/README.md", "ci/delivery.py", "ci/reuse.py", "ci/feed.sh", "ci/sign.sh", "ci/notarize.sh", "ci/verify.swift")
# Hash the allowlist, not a moving branch or unrelated app sources.
PIN = "5efc7f7caa97fbf8f474e6fc79efc290a96145c8ae2a5d8b13e0bceae72753f4"
GPL = "3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986"
STARTER = Path(__file__).resolve().parent / "Starter"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprint(files):
    digest = hashlib.sha256()
    for name in FILES:
        digest.update(name.encode() + b"\0" + hashlib.sha256(files[name]).digest())
    return digest.hexdigest()


def enroll(root, source, *, sdk=None, workflows=None):
    root = root.expanduser().resolve(strict=True)
    source = source.expanduser().resolve() if source else root.parent / "ShelfZen"
    for rel in (*FILES, "release.py", "README.md", "Info.plist", "ZenApp.json", "NOTICE", "LICENSE"):
        target = root / rel
        require(target.resolve() == target and not target.is_symlink(), f"Unexpected link: {rel}")
    require(not any((root / path).exists() for path in WORKFLOWS[1:]),
            "Review existing automation before enrollment.")
    require(not (root / "ci").exists() and not (root / "Tests/test_delivery.py").exists(),
            "Review existing delivery files before enrollment.")
    require((root / WORKFLOW).read_bytes() == (STARTER / WORKFLOW).read_bytes(),
            "Custom workflow detected. Review it manually.")
    spec = json.loads((root / "ZenApp.json").read_text())
    info = plistlib.loads((root / "Info.plist").read_bytes())
    name = spec.get("product", "")
    require(re.fullmatch(r"[A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)*Zen", name), "Invalid product name")
    slug = re.sub(r"(?<!^)(?=[A-Z])", "-", name).lower()
    repo = "thezensuite/" + slug
    require(spec.get("repository") == repo and spec.get("module") == name + "Module"
            and spec.get("bundleID") == info.get("CFBundleIdentifier")
            == "com.thezensuite." + name and info.get("CFBundleName") == name
            and info.get("SUFeedURL") == f"https://github.com/{repo}/releases/latest/download/appcast.xml",
            "Expected a standard Zen Suite app with one original feed.")
    require(hashlib.sha256((root / "LICENSE").read_bytes()).hexdigest() == GPL
            and "SPDX-License-Identifier: GPL-3.0-only" in (root / "NOTICE").read_text(),
            "Delivery scripts are only for GPL-3.0-only suite products.")
    version = info.get("CFBundleShortVersionString", "")
    require(re.fullmatch(r"(?:0|[1-9][0-9]*)(?:[.](?:0|[1-9][0-9]*)){2}", version)
            and version != "0.0.0" and int(info.get("CFBundleVersion", 0)) > 0
            and spec.get("symbol") != "starter" and "updates" in spec.get("capabilities", [])
            and len(base64.b64decode(info.get("SUPublicEDKey", ""), validate=True)) == 32
            and all(info.get(k) is True for k in ("SURequireSignedFeed",
                    "SURequireFeedBundleIdentifier", "SUVerifyUpdateBeforeExtraction")),
            "Verify the first stable release, product icon and signed feed before enrollment.")
    release = (root / "release.py").read_text()
    marker = "    args = parser.parse_args()"
    require(release.count(marker) == 1 and "UNIVERSAL = True" in release
            and f'REPO = "{repo}"' in release and f'APP = "{name}"' in release,
            "Review the app's release script and architecture.")
    readme = (root / "README.md").read_text()
    start = "## Release on Apple silicon\n"
    end = "## Standalone app and library\n"
    require(readme.count(start) == readme.count(end) == 1 and readme.index(start) < readme.index(end),
            "Review the release instructions manually.")
    starter_doc = (STARTER / "README.md").read_text().replace("com.thezensuite.StarterZen", spec["bundleID"])
    standard = starter_doc.split(start, 1)[1].split(end, 1)[0]
    bootstrap = standard.split("After the first stable release of a GPL")[0]
    existing = readme.split(start, 1)[1].split(end, 1)[0]
    require(existing.strip() in (standard.strip(), bootstrap.strip()),
            "Preserve custom release instructions manually.")
    files = {rel: (source / rel).read_bytes() for rel in FILES}
    require(fingerprint(files) == PIN, "Unexpected delivery files. Check the reviewed ShelfZen revision.")
    # A new product needs a host catalog entry and a reviewed signer allowlist.
    # Never silently enroll it against ShelfZen's product-specific revisions.
    for label, revision in (("SDK", sdk), ("workflows", workflows)):
        require(re.fullmatch("[0-9a-f]{40}", revision or ""), f"Supply the reviewed {label} commit SHA.")
    for path in WORKFLOWS:
        text = files[path].decode().replace("shelf-zen", slug).replace("ShelfZen", name)
        text = re.sub(r"(thezensuite/zen-workflows/[^@\s]+@)[0-9a-f]{40}", r"\g<1>" + workflows, text)
        text = re.sub(r"(repository: thezensuite/zen-suite\s+ref: )[0-9a-f]{40}", r"\g<1>" + sdk, text)
        files[path] = text.encode()
    worker = files["ci/paired.py"].decode()
    worker, count = re.subn(r'^SDK = "[0-9a-f]{40}"$', f'SDK = "{sdk}"', worker, flags=re.MULTILINE)
    require(count == 1, "Expected one pinned plugin SDK.")
    files["ci/paired.py"] = worker.encode()
    # Write the workflow last. No Git, network, signing identity or keychain access.
    (root / "ci").mkdir()
    for rel in FILES[1:]:
        target = root / rel
        with target.open("xb") as out:
            out.write(files[rel])
        if rel.endswith(".sh"):
            target.chmod(0o755)
    guard = '    require(not args.publish, "Use the manual release workflow. See ci/README.md.")'
    (root / "release.py").write_text(release.replace(marker, marker + "\n" + guard))
    instructions = "\nSee [verified delivery](ci/README.md). Product merges request signed rehearsals. Publication requires approval.\n\n"
    (root / "README.md").write_text(readme.replace(start + existing + end, start + instructions + end))
    (root / WORKFLOW).write_bytes(files[WORKFLOW])
    print(f"Prepared paired delivery for {repo}. Review the diff and run Tests/test_delivery.py.")
