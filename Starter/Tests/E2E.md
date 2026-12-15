# StarterZen device E2E

## Compatibility evidence

Record the output of `sw_vers`, hardware architecture, app build and whether this is a virtual or physical Mac. Keep CI, synthetic policy checks and device results separate. Do not change permissions without authorization.

Run the starter on each supported system with no Accessibility grant. It must open and reset the counter without permission prompts. Replace this expectation with the feature policy when adding OS-specific actions.

## 1. Choose a scope

Run Smoke for the primary interaction, Full for all cases or one ID with its setup and cleanup. Record macOS version, architecture, running bundle path, version and build. Leave the user's installed apps, permissions and login preferences unchanged.

## 2. Prepare

Use an isolated logged-in Mac. Build with `./build.sh` and verify `codesign --verify --deep --strict dist/StarterZen.app`. If another copy is running, use an isolated account. Run `./Tests/Live/smoke.sh` for a quick panel and settings check. Launch the local build for the manual cases. Record the original Show count setting.

## 3. Cases

| ID | Scope | Steps | Expected |
| --- | --- | --- | --- |
| ZEN-001 | Smoke | Left-click the icon. Select Add One, then Reset. Press Escape. | The count increments once, returns to zero and the panel closes. |
| ZEN-002 | Smoke | Open the panel. Press ⌘,. Open System, close the window, right-click the icon and choose Settings…. | **Actions** is selected again. System is last. Quit is in the footer and menu. |
| ZEN-003 | Full | Toggle Show count in **Actions** and reopen the panel. Restore the original value. | Visibility follows the preference. |
| ZEN-004 | Full | Check System and note the version. Check a build with an empty public key. | An unconfigured updater is disabled. The starter never requests Accessibility. |
| ZEN-005 | Full | Review both appearances and VoiceOver labels on a dedicated test account. | Labels are readable, focus follows the controls and no rows overlap. |

## 4. Cleanup and evidence

Restore settings and quit the test copy. Report PASS, FAIL or BLOCKED per ID, duration, observed behavior and any unverified conditions. Keep screenshots free of user data.
