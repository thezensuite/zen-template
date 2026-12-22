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
exe="$app/Contents/MacOS/$name"
for arch in arm64 x86_64; do
    swift build -c release --arch "$arch"
    bin=$(swift build -c release --arch "$arch" --show-bin-path)
    cp "$bin/$name" "$stage/$arch"
done
lipo -create "$stage/arm64" "$stage/x86_64" -output "$exe"
for arch in arm64 x86_64; do
    lipo "$exe" -verify_arch "$arch"
done
res="$app/Contents/Resources"
install -m 0644 LICENSE "$res/LICENSE.txt"
if [[ -f NOTICE ]]; then install -m 0644 NOTICE "$res/NOTICE.txt"; fi
cat .build/checkouts/zen-kit/LICENSE > "$res/ZenKit-LICENSE.txt"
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
codesign --verify --deep --all-architectures --strict "$app"
ln -s /Applications "$stage/image/Applications"
version=$(plutil -extract CFBundleShortVersionString raw Info.plist)
name="StarterZen-$version.dmg"
hdiutil create -quiet -volname StarterZen -srcfolder "$stage/image" -format UDZO "$stage/$name"
hdiutil verify -quiet "$stage/$name"
mv "$stage/$name" dist/
if [[ -e dist/StarterZen.app ]]; then mv dist/StarterZen.app "$stage/old.app"; fi
mv "$app" dist/
(cd dist && shasum -a 256 "$name" > "$name.sha256")
