# Fork plan: Yao, based on YoAgain/yo

Status: **Phase 1 (rebrand) done; Phase 2 (hub) waits for your domain and hosting.** Written 2026-12-08 against
upstream `d2c55eb3` (app 1.0.3, versionCode 59), Oy `v0.6.8`, libsignal `v0.109.1`.

### Phase 1 result
- `brand.toml` is the one place for name, tap word, IDs, domains, colours, credit; `dev/rebrand.py` applies it
  (idempotent, re-run after upstream merges: docs/RELEASE.md), `dev/brand_assets.py` draws the artwork,
  `dev/check-brand.py` (in CI, Test › deps) fails on any Yo branding outside licence/attribution.
- New mark (a tap and two ripples), app/alternate/watch/iMessage icons, Android adaptive + monochrome icons,
  SF Symbols, stickers, notification sound (`yo.caf`, Android `raw/yo.wav`), teal/coral colours; Yo's slogan and
  icon-history names replaced.
- Settings in Hebrew on both platforms (`he.strings`, `values-iw`), right to left in Settings only.
- README and Settings › Licenses: "Based on YoAgain/yo (MIT)"; Licenses names this repository at the build's commit.

### Still open after Phase 1
- **Hub pins:** `Hub.kt`, `Hub.swift`, `apps/cli/src/pins.rs`, watch `Transport.swift` still carry upstream's hub
  keys under the placeholder hosts `hub.yao.example` / `dev.yao.example`. Phase 2 replaces them with your hub's keys.
  **The core's own table is in Oy, not here:** `oy-client`'s `ohttp::PINNED` (Oy v0.6.8 `client/src/ohttp.rs`)
  lists only `hub.justyo.app` and `dev.justyo.app`, and the core wraps requests in OHTTP only for a host listed
  there (`core/bindings/src/lib.rs` `wire()`). Until our hub is in that table, the apps talk to it directly (logins,
  which work only inside OHTTP, would fail). Phase 2 options: a small fork of Oy with our host and keys (pinned by
  tag like upstream's), or asking Oy upstream for pins set at build time. Pins are configuration, not crypto, but the
  change is in Oy's code, so it waits for your choice.
- **IDs and domain** are placeholders (`io.github.neho2708glitch.yao`, `yao.example`): final before any store upload.
- **Pictures of the app** (intro screens, Play screenshots) are drawn mock-ups: retake from the running app (Phase 5).
- **CLI binary** is still called `yo` (also the services' `YO_BIN` and release asset names): rename with Phase 2's
  services work, or keep (developer-facing, not in a store).
- **`dev/img/issue-20/`** holds upstream's design notes with screens of the old app (not shipped); allowlisted in the
  brand check. Delete with your OK.
- Code comments that describe the old artwork (e.g. `xtool.yml` "a white … in Montserrat Bold") are now inaccurate.
- Not verified on a device yet: icons, symbols and RTL Settings render as intended (iOS builds only in CI, Phase 4).

## 1. The repository is not laid out as the task assumed

| Task brief says | What upstream actually has |
|---|---|
| `app/ios`, `app/android`, `app/cli` | `apps/ios`, `apps/android` (+ `apps/android/wear`), `apps/cli` |
| Rust relay server in `hub/`, `hub/README.md`, `hub/SECURITY.md` | **No server in this repo.** The server is [Oy](https://github.com/chriopter/Oy) (separate repo, **AGPL-3.0**), pinned by tag in `Cargo.toml`. Yo is one *app section* on an Oy server: [`yo.oy-app.toml`](../yo.oy-app.toml). Operating guide: Oy's `OPERATING.md`. Security notes: root `SECURITY.md`. |
| admin page in `admin/` | Oy's `ops/admin` (Oy repo), behind Cloudflare Access + login |
| protocol spec `spec/v1.md`, `core/wire` | OyIP lives in Oy (`protocol/SPEC.md`); Yo's layer is [`core/SPEC.md`](../core/SPEC.md) (YoIP). No `core/wire`. |
| `core/product` | `core/ui` (crate `yo_ui`, product rules/texts) exposed through `core/bindings/src/product.rs` |
| `tests/`, `fuzz/` | `core/tests` (e2e, simulation, chaos, load), `core/tests/fuzz`, `apps/cli/tests`, `services/tests`, `apps/*/…/test*` |
| `dev/` Docker builds | yes: `dev/cargo`, `dev/fuzz`, `dev/Dockerfile*` (Linux shell scripts) |
| PING/STATUS bots in `skills/` | **Not here.** Bots live in [YoAgain/yo-services](https://github.com/YoAgain/yo-services), which has **no licence** → we may not copy them. `services/` holds only the executor/entrance. For smoke tests we write our own tiny ping bot on the CLI's `yo listen`. |
| OHTTP relay/gateway | The **gateway is inside the Oy hub**; the "relay" is just Cloudflare as a TLS proxy in front. A separate independent relay is listed upstream as "not there yet". |
| `LICENSES/` | `LICENSE.md` (MIT) and `core/LICENSE-AGPL.md`; Android generates per-flavor dependency notices; iOS builds `Resources/Licenses.txt` via `apps/ios/dev/licenses.sh` (already embeds the build's commit). |

## 2. Architecture in short

```text
phone app (SwiftUI / Compose)
   └─ Rust core (core/, yo_ui, UniFFI bindings) on top of oy-client
        └─ HTTPS → [Cloudflare tunnel] → Oy hub (OHTTP gateway inside, ML-KEM-1024)
                                           ├─ Murmur mesh (SQLite, 1..n nodes, Tailscale between nodes)
                                           ├─ push: APNs / FCM / UnifiedPush (wake-ups only, no content)
                                           └─ app section "yo" (yo.oy-app.toml): cert, zk params, push, names, retention
```

- Encryption: libsignal PQXDH + Double Ratchet (SPQR), sealed sender, zkgroup groups — all in Oy/libsignal. We touch none of it.
- Accounts: name only. Keys: iOS Keychain / Android Keystore; account key synced via iCloud Keychain / Google Block Store.
- The apps **pin the hub's OHTTP keys per host** (`apps/android/.../Hub.kt`, `apps/ios/.../Shared/Hub.swift`,
  `apps/cli/src/pins.rs`, watch `Transport.swift`). A new hub = new pins = configuration, not a crypto change.
- iOS is built **without a Mac**: xtool + omarchy-apple-dev, on Linux or in CI (`testflight.yml`, runner `xcode-27`).
- Android minSdk **34 (Android 14) for both flavors**, target/compile 37. iOS deployment target **iOS 26**, Swift 6.
- Account deletion already exists (iOS `AccountPage.swift`, Android `Repository.deleteAccount`, core) — Phase 5 verifies it end to end.

## 3. Your machine (Windows 11)

| Tool | Found | Needed |
|---|---|---|
| git, gh | ✅ git 2.54, gh 2.106 (logged in as `neho2708-glitch`) | — |
| Rust 1.100.1 | ❌ | via Docker (`dev/cargo`) or rustup inside WSL |
| Docker | ❌ | Docker Engine in WSL2 (or Docker Desktop) |
| WSL2 | ❌ not installed | **recommended**: upstream's scripts (`dev/cargo`, `bootstrap.sh`, `oy-deploy local`, xtool) are Linux-only |
| JDK 25 | ❌ (only Java 8 + an old Android Studio JDK) | Temurin 25 (bootstrap.sh installs it in WSL) |
| Android SDK/NDK | partial: `%LOCALAPPDATA%\Android\Sdk` has emulator, platform-tools, system images | platform 37.2, build-tools 37.0.0, NDK 30.0.16248370 (bootstrap.sh) |
| protoc, Python 3, uv | ❌ | apt in WSL |
| Xcode | n/a (not macOS) | iOS only through GitHub Actions |

Install (PowerShell as admin, then reboot):

```powershell
wsl --install -d Ubuntu-24.04
```

Then inside Ubuntu (`wsl`):

```sh
sudo apt update && sudo apt install -y build-essential curl git protobuf-compiler python3 python3-venv unzip docker.io
sudo usermod -aG docker "$USER"            # log out of WSL and back in
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain none
curl -LsSf https://astral.sh/uv/install.sh | sh
```

The Android emulator stays on Windows (it uses the Windows hypervisor); builds run in WSL and install with `adb`.

## 4. Brand and identifier inventory

Footprint: ~430 tracked files mention the word "Yo" (~4,300 times), 165 mention `justyo`, ~290 paths contain `yo`/`Yo…`.

| Kind | Upstream value | Where |
|---|---|---|
| Android applicationId / namespace | `app.justyo.android` (+ `.floss`, `.dev`, `.dev.soak`), wear `app.justyo.watch` | `apps/android/app/build.gradle.kts`, `wear/build.gradle.kts`, Kotlin package `app.justyo.android` |
| iOS app | `app.justyo.ios` (dev `app.justyo.ios.dev`, probe `.dev.probe`) | `apps/ios/YoApp/xtool.yml`, `dev/sim/project.yml`, workflows |
| iOS extensions | `.share` (YoShare), `.notify` (YoNotify = Notification Service Extension), `.controls` (YoControls: widgets/controls), `.stickers` (YoStickers), Watch app + YoWatchWidgets | `xtool.yml`, `*-Info.plist`, `dev/stickers.sh`, `dev/watch.sh` |
| App group / keychain | `group.app.justyo.ios` (`.dev`), keychain via team prefix | `Entitlements.plist`, `SharedState.swift`, testflight.yml check |
| Associated domains | `webcredentials:justyo.app`, `applinks:justyo.co` | `Entitlements.plist`, Android `assetlinks` |
| Entitlements needing Apple approval | CarPlay communication (request form), Siri, communication notifications, App Attest | `Entitlements.plist`, testflight.yml patch step |
| Hubs | `hub.justyo.app` (live), `dev.justyo.app` (dev), `api.justyo.app` (services entrance) | Android `BuildConfig.HUB` + `Hub.kt`, iOS `Hub.swift`, CLI `pins.rs`, watch |
| Web | `justyo.co` (privacy, legal, links), `www.justyo.co` | strings, README, store texts |
| Push | APNs topic `app.justyo.ios`, sound `yo.caf` / Android `res/raw/yo.ogg`, category/data key `yo` | `yo.oy-app.toml`, apps |
| Assets | AppIcon.png (+ dev), 5 alternate icons, Intro screenshots, stickers, Montserrat font, Amethyst colour, readme banner | `apps/ios/YoApp/Resources`, `apps/android/app/src/main/res` |
| Credit line | "Yo by Or Arbel, operated by Christopher Eller" | Settings › About (iOS + Android, every language) |
| Store texts / release notes | `apps/*/release-notes`, `apps/ios/dev/appstore.py`, F-Droid metadata | |
| Export compliance | `ITSAppUsesNonExemptEncryption = false` (upstream's reasoning: standard algorithms, mass market, not sold in France) | `apps/ios/YoApp/Info.plist` |
| **Must not change** | wire headers `yo-*`, well-known paths, HKDF labels, type numbers, the Oy app section key semantics | AGENTS.md rule; allowlisted in the final grep |

## 5. Plan per phase

### Phase 1 — Rebrand
1. **One brand file per platform**, read by everything else:
   `brand.toml` at the root (name, tap word, IDs, domains, hub URLs, colours) → a small generator
   (`dev/brand.py`) writes `apps/android/brand.properties` (read by Gradle: applicationId, HUB, resValues),
   `apps/ios/YoApp/Brand.xcconfig`-style values into `xtool.yml`/Info.plists, and `apps/cli` constants.
   Upstream files then differ from ours in as few lines as possible.
2. IDs: new applicationId / bundle IDs / app group from your domain (e.g. `com.example.yao`, `.share`, `.notify`, …).
3. User-visible text: every "Yo"/"Yo!"/"Yo Back" in UI strings, notifications, Siri phrases, widgets, CLI help,
   `core/ui` texts → APP_NAME / TAP_WORD. CLI binary `yo` → `yao`.
4. Hebrew: `he` strings + RTL check on every screen (screenshots via the existing `settings_shots.py` / sim scripts).
5. New assets (original): app icon (iOS 1024 + Android adaptive + monochrome), alternate icons dropped or redrawn,
   intro screenshots retaken, notification sound (synthesised by us, CC0-clean), stickers dropped or redrawn,
   new colour scheme; Montserrat (OFL) may stay or change.
6. Licences: keep all; README + Settings › Licenses get "Based on YoAgain/yo (MIT)" and a link to *our* repo at the
   build's exact commit (`licenses.sh` and the Android notices task already take the commit).
7. `dev/check-brand.sh`: repo-wide grep with an explicit allowlist (licence/attribution files, wire strings,
   internal identifiers if we keep them — see open question Q3). Must print zero hits.
8. Commits: one focused commit per step above; full test suite at the end.

### Phase 2 — Hub (Oy)
- Local: `oy-deploy local up` (WSL) or the in-repo e2e hub (`core/tests` start an `oy-hub`), CLI + emulator against it.
  Upstream's `dev/` has no hub Docker setup; local hub runs come from Oy's tooling.
- Production follows Oy's own path, not a hand-made container: `oy-deploy add` on a bare **Ubuntu VPS** (systemd,
  SQLite, hourly `age`-encrypted backups pulled to your machine or to S3/R2), **Cloudflare Tunnel** for ingress/TLS,
  **Tailscale** for SSH, admin page behind Cloudflare Access. Single node is supported; more nodes later.
- App section: copy `yo.oy-app.toml` to our app name, topic = our bundle ID, our sound, `play_package` = our applicationId.
- Keys: `oy service-keys new seed` → OHTTP key, trust root, server cert, zk params; their **pins go into the apps**.
- APNs (.p8, key ID, team ID) and FCM service account as files on the server (`/etc/yo/<app>/`), never in git.
- Oy is AGPL-3.0: running it unmodified, we link Oy's source in the legal page; if we ever patch it, we publish the patch.
- OHTTP options are explained in §7 (Q6). Nothing deploys without your OK.

### Phase 3 — Android
- `google-services.json` (you provide) gitignored; locally at `apps/android/app/google-services.json`, in CI from
  secret `GOOGLE_SERVICES_JSON` (the build already supports both).
- Release keystore generated locally (`keytool`), gitignored, backup instructions in docs/MANUAL_STEPS.md.
- Flavors: `play` (FCM) and `floss` (UnifiedPush / kept connection); both signed APK + AAB.
- Report on Android 10 (API 29) support: what blocks it (minSdk 34 APIs in use, Credential Manager/passkeys,
  foreground-service types, Block Store) — report only, no minSdk change without you.
- CI: `android.yml` release job already signs the floss APK; extend so a `v*` tag publishes signed APK + AAB for both
  flavors to the GitHub Release. `play.yml` upload to the internal track only after your OK.

### Phase 4 — iOS (CI only)
- New bundle IDs for app + each extension we keep, app group, keychain sharing, Push capability, entitlements.
- Signing: App Store Connect API key (`ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8`) + distribution identity
  (`DIST_KEY_PEM`, `DIST_CERT_DER_B64`) as secrets of environment `testflight`; upload to internal TestFlight first.
- `runs-on: xcode-27` must exist for our fork (GitHub-hosted image label per upstream's comment; verify it is free
  for public repos — else fall back to `macos-26` with Xcode 26, accepting the letterboxing note in the workflow).
- Export compliance: research Apple's and the BIS rules from primary sources in Phase 4 and give you the exact
  answers; until then upstream's `false` stays with its comment. Not guessed.

### Phase 5 — Store readiness
- Verify account deletion: identity removed on the hub + local data/keys wiped, on both platforms.
- Static privacy + terms pages (GitHub Pages or the hub domain) describing what Oy actually sees (§SECURITY.md:
  inbox, padded size, time, IP, lookups; Cloudflare: IP/time/size; push providers: wake-ups).
- Drafts: App Privacy answers, Play Data safety, store descriptions (en + he), screenshot list. Remove Yo-specific
  features from the listing (e.g. "OG 2014 icon"), so the app reads as its own product (4.1).

### Phase 6 — Verify
`dev/cargo test --workspace`, `dev/fuzz` short run, Android unit tests (`./gradlew testPlayDebugUnitTest testFlossDebugUnitTest`),
iOS tests in CI, then TAP_WORD between two emulators + iOS (TestFlight device or CI simulator) via local hub, then via
the deployed hub, with our own ping bot.

## 6. Accounts, keys and costs you will need

| Item | Cost (approx.) | Used for |
|---|---|---|
| GitHub (you have it) | free; Actions free on public repos | fork, CI, Releases, Pages |
| Domain (HUB_DOMAIN + website) | ~$10–15/yr | hub, privacy/terms, app links, reverse-DNS bundle IDs |
| Cloudflare account, domain's DNS there | free plan | tunnel ingress, TLS, Access for admin |
| Tailscale | free personal plan | SSH to the server |
| Ubuntu VPS (2 vCPU / 2–4 GB / 40 GB) | ~€4–8/month | the Oy hub |
| Apple Developer Program | $99/yr | bundle IDs, APNs key, TestFlight, App Store |
| Google Play Console | $25 once | Play internal testing / store |
| Firebase project | free | FCM for the `play` flavor |
| Off-site backup storage (optional: R2/S3) | free tier / cents | hub backups |

Secrets (all outside git; documented in docs/MANUAL_STEPS.md):
- GitHub env `play`: `UPLOAD_KEYSTORE_B64`, `UPLOAD_STORE_PASSWORD`, `UPLOAD_KEY_ALIAS`, `UPLOAD_KEY_PASSWORD`,
  `PLAY_SERVICE_ACCOUNT_JSON`, `GOOGLE_SERVICES_JSON`.
- Repo secrets (floss APK): `FLOSS_KEYSTORE_B64`, `FLOSS_KEYSTORE_PASSWORD`, `FLOSS_KEY_ALIAS`; release: `YO_RELEASE_TOKEN` (to rename).
- GitHub env `testflight`: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8`, `DIST_KEY_PEM`, `DIST_CERT_DER_B64`,
  `YO_APP_REVIEW`, `YO_APP_REVIEW_QR_B64` (App Review demo account).
- Server: APNs `.p8` + key ID + team ID, FCM service-account JSON, Oy seed (+ spare seed), Cloudflare tunnel token,
  Tailscale auth key, `age` backup key (offline, never on the server).

## 7. Open questions (need your answers before Phase 1)

1. **GITHUB_REPO name** — it is still the placeholder. Fork as `neho2708-glitch/<name>`? (GitHub forks of public repos are public, as required.)
2. **The name "Yao".** It is one letter away from "Yo" and the tap word would be "Yao!" in the same one-tap flow.
   That is a real risk under App Store guideline 4.1 (Copycats) and against Yo's trademark, which rule 2 is trying
   to avoid. I recommend a name that does not read as a variant of "Yo". Keep "Yao", or pick another?
3. **How deep the rename goes.** Recommended: everything a user, store or network can see (names, IDs, domains,
   assets, texts, CLI binary) — but **keep internal code identifiers** (`YoApp`, `YoCore`, Kotlin package
   `app.justyo.android`, crate names) so upstream security fixes still merge, with those allowlisted in the grep.
   The alternative (rename everything) is ~300 file moves and makes every upstream merge conflict-heavy.
4. **Hebrew scope.** Upstream translates only Settings (+ core texts in English/German); the list, camera, sign-up and
   notifications stay English everywhere. (a) Hebrew for Settings only, upstream-style, or (b) the whole app in
   Hebrew (large, touches most UI files)? And is TAP_WORD shown as "Yao" in Hebrew too, or transliterated?
5. **Extras to keep for v1:** Apple Watch app, Wear OS app, CarPlay (needs Apple's approval of the CarPlay
   entitlement), iMessage stickers, alternate icons, the `services/` bot executor + `api.` entrance. Recommended v1:
   iOS app + Share + Notify + Controls/widgets, Android phone app; drop the rest until later.
6. **OHTTP / ingress.** Disabling OHTTP is not possible without changing the protocol (logins happen only inside
   OHTTP) and would weaken privacy — not offered. The real choice is what sits in front of the hub:
   - (a) **Cloudflare Tunnel**, like upstream (recommended): no open ports, DDoS protection; Cloudflare sees IP, time, size, not content.
   - (b) **Your own TLS (Caddy) on the VPS**: no third party in the path, but an open port, no DDoS shield, and
     the oy-deploy health/rotation tooling assumes Cloudflare — more custom ops.
   - (c) A separate, independently operated OHTTP relay (would hide your IP from the hub): not supported by Oy yet.
7. **HOSTING / HUB_DOMAIN** — not filled in. Which domain, which VPS provider (Oy's tooling knows Vultr's API; any
   Ubuntu server works via SSH)?
8. **Credit line.** Replace "Yo by Or Arbel, operated by Christopher Eller" with your own operator line (name/company
   for the legal/imprint page)? It will appear publicly in the app.
9. **Commit attribution.** AGENTS.md says "No AI attribution in commits"; I will follow that unless you say otherwise.
10. **Dev setup.** OK to go with WSL2 + Docker Engine as above (Docker Desktop is the alternative; it is free only
    for personal use and small companies)?
11. **Store region / export.** Which country is your developer account in, and do you plan to sell in France? This
    decides the export-compliance answers in Phase 4.

## 8. Decisions (2026-12-08: "build it" — recommended defaults applied)

| # | Decision | Change later in |
|---|---|---|
| 1 | Fork: `neho2708-glitch/yao` (public); `upstream` = YoAgain/yo | — |
| 2 | Name and tap word stay **Yao** as set; the 4.1/trademark risk above stays open until you decide | `brand.toml` |
| 3 | Rename what users, stores and the network see; keep internal code identifiers (allowlisted) | — |
| 4 | Hebrew for Settings, upstream-style; "Yao" stays in Latin letters | — |
| 5 | v1 ships the phone apps (+ iOS Share, Notify, Controls); Watch, Wear OS, CarPlay, stickers, bot services are not deleted, only left out of the v1 build | — |
| 6 | Cloudflare Tunnel in front of the hub (as upstream) | Phase 2 |
| 7 | Domain unknown: IDs use `io.github.neho2708glitch.yao`; hub `hub.yao.example` (reserved placeholder); web pages on GitHub Pages | `brand.toml`, **before** the first store upload (IDs cannot change after) |
| 8 | Credit line: "Yao. Based on Yo by YoAgain (MIT)" — no personal name until you give one | strings |
| 9 | No AI attribution in commits (AGENTS.md) | — |
| 10 | Local toolchain not installed (needs admin + reboot for WSL2): builds and tests run in the fork's GitHub Actions | — |
| 11 | Export compliance: researched in Phase 4 | Phase 4 |
