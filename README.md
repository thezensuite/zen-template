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
- A pinned package, unit tests, offscreen reference images, an English E2E guide and a five-job CI matrix covering Apple silicon on macOS 15, 26 and 27 and Intel on 15 and 26.
- ZenCompatibility with injected OS policy tests and per-major snapshot directories.
- A local build, signing and release path. Updates remain disabled until the app has its own Sparkle key. See the [generated release instructions](Starter/README.md).

New apps run the pinned [shared checks](https://github.com/thezensuite/zen-workflows) on pull requests or manual runs. Merging does not publish. Check the runner architecture and target OS before changing the build. Review ZenKit updates in separate dependency PRs, including the starter lockfile. Provision a new product identity, independent signing keys, a protected main branch, release environment and initial verified release before enabling signed promotion.

Follow the [design conventions](https://github.com/thezensuite/zen-kit/blob/ecd4b0d5fe8db76eda55b4eb88c61ca8e301ee9b/DESIGN.md). Use the template once and update ZenKit in consuming apps to roll out future changes.

## Verify a template change

```sh
python3 -B Tests/test_generator.py
./Tests/verify.sh
```

The verification script generates a disposable universal app, checks its package resolution, runs unit and visual tests and verifies an ad hoc signed DMG. Pass `--smoke` on an isolated graphical runner to also open its panel and settings. This changes desktop focus.

[MIT license](LICENSE).

## Module-ready apps

Creating SnapZen also generates a SnapZenModule Swift library and a SnapZenCore target. The command-line entry point lives in Sources/Launcher. Keep the feature and session under Sources/App. Register SnapZenModule() in a suite host using the same ZenKit revision. Keep module names unique and leave host services, app termination and updates to the host. See the generated ModuleTests for registration checks.

## Four-Mac delivery for Zen Suite

Generated apps ship a universal executable and one unsuffixed DMG. The starter
builds offline after dependency resolution. It uses a single signed appcast.
Product creation and enrollment are separate. Keep the generated MIT starter
free of release credentials and GPL delivery code until product enrollment.

Before enrollment, verify the initial stable GPL-3.0-only release, signed
appcast.xml, app identity, public update key, license and NOTICE. Keep the
original feed and build baseline. Prepare two reviewed protected main revisions.

- In zen-suite, register the repository, module and core target in the SDK,
  include host resources and exercise the plugin loader. Use this commit for
  `ZEN_SDK_SHA`.
- In zen-workflows, register the numeric repository ID, product and slug for
  automation, standalone signing and plugin backfill. Pin the reviewed Apple
  action in the reusable release workflow and verify the signing policy.
  Use the resulting commit for `ZEN_WORKFLOWS_SHA`.

On a clean product feature branch, use the [reviewed ShelfZen source](https://github.com/thezensuite/shelf-zen/tree/7cb581186963bb41c5654191be5a29a69a541f8f).
Supply both full 40-character commit IDs. Enrollment checks their format
offline. Verify their ancestry, CI results and product registration before use.

```sh
./zen enroll ../SnapZen --source ../ShelfZen \
  --sdk "$ZEN_SDK_SHA" --workflows "$ZEN_WORKFLOWS_SHA"
cd ../SnapZen
git status --short
git diff
python3 -B Tests/test_delivery.py
python3 -B Tests/test_release.py
```

The command authenticates 15 reviewed files by SHA-256 before copying them,
sets the app identity and pins across the four workflows and plugin worker,
and disables local publication. It rejects existing delivery files and custom
starter workflows. Review all added files. For an older single-architecture
project, migrate the build, feed and test matrix before enrollment.

Protect main and require all five generated PR checks. Restrict the release
environment to main. Separately provision the selected-repository Apple
envelope, its release unlock key and the product's own Sparkle key. Register
public metadata with the controller and website. Enrollment never edits
GitHub settings, accesses private credentials, signs or publishes.

With fresh matching PR evidence, the first Mac builds the app and plugin in
parallel from the same commit and version. The second signs and notarizes
both in the release environment. Separate Apple silicon and Intel Macs load
the exact signed plugin. Without matching evidence the test matrix runs again.
A plugin failure leaves standalone delivery available. Inspect partial runs
and Apple submissions before manual recovery.

Product changes on protected main request a patch rehearsal. Approve publication
separately and promote the verified artifact by run ID. The plugin workflow
checks the public tag and attaches only the matching verified bytes. The
registry notification follows successful attachment. See the generated
`ci/README.md` for recovery and backfill.
