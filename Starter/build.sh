#!/bin/bash
set -euo pipefail
export LC_ALL=C
cd "$(dirname "$0")"
name=StarterZen
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
app="$stage/image/$name.app"
mkdir -p "$app/Contents/"{MacOS,Resources} "$stage/AppIcon.iconset" dist
cp Info.plist "$app/Contents"
swift build -c release
cp "$(swift build -c release --show-bin-path)/$name" "$app/Contents/MacOS/$name"
sparkle=$(find .build/artifacts -type d -name Sparkle.xcframework -print -quit)
test -n "$sparkle"
mkdir -p "$app/Contents/Frameworks"
ditto "$sparkle/macos-arm64_x86_64/Sparkle.framework" "$app/Contents/Frameworks/Sparkle.framework"
cp "$(dirname "$sparkle")/LICENSE" "$app/Contents/Resources/Sparkle-LICENSE.txt"
cp Resources/MenuBarTemplate*.png "$app/Contents/Resources/"
for s in 16 32 128 256 512; do
    sips -z "$s" "$s" Resources/AppIcon.png --out "$stage/AppIcon.iconset/icon_${s}x${s}.png" >/dev/null
    sips -z "$((s*2))" "$((s*2))" Resources/AppIcon.png --out "$stage/AppIcon.iconset/icon_${s}x${s}@2x.png" >/dev/null
done
iconutil -c icns "$stage/AppIcon.iconset" -o "$app/Contents/Resources/AppIcon.icns"
xattr -cr "$app"
codesign --force --sign "${SIGN_IDENTITY:--}" "$app"
codesign --verify --deep --strict "$app"
ln -s /Applications "$stage/image/Applications"
version=$(plutil -extract CFBundleShortVersionString raw Info.plist)
name="StarterZen-$version-$(uname -m).dmg"
hdiutil create -quiet -volname StarterZen -srcfolder "$stage/image" -format UDZO "$stage/$name"
hdiutil verify -quiet "$stage/$name"
mv "$stage/$name" dist/
if [[ -e dist/StarterZen.app ]]; then mv dist/StarterZen.app "$stage/old.app"; fi
mv "$app" dist/
(cd dist && shasum -a 256 "$name" > "$name.sha256")
