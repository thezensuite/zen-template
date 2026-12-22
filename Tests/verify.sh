#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
./zen create SnapZen --output "$stage/SnapZen"
cd "$stage/SnapZen"
git init -q
git add -- .github .gitignore LICENSE Info.plist README.md Package.swift Package.resolved ZenApp.json \
    Resources Sources Tests build.sh sign-release.sh release.py
swift package resolve
git diff --exit-code -- Package.resolved
python3 -B Tests/verify_app.py
python3 -B Tests/test_release.py
for script in build.sh sign-release.sh Tests/Live/smoke.sh; do bash -n "$script"; done
swift test -j 2
swift test -c release -j 2
./build.sh
app=dist/SnapZen.app
codesign --verify --deep --all-architectures --strict "$app"
for arch in arm64 x86_64; do
    lipo "$app/Contents/MacOS/SnapZen" -verify_arch "$arch"
done
cmp LICENSE "$app/Contents/Resources/LICENSE.txt"
cmp .build/checkouts/zen-kit/LICENSE "$app/Contents/Resources/ZenKit-LICENSE.txt"
test -f dist/SnapZen-0.0.0.dmg
test -f "$app/Contents/Resources/AppIcon.icns"
test -f "$app/Contents/Resources/MenuBarTemplate@2x.png"
test -x "$app/Contents/Frameworks/Sparkle.framework/Sparkle"
test "$(plutil -extract CFBundleIdentifier raw "$app/Contents/Info.plist")" = com.thezensuite.SnapZen
(cd dist && LC_ALL=C shasum -a 256 -c *.sha256)
hdiutil verify -quiet dist/*.dmg
if [[ $# -gt 0 && "$1" == --smoke ]]; then
    python3 -c 'import subprocess; subprocess.run(["./Tests/Live/smoke.sh"], check=True, timeout=40)'
fi
echo "Verified the generated app, settings, framework, icon and DMG."
