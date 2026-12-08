@AGENTS.md

# Fork notes (Yao)

This repository is a rebranded fork of YoAgain/yo. The plan and the decisions are in docs/FORK_PLAN.md.

- Keep every licence file and copyright notice; only licence/attribution text may name Yo.
- Never change cryptographic or protocol behaviour (libsignal, zkgroup, Oy, wire strings `yo-*`, HKDF labels,
  core/SPEC.md semantics). Renames and configuration only.
- Keep the `upstream` remote (YoAgain/yo) and keep brand values in the few config points listed in
  docs/FORK_PLAN.md, so upstream security fixes merge cleanly.
- Run the full test suite (`dev/cargo test --workspace`) after every phase.
