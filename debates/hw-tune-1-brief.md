# Brief: hw-tune-1 — install-time hardware/software check that suggests speed-ups (Murat's order, 2026-12-07)

## Step / Goal
Murat: "gencai must check the hw/sw of the computer it's installed to make it run faster, without touching the
current configuration files, but ask user confirmation for possible improvements. Make this check part of
installation. Check for cpu/gpu/ram/disk space etc."
Build `gencai tune` (name may be decided by the team) and run it from every installer (install.sh, install.ps1,
pip/snap/deb first run where an installer hook exists; otherwise on first `gencai run`, once).

## Murat's decisions (not up for debate)
1. Checks: CPU (cores/threads, SIMD), GPU(s) + driver/runtime (CUDA/ROCm/Metal), NPU/TPU, RAM total/free,
   free disk space where gencai installs and where it caches, OS, Python version/implementation, C compiler
   presence (for 0.3), anything else that changes gencai speed. Reuse `gencai/hwprofile.py` (`gencai hw`).
2. It NEVER edits, moves or deletes any existing configuration file — not the system's, not the user's shell
   files, not an existing gencai file (e.g. an existing hw.json or settings file). It may only CREATE a NEW
   gencai-owned settings file when none exists, or write a new versioned file next to it.
3. Every improvement is shown as a list (what, why, expected effect, how to undo) and applied ONLY after the user
   says yes (per item, plus "yes to all"/"no to all"). Default answer is NO. Non-interactive installs
   (no TTY, CI, `--yes`/`--no` flags, `GENCAI_TUNE=no`) never prompt and never change anything unless `--yes`.
4. Applied changes are limited to gencai's OWN settings (e.g. worker count for `par`, GPU use on/off,
   cache dir location if disk is low). For things outside gencai (newer Python, GPU driver, C compiler,
   freeing disk) it only PRINTS the exact command/link for the user to run; it never installs system software
   and never needs admin rights.
5. Honesty rule: no speed number in any message unless it comes from SCORECARD.md or a measurement the tool
   itself just ran; otherwise say "may help" and why.
6. Installer must not fail if the check fails or a tool is missing (warn and continue). Low disk space below
   what install needs is the one case that stops install BEFORE copying files, with a clear message.

## Decide, then build
- Command name and flags; settings file name/location/schema (versioned, with GENCAI_* override).
- Which suggestions exist in 0.1/0.1.1 today (be honest: Python runtime now; `par` workers 0.1.1; C 0.3; GPU 0.5).
- How the runtime reads the settings (and ignores/validates bad values).
- `gencai tune --undo` restores the state before tune (removes only what tune created).

## Tests / acceptance
- Faked-probe tests (reuse hwprofile's ProbeEnv): low RAM, low disk, no GPU, NVIDIA, AMD, Apple, Windows ARM.
- A test proves pre-existing config files are byte-identical after tune (with and without "yes").
- Non-interactive install test: nothing changes, nothing prompts.
- install.sh temp-HOME round-trip still passes; Windows path covered in CI.
- `python3 -m unittest discover -s tests -t .` passes; INSTALL.md, README and SPEC updated; decision in decisions.md.

## Rules
- Work on branch `hw-tune-1` (already checked out). Commit locally only; no push, no release.
- Credit: Murat A. Genc (@muratagenc) creator, owner and lead designer.
- Do not touch the stash (`git stash list`) or tests/test_seeded_errors.py.
- Shared library (Rule 2): answer whether any generic probe/prompt code should be copied to sharedlib.
