# Zen Template

Start a native macOS utility with [ZenKit](https://github.com/thezensuite/zen-kit). Default generation works offline. Building requires Xcode 15.4 or later and network access for the first Swift package resolution.

```sh
git clone https://github.com/thezensuite/zen-template.git
./zen-template/zen create SnapZen
cd SnapZen
swift test
./build.sh
```

Add the checkout to your PATH to use `zen create SnapZen`. By default this generates `thezensuite/snap-zen` with bundle ID `com.thezensuite.SnapZen`. Other owners default to `io.github.<lowercase-owner>.<Product>`. Keep the original bundle ID and signing account for any shipped app.

| Option | Purpose |
| --- | --- |
| `--owner my-org` | GitHub owner for URLs and the default bundle ID |
| `--bundle-id com.example.SnapZen` | Explicit reverse-DNS identity |
| `--tab Capture` | Name of the first settings tab |
| `--output /path/to/SnapZen` | New destination directory |
| `--sparkle-key` | Prepare the first update key for a new product on the signing Mac |

The command creates a local directory. It never installs apps, changes login items or creates repositories. Existing destinations are refused. Check product and repository name availability before publishing.

For a new product with a confirmed, unique bundle ID, run `./zen create SnapZen --sparkle-key` on the local signing Mac. This resolves locked packages, checks the Sparkle tool hash and looks up the public key for the exact bundle ID. Only a missing account can trigger key creation. The private key stays in the login Keychain. The project receives the public key and the `updates` capability. Automatic checking and installation stay off until configured. If creation is interrupted, retry with the same ID to reuse the key. Never use this to replace a shipped key or migrate an existing product. Omit the option for fixtures, offline use and CI.

## Included

- An AppKit menu bar coordinator, SwiftUI panel, task-first settings, System, shared footer and keyboard commands.
- A counter with observable state, a pure model and screen placement logic to replace with your own feature.
- A vector recipe, a 1024 px app icon and menu bar template images. Create a distinct mark before releasing.
- A pinned package, unit tests, offscreen reference images, an English E2E guide and a macOS 15, 26 and 27 CI matrix.
- ZenCompatibility with injected OS policy tests and per-major snapshot directories.
- A local build, signing and release path. Updates remain disabled until the app has its own Sparkle key. See the [generated release instructions](Starter/README.md).

New apps run the pinned [shared checks](https://github.com/thezensuite/zen-workflows) on pull requests or manual runs. Merging does not publish. Check the runner architecture and target OS before changing the build. Review ZenKit updates in separate dependency PRs, including the starter lockfile. Provision a new product identity, independent signing keys, a protected main branch, release environment and initial verified release before enabling signed promotion.

Follow the [design conventions](https://github.com/thezensuite/zen-kit/blob/ecd4b0d5fe8db76eda55b4eb88c61ca8e301ee9b/DESIGN.md). Use the template once and update ZenKit in consuming apps to roll out future changes.

## Verify a template change

```sh
python3 -B Tests/test_generator.py
./Tests/verify.sh
```

The verification script generates a disposable fourth app, checks its package resolution, runs unit and visual tests and verifies an ad hoc signed DMG. Pass `--smoke` on an isolated graphical runner to also open its panel and settings. This changes desktop focus.

[MIT license](LICENSE).

## Module-ready apps

Creating SnapZen also generates a SnapZenModule Swift library and a SnapZenCore target. The command-line entry point lives in Sources/Launcher. Keep the feature and session under Sources/App. Register SnapZenModule() in a suite host using the same ZenKit revision. Keep module names unique and leave host services, app termination and updates to the host. See the generated ModuleTests for registration checks.

## Manual delivery for Zen Suite

After verifying the first stable release and its signed appcast.xml, use a clean
feature branch of a GPL-3.0-only, Apple silicon suite product. Check out the
[reviewed ShelfZen scripts](https://github.com/thezensuite/shelf-zen/tree/af1ff9d8b05e3ff4c799b4c2e2671703e9d842f8)
locally. Use the sibling ShelfZen checkout by default or specify the source.

```sh
./zen enroll ../SnapZen --source ../ShelfZen
cd ../SnapZen
git diff
python3 -B Tests/test_delivery.py
python3 -B Tests/test_release.py
```

The command checks a fixed digest of ten files before copying the GPL delivery
tools. It preserves the app identity and first release version, replaces the
stock PR workflow and release instructions, and disables local publication.
Review new files as well as tracked changes. It rejects custom workflows and
existing delivery directories. Normal MIT project creation remains offline.

Before merging, protect main, require all three PR checks, restrict the release
environment to main and separately provision the credentials in ci/README.md.
Product pushes on protected main request a patch rehearsal. Publication
requires the successful run ID and an explicit publish operation. Add the
reviewed repository ID to the shared automation action and pin its new SHA
in automation.yml before enabling the caller. Review the new numeric repository ID and standalone product name in the shared
Apple signer before pinning that revision in the reusable release workflow.
Authorize the existing organization envelope for the selected product and keep
both its unlock key and the independent Sparkle private key in the protected
release environment. Register public metadata with the controller and site.
Rehearse without publishing, checking the exact commit, both tickets, signed
feed and disk image. Require separate approval before promoting those bytes.
Enrollment never reads private keys, edits GitHub settings, signs or publishes.
