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
`apps/android/dev/settings_shots.py` and `apps/ios/dev/sim/settings_shots.py` (Hebrew in the screenshot checks),
and for the Oy fork (next section): the Oy lines of `Cargo.toml`, the Oy sources in `dev/check-deps.py`,
`dev/update-deps.py`, `dev/watch-pins.py`, `dev/oy-local.sh`, `AGENTS.md`, and the Oy paragraph of the licence
scripts (`apps/ios/dev/licenses.sh`, `apps/android/dev/rust-licenses.py`).

A test whose data depends on the name (a byte or width limit, a hostname Oy pins, a stored variant name) is fixed by
an `EXACT` rule in `dev/rebrand.py`, written against upstream's text, so the script keeps reproducing it.
To check the script still reproduces this tree from upstream: check out `upstream/main` in a worktree, copy
`brand.toml` and `dev/rebrand.py` into it, run the script and `cargo fmt --all`, and diff: only the files above, the
generated assets and the fork's own files may differ.

Open a pull request from the merge branch; merge it when Test, Android and CLI pass.

## Oy: Yao's fork

Yao builds Oy (the server, its protocol and the client core) from its fork
[neho2708-glitch/Oy](https://github.com/neho2708-glitch/Oy). Its branch `yao` is upstream's release tag plus the
hubs Yao's apps pin, in `client/src/pinned.rs` only (the fork's FORK.md). Tags are `vX.Y.Z-yao.N`; `Cargo.toml` names
one, `Cargo.lock` its commit, and `dev/check-deps.py` (CI) fails on a commit no tag of the fork names.

**A new Oy release** (the weekly "Pins behind upstream" report says `manual Oy vA -> vB`):

```sh
git clone https://github.com/neho2708-glitch/Oy ../oy && cd ../oy     # once; core.autocrlf false on Windows
git fetch https://github.com/chriopter/Oy --tags
git switch yao && git rebase vB                    # the fork's commits on the new tag; only pinned.rs and FORK.md
git tag -a vB-yao.1 -m "Oy vB with Yao's pinned hubs" && git push origin yao vB-yao.1   # --force-with-lease on yao
cd ../yao
# Cargo.toml: the three Oy lines to tag = "vB-yao.1"; then the lock and the checks:
cargo update -p oyip -p oy-client -p oy-hub && (cd core/tests/fuzz && cargo update -p oyip -p oy-client)
python3 -I dev/check-deps.py && python3 -I dev/watch-pins.py   # libsignal follows the tag Oy builds with
```

The rebase rewrites the fork's branch `yao` (a force-push there, asked for first like every force-push). Old tags
stay, so older Yao commits still build.

**Your hub's pins** (Phase 2, docs/DEPLOY.md): on the hub, `oy service-keys public SEED_FILE` and
`oy service-keys public SEED_FILE --spare` print the two ML-KEM-1024 key configs. In the fork, `client/src/pinned.rs`
lists the hub's host with those two (the held key first, then the spare); commit, tag `vX.Y.Z-yao.N+1`, and point
`Cargo.toml` at it as above. A hub not in that table gets no OHTTP, and logins work only inside OHTTP.

## Changing the brand

Edit `brand.toml`, then run `dev/rebrand.py` and `dev/brand_assets.py`, then `dev/check-brand.py`. The script maps
from upstream's values and from the values it applied last (`dev/brand.applied.json`), so a second change works the
same way. Bundle IDs and the applicationId must be final **before** the first store upload.
