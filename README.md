# Fillable PDF

Fill & sign any PDF on phone and computer. Offline, no account.
Web app in `www/` (single-file prototype), wrapped with Capacitor 9
for iOS and Android. Business model: free 3 documents/month,
$14.99 one-time unlock (planned; store IAP not wired yet).

- App name: Fillable PDF
- Bundle ID / applicationId: `com.zuime.fillablepdf`
  (confirm before submission; must match both store listings)

## Local development

```bash
npm ci
npx cap add android   # first time only
npx cap add ios       # first time only, macOS + Xcode
npx cap sync          # copy www/ into native projects
npx cap open android  # or: npx cap open ios
```

Edit `www/index.html`, then re-run `npx cap sync`.

## CI (GitHub Actions)

Four workflows under `.github/workflows/`:

- **Android Build** (`android-build.yml`, push to `main` / manual):
  `npm ci` → `cap add android` if missing → `cap sync android` →
  `./gradlew assembleDebug` → uploads `fillable-pdf-debug-apk`
  artifact (installable debug APK).
- **Android Release** (`android-release.yml`, tag `android-v*` / manual):
  signed AAB → Play internal draft.
- **iOS Build** (`ios-build.yml`, manual only): `npm ci` →
  `cap add ios` if missing → `cap sync ios` → unsigned `xcodebuild` →
  uploads `fillable-pdf-ios-unsigned` artifact. This only proves the
  project compiles; an unsigned build cannot be installed on a device
  or submitted to the App Store.
- **iOS Release** (`ios-release.yml`, tag `ios-v*` / manual): signed
  IPA → TestFlight via App Store Connect API cloud automatic signing,
  plus a GitHub Release with the artifact.
- **iOS Runner Retry** (`ios-runner-retry.yml`): auto-retries macOS
  jobs abandoned in queue by GitHub (runner capacity drop); up to 3
  attempts.

Both iOS jobs run on `macos-26-intel` rather than `macos-latest`
(arm64): the arm64 macOS runner pool intermittently cancels queued
jobs after ~15 min without ever assigning a runner. Intel macOS still
builds arm64 iOS apps with Xcode.

Native `android/` and `ios/` folders are gitignored and generated
in CI. Once signing/store settings are configured, commit them
deliberately and remove them from `.gitignore`.

## Store submission checklist

### Before either store

- [ ] Confirm bundle ID `com.zuime.fillablepdf` (changing it
      later means a new store listing)
- [ ] App icon (1024×1024) and splash screen
- [ ] Privacy policy URL (app is offline/no account — say so)
- [ ] Screenshots: lead with the anti-subscription angle,
      e.g. "Competitors: $80/year. Us: $14.99 once."
- [ ] Wire the $14.99 unlock to StoreKit / Play Billing
      (IAP must use the stores' payment systems)
- [ ] Remove the prototype quota placeholder logic in `www/`
      once real IAP entitlement checks exist

### iOS (App Store)

1. Apple Developer account → Certificates, Identifiers & Profiles:
   register App ID `com.zuime.fillablepdf`.
2. App Store Connect: create the app, fill metadata, pricing,
   and the $14.99 non-consumable IAP.
3. Signed build: add signing to CI (distribution certificate +
   provisioning profile as GitHub secrets, or use Xcode Cloud /
   fastlane match), archive, upload to TestFlight.
4. Test on a real device via TestFlight, then submit for review.
   Expect questions about PDF/file access — the app only opens
   files the user picks.

### Android (Google Play)

1. Play Console: create the app, package name
   `com.zuime.fillablepdf`, complete store listing,
   data-safety form (no data collected), and content rating.
2. Release build: generate an upload keystore (keep it backed up
   and out of git; store it as a CI secret), build a signed AAB:
   `./gradlew bundleRelease`.
3. Upload the AAB to internal testing, verify on a real device,
   then promote to production. New personal accounts may need
   closed testing with testers before production access.

## Notes

- `www/index.html` loads pdf.js / pdf-lib from CDN in the
  prototype. Bundle them locally before store submission so the
  app truly works offline and passes review.
- No analytics, no account, no server: keep it that way, it is
  the differentiator against subscription-trap competitors.

## ready
