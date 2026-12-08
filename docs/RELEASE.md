# Releases and upstream updates

Status: the upstream-merge procedure is ready. The release steps (signed APK/AAB, TestFlight) come with Phases 3
and 4.

## Taking upstream's fixes (YoAgain/yo)

Security fixes land upstream first. The fork keeps its brand in `brand.toml`, and `dev/rebrand.py` applies it again to
whatever upstream changed, so a merge is mostly mechanical.

```sh
git fetch upstream
git switch -c merge/upstream-$(date +%Y%m%d) main
git merge upstream/main
```

On a conflict in a file that `dev/rebrand.py` writes (most of `apps/`, `core/`, `.github/`): take upstream's side and
let the script rebrand it again.

```sh
git checkout --theirs -- <file>      # for each such conflict
python3 -I dev/rebrand.py            # upstream's names, IDs, domains, colours → brand.toml's
python3 -I dev/brand_assets.py       # only if upstream changed icons, stickers, pictures or the sound
cargo fmt --all                      # a longer name can move a line past the width
python3 -I dev/check-brand.py        # must print: No Yo branding outside licence and attribution.
python3 -I dev/check-settings-l10n.py   # new Settings strings need a Hebrew line in he.strings and values-iw
dev/cargo test --workspace           # or let CI run it on the pull request
```

Files edited by hand, not by the scripts (check them after a merge): `README.md`, `AGENTS.md` (the credit line),
`apps/android/app/src/main/java/app/justyo/android/Profile.kt` (`SettingsDirection`),
`apps/ios/YoApp/Sources/YoApp/Settings/SettingsLanguage.swift` (`layoutDirection`),
`apps/ios/YoApp/Sources/YoApp/List/FriendList.swift` (one `.environment(\.layoutDirection, …)`),
`dev/check-settings-l10n.py` (Hebrew is `values-iw`), `.github/workflows/test.yml` (the brand checks), the Hebrew files,
`apps/android/dev/settings_shots.py` and `apps/ios/dev/sim/settings_shots.py` (Hebrew in the screenshot checks).

A test whose data depends on the name (a byte or width limit, a hostname Oy pins, a stored variant name) is fixed by
an `EXACT` rule in `dev/rebrand.py`, written against upstream's text, so the script keeps reproducing it.
To check the script still reproduces this tree from upstream: check out `upstream/main` in a worktree, copy
`brand.toml` and `dev/rebrand.py` into it, run the script and `cargo fmt --all`, and diff: only the files above, the
generated assets and the fork's own files may differ.

Open a pull request from the merge branch; merge it when Test, Android and CLI pass.

## Changing the brand

Edit `brand.toml`, then run `dev/rebrand.py` and `dev/brand_assets.py`, then `dev/check-brand.py`. The script maps
from upstream's values and from the values it applied last (`dev/brand.applied.json`), so a second change works the
same way. Bundle IDs and the applicationId must be final **before** the first store upload.
