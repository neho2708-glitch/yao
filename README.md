<p align="center">
  <img src="dev/readme-banner.png" alt="Yao" width="200">
</p>

<p align="center">One tap sends an end-to-end encrypted Yao to a friend.<br>
No phone number, no email: a name is the whole account.</p>

**Based on YoAgain/yo (MIT)**, https://github.com/YoAgain/yo, and not affiliated with its makers. Yao keeps that
project's protocol, encryption and code, and replaces its name, artwork and sound with its own.

## Under the hood

- Every Yao is end-to-end encrypted with the Signal protocol (libsignal: PQXDH, Double Ratchet), sealed sender, and
  zkgroup groups. Nothing about the protocol or the encryption is changed in this fork.
- One Rust core ([core](core)) for iOS (SwiftUI), Android (Compose) and the command line ([apps/cli](apps/cli)).
- The server is [Oy](https://github.com/chriopter/Oy) (AGPL-3.0), a Signal-protocol server; Yao is one app on it,
  set apart by configuration ([yo.oy-app.toml](yo.oy-app.toml)). Requests are sealed to the server with Oblivious HTTP.
- What the server sees, and what it cannot: [SECURITY.md](SECURITY.md); the protocol: [core/SPEC.md](core/SPEC.md).

## The fork

| | |
|---|---|
| Plan and decisions | [docs/FORK_PLAN.md](docs/FORK_PLAN.md) |
| Brand (name, IDs, domains, colours) | [brand.toml](brand.toml), applied by `python3 -I dev/rebrand.py`, artwork by `dev/brand_assets.py` |
| Brand check | `python3 -I dev/check-brand.py` |
| Upstream updates and releases | [docs/RELEASE.md](docs/RELEASE.md) |

Layout: `core/` (Rust core; tests in `core/tests/`), `apps/ios/`, `apps/android/`, `apps/cli/`, `services/`, `dev/`.
Conventions: [AGENTS.md](AGENTS.md).

## Build

- Rust tests: `dev/cargo test --workspace` (Docker), or `cargo test --workspace` with the toolchain in
  `rust-toolchain.toml` and `protoc`.
- Android: `apps/android/dev/bootstrap.sh` (Linux/WSL), then `./gradlew assemblePlayDebug` in `apps/android`.
  Flavors: `play` (Firebase push) and `floss` (UnifiedPush or a kept connection). Android 14 or newer.
- iOS: built without a Mac through GitHub Actions ([testflight.yml](.github/workflows/testflight.yml)); iOS 26.
- CLI: `cargo build --release -p yo-cli` (needs `protoc`).

## Languages

Settings in English, Hebrew (right to left), German, French, Japanese, Russian, Spanish, Portuguese (Brazil), Italian
and Korean; the rest of the app is English. A language is one file per app:
`apps/ios/YoApp/Resources/Settings/<code>.strings` and `apps/android/app/src/main/res/values-<code>/settings.xml`
(Hebrew: `values-iw`), checked by `dev/check-settings-l10n.py`.

## License

The sources are [MIT](LICENSE.md) (Copyright YoAgain), kept from the upstream project. The apps and the CLI as built
include libsignal and Oy's client core ([AGPL-3.0](core/LICENSE-AGPL.md)) and are distributed under AGPL-3.0; the
app's Settings › Licenses names the exact commit of this repository it was built from. The name Yao, its mark and
its sound are not covered by these licences.
