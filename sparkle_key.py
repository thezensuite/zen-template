"""Bootstrap Sparkle only for a new app on its local signing Mac."""

import base64
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile


# Universal generate_keys from the Sparkle 2.11.0 SwiftPM archive pinned by ZenKit.
TOOL_SHA256 = "c37679f98d9121981cf7b2d18592fdc8b44931bffa604acf10c9e11791b6222e"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def public_key(tool, account):
    require(hashlib.sha256(tool.read_bytes()).hexdigest() == TOOL_SHA256,
            "Unexpected Sparkle signing tool. Check the pinned dependency.")
    cmd = [str(tool), "--account", account]
    lookup = subprocess.run([*cmd, "-p"], capture_output=True)
    if lookup.returncode:
        # A denied lookup, a locked keychain or a malformed item is not a new identity.
        require(lookup.returncode == 1 and
                (lookup.stdout + lookup.stderr).strip() == b"ERROR: No existing signing key found!",
                "Sparkle lookup failed. Check Keychain access.")
        metadata = subprocess.run(["/usr/bin/security", "find-generic-password", "-a", account],
                                  capture_output=True)
        require(metadata.returncode == 44, "Cannot confirm an unused Keychain account.")
        created = subprocess.run(cmd, capture_output=True)
        require(created.returncode == 0, "Sparkle key creation failed. Check Keychain access.")
        lookup = subprocess.run([*cmd, "-p"], capture_output=True)
    key = lookup.stdout.strip()
    require(lookup.returncode == 0 and not lookup.stderr and len(key) == 44
            and len(base64.b64decode(key, validate=True)) == 32, "Invalid Sparkle public key.")
    return key.decode("ascii")


def provision(root):
    require(not os.getenv("CI") and not os.getenv("GITHUB_ACTIONS"),
            "Use a local signing Mac or omit --sparkle-key.")
    manifest = root / "ZenApp.json"
    plist = root / "Info.plist"
    require(not manifest.is_symlink() and not plist.is_symlink(), "Expected regular project files.")
    app = json.loads(manifest.read_text())
    info = plistlib.loads(plist.read_bytes())
    account = app["bundleID"]
    require(account and account == info["CFBundleIdentifier"] and "sparkleSigningAccount" not in app
            and info["CFBundleShortVersionString"] == "0.0.0" and info["SUPublicEDKey"] == ""
            and "updates" not in app["capabilities"] and app["product"] != "StarterZen",
            "Expected a new, unprovisioned app.")
    require(info["SUFeedURL"] == f"https://github.com/{app['repository']}/releases/latest/download/appcast.xml"
            and all(info[k] is True for k in ("SURequireFeedBundleIdentifier", "SURequireSignedFeed",
                                              "SUVerifyUpdateBeforeExtraction")),
            "Check the update feed and signature verification settings.")
    default = subprocess.run(["/usr/bin/security", "default-keychain", "-d", "user"],
                             capture_output=True, text=True)
    path = default.stdout.strip().strip('"')
    require(default.returncode == 0 and Path(path) == Path.home() / "Library/Keychains/login.keychain-db",
            "Use the login Keychain as the default on the signing Mac.")
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        result = subprocess.run(["swift", "package", "--scratch-path", tmp,
                                 "--force-resolved-versions", "resolve"], cwd=root)
        require(result.returncode == 0, "Could not resolve the locked Swift dependencies.")
        tool = scratch / "artifacts/zen-kit/Sparkle/bin/generate_keys"
        info["SUPublicEDKey"] = public_key(tool, account)
    app["capabilities"].append("updates")
    plist.write_bytes(plistlib.dumps(info, sort_keys=False))
    manifest.write_text(json.dumps(app, indent=2) + "\n")
