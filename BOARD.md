# gencai — board

_Written by `proj` from .proj/board.json; change it with `proj story ...`._

Definition of done: tests pass · docs updated · asked "should this be in the shared library?"

**Sprint 1** 2026-12-02 → 2026-12-09: gencai 0.0 spec + scorecard, 0.1 compiler, 0.2 effects/units/contracts — 11/19 points done

## backlog (15)
- #6 Step 3 (0.3): typed subset -> C, benchmarks (13 pt) [debate]
- #9 Step 1c (0.1): Native packaging (APT/RPM/Homebrew/winget/Docker/Nix) & release automation (P1-7) (5 pt) [core, 0.1, packaging, debate]
- #10 Phase 1b (0.1.1): Baseline B1-B4/L2/L3 benchmarks & calibrated process `par` (P1-5/P1-6) (8 pt) [core, 0.1.1, concurrency, benchmarks]
- #11 Phase 2 (0.2): `gencai fmt`, closed phrase calls (D-002), `Option`/`Result`/`match`, JSON error catalog (13 pt) [core, 0.2, dx]
- #12 Phase 2 (0.2): Structured concurrency (`scope`/`spawn`/`Channel`), `AI` effect `ask`, A1 proxy, soft-preview Pyodide + H1 Round 1 (13 pt) [core, 0.2, concurrency, ai]
- #13 Phase 3 (0.3): Mid-level IR, Perceus RC runtime, `exc_decimal.c`, differential fuzzer (P3-1..P3-5) (13 pt) [core, 0.3, backend]
- #14 Phase 3 (0.3): Native C work-stealing + SIMD multiversioning, C FFI, content-addressed cache (P3-6..P3-9) (13 pt) [core, 0.3, concurrency, backend]
- #15 Phase 4 (0.4): `gencai lsp`, `gencai mcp`, `gencai fix`, `gencai.toml` packages, Python wheels, VS Code ext (13 pt) [core, 0.4, dx, ai]
- #16 Phase 4 (0.4): Pyodide Money/CSV playground & tour, traits/overloading, HumanEval corpus & launch (13 pt) [core, 0.4, launch, ai]
- #17 Track A (0.5): `Array[T]`, `jax.lax`/`jax.export` GPU & TPU offload (PJRT), supervision trees, Wasm, C headers (13 pt) [track-a, 0.5, hardware, concurrency]
- #18 Track Q (0.6): Linear `Qubit`, `quantum fn`, OpenQASM 3 / QIR Base, statevector simulator & QPU plugins (13 pt) [track-q, 0.6, quantum]
- #19 Track C (0.7): `mode certified`, `Neural`/`Egress`/`Consent`, SMT `gencai prove`, MISRA C/CompCert & SBOM (13 pt) [track-c, 0.7, certified, safety]
- #20 Track H (0.8) & Core 1.0: Reversible skins (es/tr/hi/voice), H1-H3 RCT, Core 1.0 compatibility & conformance (13 pt) [track-h, 0.8, 1.0, human-interface]
- #21 IDE-1: gencai IDE + editor plugins (decide plan; build grammar + minimal VS Code extension) (8 pt) [ide, editors, debate, dx]
- #22 README-1: better README.md (debate team; after Step 2 + IDE-1) (3 pt) [docs, debate, launch]

## todo (1)
- #5 Step 2 (0.2): effects, money/units, contracts (8 pt) [debate] · sprint 1

## doing (0)
- (none)

## review (0)
- (none)

## done (6)
- #1 Write down what the project must do (README) (1 pt)
- #2 First working version of `run` (3 pt)
- #3 Step 0: spec + scorecard (debate team) (3 pt) [debate] · sprint 1
- #4 Step 1 (0.1): syntax + friendly errors, compiles to Python (8 pt) [debate] · sprint 1
- #7 Phase 0: GOVERNANCE.md, CONTRIBUTING.md, TRADEMARKS.md, EEP & brief template (P0-4/P0-5) (3 pt) [core, phase-0, governance]
- #8 Step 1b (0.1): Cross-OS/CPU installers, standalone binaries, `gencai hw` probe (P1-3/P1-4) (8 pt) [core, 0.1, installers, debate]
