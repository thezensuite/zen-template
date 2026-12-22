<p align="center"><img src="Resources/AppIcon.png" width="108" alt="StarterZen icon"></p>
<h1 align="center">StarterZen</h1>
<p align="center">A menu bar counter for macOS.</p>
<p align="center">macOS 14+ · English · MIT</p>

<!-- zen-downloads -->

## Use

Left-click the menu bar icon to open the counter. **Add One** increments the count. **Reset** starts again. Press Escape to close the panel. Press ⌘, from the panel or right-click the icon and choose **Settings…**.

**Actions** controls whether the count is visible. **System** contains launch at login and update settings. The starter needs no Accessibility permission. The counter resets on quit.

## Build and test

Use Xcode 15.4 or later. Run from the repository root.

```sh
swift test
swift test -c release
python3 -B Tests/test_release.py
./build.sh
```

The ad hoc signed app and disk image are in `dist/`. This build has no Apple notarization. See the [device E2E guide](Tests/E2E.md). The unit tests use synthetic data and invisible test windows. The live smoke check opens the actual panel and settings.

## macOS compatibility

Use ZenCompatibility for OS facts and read-only Accessibility checks. The sample counter works without permissions. Keep feature policies and fallback behavior in the app. Test permission loss and an unrecognized OS before enabling sensitive actions. The CI matrix checks macOS 15, 26 and 27. Use Tests/References on 15 and Tests/References/macos-N on other majors. Review synthetic renders before accepting new references. Replace the starter fixtures and exercise actual interactions separately.

## Development

Keep [ZenApp.json](ZenApp.json), `Info.plist` and the task tabs aligned. Follow the [ZenKit conventions](https://github.com/thezensuite/zen-kit/blob/0.2.0/DESIGN.md). After resolving packages run `python3 -B Tests/verify_app.py` from a Git checkout. For intended visual changes, run `ZEN_RECORD_SNAPSHOTS=1 swift test --filter SettingsTests`, review the images and rerun `swift test`.

## Release on Apple silicon

1. Replace the starter feature. Edit `Resources/Icon.json`, regenerate assets with `swift .build/checkouts/zen-kit/Sources/ZenIcons/main.swift Resources` and set a unique symbol name in `ZenApp.json`.
2. Verify your repository, origin and bundle ID. Run `swift build`. On the signing Mac, use the SwiftPM artifact's `bin/generate_keys --account com.thezensuite.StarterZen -p` to compare the public key with `SUPublicEDKey`. Generation with `--sparkle-key` already sets the public key and the `updates` capability. If both are absent on a new product and the account is confirmed unused, create the key once without `-p` and add the public value and capability. Keep the private key in Keychain. Stop on any mismatch or access error. Set `SUEnableAutomaticChecks` and `SUAutomaticallyUpdate` to true when desired. Keep the feed verification flags enabled.
3. Commit on a feature branch containing the latest remote main. Keep the download marker above until the first release. Rehearse locally with `./release.py minor`. The first minor release advances 0.0.0 to 0.1.0.
4. When approved, run `./release.py minor --publish --notes /path/to/notes.md` with English notes. The script verifies the signed candidate, waits for CI, checks the draft, advances main, publishes and verifies public assets. Use `./release.py --publish --resume DIR` to retry a prepared candidate.

Publication requires a clean checkout, GitHub CLI access, a matching signing key and an Apple silicon Mac. Sparkle signatures and Apple notarization are separate.

After the first stable release of a GPL Zen Suite product, use ZenTemplate's
`zen enroll` command on a feature branch to prepare paired app and plugin delivery. The universal disk image supports Apple silicon and Intel. Protect all five checks before enabling signed rehearsals.

## Standalone app and library

The StarterZen executable and an embedding host use the same StarterZenModule library product.
Import StarterZenModule and ZenModule, then register StarterZenModule() with ZenModuleHost.
Registration is inert. Start shared services once in the host, enable the module explicitly,
and await disable or shutdown before discarding it. Embedded settings use an isolated domain.
The standalone launcher retains the existing app identity, updater and settings.
Use the full ZenKit revision in Package.swift across all feature dependencies until the module API is tagged.
