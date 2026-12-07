# gencai Roadmap

Created and owned by **Murat A. Genc** ([@muratagenc](https://github.com/muratagenc)).
Every phase below follows the debate-team decisions in [decisions.md](decisions.md) (`D-001`–`D-044`) and the
measurement gates in [SCORECARD.md](SCORECARD.md).

Status labels (D-030): **`shipped`** · **`in progress`** · **`planned`**.
Claims about speed or friendliness are published only after the corresponding [SCORECARD.md](SCORECARD.md) §6 row
is measured.

---

## Architecture of this plan (D-023, D-024, D-038)

All 14 goals in [VISION.md](VISION.md) are placed — none are dropped. Instead of coupling Core 1.0 stability to
external GPU/TPU/QPU hardware and human-study timelines (the 515-point waterfall that risks the Red/Perl 6 stall),
gencai delivers every hard goal as a **subtractive profile of one small core** on two coordinated tracks:

1. **Core Track (`0.0` → `0.1` → `0.1.1` → `0.2` → `0.3` → `0.4` launch → `Core 1.0`, ~267 Fibonacci pts):**
   One hand-written lossless front end from 0.1 (flat trivia-preserving token stream + token-span AST, D-024 — no
   throwaway parser rewrite), Python 3.10+ stdlib host (D-017/D-023), local money/CSV ledger beachhead (D-027),
   fixed effects + value semantics (D-010/D-033), soft-preview Pyodide playground + H1 Round 1 before freezing 0.2 syntax (0.2),
   single mid-level IR → C back end (0.3), LSP/MCP/packages/20-step tour and first public announcement (0.4), then Core 1.0 compatibility promise.
2. **Independent Profile Tracks (branch off `0.3`'s IR/C runtime and `0.4`'s tooling):**
   - **Track A (`0.5`, ~76 pts):** Arrays, `jax.lax`/`jax.export` GPU & TPU offload (PJRT), supervision trees, WebAssembly, C headers.
   - **Track Q (`0.6`, ~52 pts):** Linear `Qubit` resources, `quantum fn`, OpenQASM 3 & QIR Base, simulator + cloud QPUs.
   - **Track C (`0.7`, ~59 pts):** `mode certified` (implant-class safety-critical profile), `Egress`/`Consent`, SMT proofs, MISRA-oriented C / CompCert, SPDX SBOM.
   - **Track H (`0.8`, ~58 pts, evidence starts in 0.2):** Reversible skins (spoken, explicit-end, localized es/tr/hi), translated error catalogs, constrained voice/intent input, PLIERS think-alouds, preregistered H3 RCT.
   - **`1.x` Scheduled:** Distributed processes, STM `atomic`, hot reload, Datalog rules, restricted hygienic macros, comptime, read-only reflection, reverse-mode autodiff, portable versioned StableHLO bytecode & IREE Metal/Vulkan/NPUs, QIR Adaptive loops, VQE/QAOA, C++ interop, embedding API, JIT if measured need.

---

## Core Track

### Phase 0 — Foundations & Decision Gates (`0.0`) · **shipped** (~11 pts)
**Goal:** Lock every design default with a switch rule, eliminate open markers, enforce stdlib-only and claims gates, and establish transparent governance.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P0-1 | Record strategic decisions `D-002`..`D-038`; sync `SPEC.md` and `SCORECARD.md` | `decisions.md`, `SPEC.md`, `SCORECARD.md` | `tests/test_docs.py` passes (0 open markers, all mandated switch rules present) | 3 | shipped |
| P0-2 | Value-semantics golden tests (`D-033`) in `SPEC.md` | 3 `gencai`/`expect` pairs (list alias, record alias, function mutation) | Pairs validated by `tests/test_docs.py` | 1 | shipped |
| P0-3 | Honest status labels & automated claims gate (`D-030`) | Labels in `README.md`/`ROADMAP.md`; `tests/test_claims.py` | Fails on unqualified superlatives (`fastest`, `as fast as C`, etc.) without a §6 row | 2 | shipped |
| P0-4 | Feature-admission rule (`D-035`) & brief template | `RULES.md` update; `debates/brief-template.md` | Template enforces the 6 required brief sections + Rule 2 sharedlib answer | 1 | shipped |
| P0-5 | Governance & community docs (`D-029`) | `GOVERNANCE.md`, `CONTRIBUTING.md`, `TRADEMARKS.md` (draft), `eep/0000-template.md` | Files exist, linked from `README.md`, Murat authorship intact | 2 | shipped |
| P0-6 | Extended scorecard protocols (`C1–C2`, `D1–D3`, `Q1–Q3`, `A1–A3`, `H1–H3`) | `SCORECARD.md` §4b | Every row has id, protocol, target, and switch rule | 2 | shipped |

### Phase 1 — First Working Version & Installers (`0.1`: step 1a + 1b + 1c) · **in progress** (~26 pts)
**Goal:** A stranger clones the repo or runs the installer with plain Python 3.10+ and runs real money/unit-safe programs with friendly errors in under 60 seconds.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P1-1 | Step 1a compiler: lossless token stream + token-span AST (`D-024`), bidirectional local checker (`D-036`), narrow 0.1 money/unit/trailing-`if` slice (`$`, `% of`, `shares`/`days`, E040/E044), Python codegen with deep-copy value semantics (`D-033`), source maps, examples, README | `bin/gencai run/check/explain`, `gencai/`, `examples/` | All `since: 0.1` SPEC pairs pass (incl. D-002 & D-033); S-01..S-10 + S-11/S-14 pass `code + mention + fix_compiles + vocab_ok`; 0 Python tracebacks leak; Python 3.10/3.11/3.12 CI green | 8 | shipped |
| P1-2 | Structured diagnostics (`D-025`) | `gencai check --format=json` (JSONL with applicability levels) | Schema test over all seeded errors; `fix_compiles` reads fixes from JSON | 3 | shipped |
| P1-3 | Step 1b installers & hardware probe (`D-019`) | `pyproject.toml`, `install.sh`/`uninstall.sh`, `install.ps1`/`gencai.cmd`, CI standalone binaries + `SHA256SUMS.txt`, `gencai hw` (`hw.json` v1 with unified-memory flag), `INSTALL.md` | Faked OS tool tests pass; missing tools never fail; clean temp-HOME install runs `hello.gai` | 8 | shipped |
| P1-4 | Clean-machine quick start in CI (`D-030`) | GitHub Actions workflow executing README quick-start verbatim | Green on Linux, macOS, Windows | 2 | shipped |
| P1-7 | Step 1c native packaging & release automation | `.deb`, signed APT repo on Pages, RPM/AUR/APK, Homebrew tap, Scoop/winget/Choco/MSI, ghcr.io Docker, Nix flake, `tools/setup-publishing.sh`, `tools/release.sh`, `PACKAGING.md` | `.deb` inspects clean; manifest validation passes; `--dry-run` tests pass offline | 5 | planned |

### Phase 1b — Baseline Measurements & Process `par` (`0.1.1`, D-038) · **planned** (~8 pts)
**Goal:** Publish the first measured `SCORECARD.md` §6 rows and deliver safe multi-core CPU parallelism on Python without delaying `0.1`.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P1-5 | First measured benchmark rows (`D-001`, `D-014`) | B1–B4 vs CPython (checks on/off), L2, L3 cold; raw data in `bench/results/` | Budget ≤ 1.5× geomean, no task > 3×; rows record date, machine, versions, 95% CI | 3 | planned |
| P1-6 | Pure `par for`/`map`/`reduce` over CPU processes (`D-019`, `D-022` layer 1) | Syntactic purity check; module-level worker in `gencai/par_runtime.py` + definitions-only `Pool(initializer=...)` (avoids `exec()` `PicklingError` & top-level re-execution); `gencai hw --calibrate` threshold | Output identical to sequential on all golden tests; `fork` + `spawn` tests prove top-level `print` runs once; C1 row shows speed-up with CI; ≤ 5% slowdown below threshold | 5 | planned |

### Phase 2 — Meaning, Safety & Effects (`0.2`) · **planned** (~71 pts)
**Goal:** Deliver the effect system (keystone for parallelism, AI, quantum, and implants), full money/unit/FX algebra, closed phrase grammar (`D-002`), contracts, formatter, and structured concurrency. *(Saves 8 pts over the report by reusing 0.1's lossless token stream under D-024.)*

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P2-1 | `gencai fmt`, zero options (`D-002`, `D-024`) | Formatter over 0.1's lossless token stream incl. trailing-`if` canonicalization | Byte-exact round-trip on corpus + 10⁴ fuzzed files; `fmt(fmt(x)) == fmt(x)` | 5 | planned |
| P2-2 | Full Money, units, FX, `Date`, `Ratio`, `ledger` stdlib (`D-008`, `D-027`) | `settle`, `split`, `convert ... to ... at ...`, user `unit` types; S-12, S-13 | L1 within 1.2× Python `decimal`; 0 split-invariant violations in 10⁵ random cases | 8 | planned |
| P2-3 | Variants, `Option`, exhaustive `match`, `Result` + `?` (`D-006`) | Grammar, exhaustiveness checker, golden tests | Missing-case error includes fix listing missing arms | 5 | planned |
| P2-4 | Fixed effect system (`D-011`) | Inferred at Level 0, required on public Level-1 signatures; `gencai check --effects`; feeds `par` purity | 0 false "pure" verdicts on a 200-program adversarial red-team suite | 8 | planned |
| P2-5 | Runtime contracts `requires`/`ensures` | Per-check switch; messages quote failing contract | Golden tests + per-check overhead reported in scorecard | 5 | planned |
| P2-6 | Closed phrase calls & label table (`D-002`) | Reserved labels `of..per` in signatures; `buy 3 shares of SPY if ...`; S-15, S-16 | VISION line golden test passes; static proof of zero prefix ambiguity in label table | 8 | planned |
| P2-7 | `AI` effect `ask` (`D-032`) | Logged HTTP call via stdlib `urllib`, `Result` return, timeout, fake test provider | Every call logged; unhandled `Err` is compile error; timeout tested | 5 | planned |
| P2-8 | Structured concurrency & channels (`D-022` layers 2–4) | `scope`/`spawn`/`Channel[T]`/`Shared[T]`, effect-driven I/O suspension on Python threads | No task outlives scope; unsynchronized `Shared[T]` rejected at compile time | 8 | planned |
| P2-9 | REPL, closures, comprehensions, generics, multi-file modules, JSON/CSV stdlib | `gencai repl` + core language features (#124 JSON/CSV) | Golden tests for every construct | 8 | planned |
| P2-10 | JSON error catalog & Python-habit fixes (`D-025`, `D-031`) | `messages/en.json`; opt-in local error-frequency log; Python-habit fix table | Lint bans inline diagnostic strings; every habit fix compiles | 3 | planned |
| P2-11 | A1 row: LLM-proxy fix rate (`D-014`, `D-017`) | Local model via stdlib `urllib` on S-01..S-16 (gencai vs Python/Rust/Elm) | Row published, labelled "LLM proxy, not human data"; ≥ Python rate | 3 | planned |
| P2-12 | Soft-preview Pyodide playground & H1 Round 1 (`D-021`) | Minimal browser runner over unmodified stdlib Python backend + first PLIERS think-aloud (5–15 users) before freezing `0.2` phrase syntax / `0.3` IR (public announcement stays at `0.4`) | Headless CI runs examples in Pyodide; H1 Round 1 report + board stories filed | 5 | planned |

### Phase 3 — Native Fast Path (`0.3`) · **planned** (~81 pts)
**Goal:** Achieve measured native performance via one mid-level IR, C codegen, Perceus-style RC + value semantics, native work-stealing/SIMD, and zero-mismatch differential verification against CPython.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P3-1 | Mid-level gencai IR (`D-023`) | Monomorphized IR with explicit copies/RC ops; Python backend regenerated from IR | Python-from-IR passes 100% of golden tests | 8 | planned |
| P3-2 | C back end for typed subset + C compiler discovery (`D-023`) | `gencai build` → native binary; fallback to Python with 1-line note if no C compiler | Golden parity on 6 OS/CPU platforms (tested with faked PATH) | 13 | planned |
| P3-3 | Memory runtime (`D-010`) | Non-atomic Perceus RC + reuse, COW collections, `inout`, `Arena[T]`, thread-safe shared RC (Lean 4) | L4 p99.9 ≤ 1 ms & B3 rows published; ASan/UBSan/LSan 0 leaks on corpus | 13 | planned |
| P3-4 | 34-digit decimal C runtime for `Money` | `exc_decimal.c` | 10⁶ random ops bit-for-bit string-identical to Python `decimal` | 8 | planned |
| P3-5 | Differential fuzzer (CPython oracle, `D-030`) | Random typed-program generator | 0 output mismatches across 10⁵ programs per release | 8 | planned |
| P3-6 | Native parallel runtime & SIMD (`D-019`, `D-022`) | C work-stealing pool + fibers; SIMD multiversioning (x86-64-v2/v3/v4, NEON) from `gencai hw` | C1/C2 rows with 95% CI; exact types bit-identical; `strict` floats match sequential | 13 | planned |
| P3-7 | Native benchmark campaign (`D-014`) | Idiomatic & fastest baselines (C, Rust, Go, Julia, Python) reviewed by non-author; `gencai bench` | Target ≤ 2× idiomatic C per task; every miss published without speed claim | 8 | planned |
| P3-8 | C FFI (`extern fn`, `extern struct` #126 in `unsafe`), generators (`yield`), self tail calls | Features + golden tests | `gencai check --unsafe` audits all `unsafe` blocks; golden tests pass | 5 | planned |
| P3-9 | Content-addressed build cache & optional incremental queries (`D-024`) | Per-function hashed C units; add item-path semantic memoization if L3 > 100 ms | 1-line edit recompiles 1 unit; L3 incremental ≤ 100 ms | 5 | planned |

### Phase 4 — Tooling, AI-Native Ecosystem & Public Announcement (`0.4`) · **planned** (~76 pts)
**Goal:** Ship a complete developer experience (LSP, `gencai mcp`, `gencai fix`, packages, Pyodide playground on the money/CSV beachhead) and execute the first public launch with honest limitations.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P4-1 | Built-in LSP (`gencai lsp`, stdlib JSON-RPC) | Diagnostics, hover types & effects, go-to-def, format, code actions | Scripted LSP tests; p95 latency < 100 ms on 5,000-line file | 13 | planned |
| P4-2 | `gencai mcp` server over LSP engine (`D-031`) | MCP tools: `check`, `explain`, `type-at`, `fix`, `test`, `format` | A3 row: scripted agent repairs 16/16 seeded errors via MCP only | 5 | planned |
| P4-3 | `gencai fix` & `--python-habits` (`D-031`) | Applies `MachineApplicable` fixes only | 100% applied fixes compile; never auto-applies `MaybeIncorrect` | 3 | planned |
| P4-4 | Projects, editions, lockfile (`D-028`) | `gencai new/add/build/test`, `gencai.toml` (<=150-LOC stdlib subset parser diff-tested vs `tomllib`), `gencai.lock.json` (SHA-256), `edition = "2027"` | Lockfile reproduces identical tree on Linux, macOS, Windows | 8 | planned |
| P4-5 | gencai → Python wheels (`D-034`) | `gencai build --wheel`; PyPI trusted-publishing workflow | `pip install` imports and executes gencai module from Python | 5 | planned |
| P4-6 | Public browser playground & 20-step Money/CSV tour (`D-027`) | Expand `0.2` soft-preview Pyodide site into full GitHub Pages 20-step Money/CSV tour | All 20 tour steps pass in headless CI; cold load measured | 8 | planned |
| P4-7 | Machine-readable docs (`D-031`) | `llms.txt`, `llms-full.txt`, per-error `.md` pages, `AGENTS.md` | Every error code has a page; zero broken links | 3 | planned |
| P4-8 | Validated corpus & A2 row (`D-031`) | HumanEval-164 ported (MultiPL-E style), Apache-2.0; pass@1 on ≥ 3 models | A2 row published per model and date | 8 | planned |
| P4-9 | Traits, record methods, coherent static overloading (`D-015`), derived codecs (#124), property tests, `gencai doc` | Features + stdlib docs | Cross-module ambiguous overloads rejected at definition; docs build clean | 13 | planned |
| P4-10 | Editor grammars & VS Code extension | TextMate + tree-sitter grammars; VS Code extension bundling `gencai lsp` | Highlighting tests pass on all examples | 5 | planned |
| P4-11 | Code signing hooks & optional signed binaries (`D-029`/step 1c) | Apple notarization & Windows Authenticode hooks (enabled when Murat activates certs) | Clean verification where enabled; honest SmartScreen/Gatekeeper docs otherwise | 3 | planned |
| P4-12 | Public announcement (`D-030`) | Murat's launch post: status labels, scorecard links, known limitations, transparency log | `tests/test_claims.py` & all Phase 4 gates green | 2 | planned |

### Phase 9 — Core `1.0` Stability (independent of Track A/Q/C/H completion, D-038) · **planned** (~17 pts, or 30 if P9-3 fires)
**Goal:** Freeze Core Edition 2027 with a written compatibility promise and standalone conformance suite once Core 0.4 has real-world usage.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P9-1 | Compatibility promise & edition freeze (`D-037`) | `COMPATIBILITY.md`; `gencai fix --edition`; compatibility switches kept ≥ 2 yrs | Old-edition corpus compiles unchanged | 5 | planned |
| P9-2 | Standalone conformance suite & core semantics | `conformance/` | Both Python and C back ends pass; independent module re-implementation passes | 8 | planned |
| P9-3 | Front-end speed gate (`D-023`) | Measured L3 cold/incremental rows; self-host front end via C only if switch rule fires | Decision entry with measured L3 data | 13 (if triggered) | planned |
| P9-4 | Governance & funding review (`D-029`) | Evaluate steering council / foundation against triggers; publish finances if sponsored | Decision entry recorded | 2 | planned |
| P9-5 | Core 1.0 launch | Announcement with scorecard, known limitations, and Profile track statuses | All Core gates green | 2 | planned |

---

## Independent Profile Tracks (branch off `0.3` IR/C and `0.4` tooling)

### Track A (`0.5`) — Arrays, Accelerators, Supervision & Portability · **planned** (~76 pts)
**Gate:** `D1–D3` rows published on ≥ 2 GPU vendors + 1 TPU; placement explained; every array golden test passes within tolerance.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P5-1 | `Array[T]` (bounded/static shapes), whole-array ops, associative reductions, SoA layout | Types, stdlib, golden tests | 50 array golden tests pass | 13 | planned |
| P5-2 | CPU array lowering in C back end | Loops + SIMD + work-stealing pool | CPU baseline rows vs NumPy | 8 | planned |
| P5-3 | `jax.lax`/`jax.numpy` offload via `jax.jit`/`jax.export` + compile cache (`D-019`, `D-023`) | Pure `Array[T]` IR lowered to optional user JAX/PJRT (6-month stability guarantee); graceful CPU fallback | D1 & D3 rows pass within tolerance; missing JAX → CPU + 1-line note | 13 | planned |
| P5-4 | Install-calibrated placement cost model (`D-019`) | `gencai hw --calibrate`, `--explain-placement` | D2 row: picks faster device in ≥ 90% of 40-case size sweep | 8 | planned |
| P5-5 | Cross-device numerics contract (`D-026`) | `strict` mode, explicit matmul precision, tolerance table | Golden tests per dtype and device | 5 | planned |
| P5-6 | Query comprehensions (`from … where … select`, `D-015`) + anonymous records | Typed loop lowering | Golden tests match Python reference | 8 | planned |
| P5-7 | Supervised processes (`D-022` layer 5) | `supervise` with restart strategies; value-copied messages | Crash-injection tests: child restarts within policy, parent survives | 8 | planned |
| P5-8 | WebAssembly (`wasm32-wasi` caps #125) & cross-compilation | `gencai build --target` via `clang`/`zig cc` | Runs in wasmtime & browser; cross-built Linux ARM64 binary passes CI | 8 | planned |
| P5-9 | C header import (`use c "m.h"`, `D-034`) & PGO (`gencai build --pgo`) | Header importer + PGO flag | Imports libm/zlib headers; PGO scorecard row reported | 5 | planned |

### Track Q (`0.6`) — Quantum-Ready · **planned** (~52 pts)
**Gate:** `Q1–Q3` rows published; external OpenQASM 3 parser validates output; ≥ 1 dated real-QPU run per provider before any "runs on QPU" claim.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P6-1 | Linear `resource` types (`Qubit`, `File`, `GpuBuffer`, `D-020`) | Copy, leak, and use-after-consume errors with fixes | Golden error tests pass | 8 | planned |
| P6-2 | `quantum fn` kernels, gate stdlib, `measure` (`Measure` effect), resource estimator | Kernel subset + `gencai check` resource estimate (qubits, 2Q gates, depth) | `measure` inside `qfree` rejected at compile time | 8 | planned |
| P6-3 | OpenQASM 3 text emitter (`D-020`, `D-023`) | `gencai build --qasm` | Q1: CI parses emitted QASM3 with external OpenQASM 3 parser | 5 | planned |
| P6-4 | Built-in statevector simulator (Python ≤ 16q, C ≤ 26q) + seeded replay (#127) | `run(kernel, on: simulator)`, `expect_distribution` | Q1/Q2: Bell/GHZ/Grover/QFT match exact amplitudes ≤ 1e-12; replay bit-identical | 8 | planned |
| P6-5 | Cloud QPU plugins (Braket, IBM, Azure) + async `Job` + explicit paid-QPU gate | `on qpu("...")` via optional Python interop | Q3: unconfirmed billable QPU is a compile error; dated QPU run logged | 8 | planned |
| P6-6 | Auto-uncompute (`with ancilla`), auto-adjoint, auto-controlled (`qfree` only) | Compiler lowering | Uncomputed ancillas verified back in \|0⟩ in simulator | 5 | planned |
| P6-7 | QIR Base emitter & hardware capability profile checks | `gencai build --qir` | Capability mismatch rejected at compile time with clear target-profile error | 5 | planned |
| P6-8 | Quantum algorithm stdlib (Grover, QFT, QPE) + optional GPU simulator bridge | `quantum` stdlib | Q1–Q3 rows updated | 5 | planned |

### Track C (`0.7`) — Certified Safety-Critical & Implant-Class Profile · **planned** (~59 pts)
**Gate:** Demo controller builds as MISRA-oriented C under `gcc -Werror` (and CompCert where installed), two clean builds are bit-identical, SPDX SBOM validates, and 30/30 leak tests are rejected.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P7-1 | `mode certified` subset (`D-021`) | No heap after init, bounded loops/recursion, banned effects, `Fixed[q]`, physical units (µA, µC/cm², Hz), range types, explicit C layout (#126) | 60 conforming + 60 violating programs classified 100% accurately | 13 | planned |
| P7-2 | Information-flow labels & consent capability (#125) | `Neural`/`Personal` labels; `Egress` requires `Consent` capability | 30 leak programs rejected; 30 compliant accepted | 8 | planned |
| P7-3 | Static bounds report | Max stack depth, loop-bound products, heap = 0 (JSON) | Matches hand-computed bounds on 10 reference programs | 5 | planned |
| P7-4 | Optional SMT contract prover (`gencai prove`) | SMT-LIB2 text emission to optional `z3`/`cvc5` | Overflow, div-by-zero, and bounds discharged or pinpointed on demo | 13 | planned |
| P7-5 | MISRA-oriented C emission (`gencai build --certified`) | Subset C output compatible with CompCert | `gcc -Wall -Wextra -Werror` clean; CompCert clean where installed | 8 | planned |
| P7-6 | Evidence pack | Reproducible builds, stdlib SPDX SBOM writer, `@req("...")` traceability matrix | Two clean builds bit-identical; SBOM schema-valid | 5 | planned |
| P7-7 | Simulated closed-loop stimulator demo | `examples/certified/` with charge-density contract, staged commit, "not a medical device" notice | Contract violations caught; no irreversible action without confirmation | 5 | planned |
| P7-8 | Qualification roadmap (`IEC 62304 Class C`) | Ferrocene precedent, cost, partner requirements, go/no-go decision at 1.0 | Decision entry recorded | 2 | planned |

### Track H (`0.8`, starts at `0.2`) — Human Interface, Skins & Empirical Evidence · **planned** (~58 pts)
**Gate:** Every skin round-trips byte-identically through `gencai fmt`; H3 preregistered RCT complete before any "friendlier than Python" claim.

| ID | Task | Deliverable | Acceptance test / metric | Size | Status |
|---|---|---|---|---|---|
| P8-1 | Spoken-name table, `gencai speak`, explicit-end skin | Reversible skins over lossless token stream | Byte-identical round-trip on entire corpus | 5 | planned |
| P8-2 | Localized keyword skins (Spanish, Turkish SOV, Hindi non-Latin) | Skin specs + grammar tests | Byte-identical round-trip + native-speaker review per skin | 8 | planned |
| P8-3 | Translated JSON error catalogs (`messages/{es,tr,hi}.json`) | Localized diagnostics | `vocab_ok` holds per language; 100% error codes covered | 5 | planned |
| P8-4 | Unicode identifier bidi & confusable lint | Trojan-Source defense | Bidi/confusable attack fixtures rejected | 3 | planned |
| P8-5 | Constrained-input front end (`gencai intent`) | Grammar-constrained voice/LLM intent → canonical preview → confirm-before-commit | 0 edits applied without confirmation; decoder output 100% parseable | 8 | planned |
| P8-6 | PLIERS think-aloud studies (3 rounds × 5–15 participants) | H1 reports & board stories | Each round yields concrete issues/stories | 8 | planned |
| P8-7 | Opt-in playground telemetry & diagnostic A/B tests | Consent screen + H2 metrics | H2 row published with 95% CI | 8 | planned |
| P8-8 | Preregistered H3 RCT (gencai vs Python vs Randomo + Token Accuracy Maps) | Protocol, raw data, analysis (`n ≈ 63(1-ρ)`) | H3 row published; unassisted/AI-assisted/retention reported separately | 13 | planned |

### Scheduled for `1.x` (not dropped; admitted via `D-035`) · **planned**
Distributed processes (`D-022` layer 6), STM `atomic` on `Shared[T]`, hot code reloading, stratified Datalog `rules` (`D-015`), restricted hygienic macros, compile-time evaluation (`comptime`), read-only reflection, reverse-mode autodiff via JAX/Enzyme, IREE route for Metal/Vulkan & vendor NPUs, QIR Adaptive loops, variational VQE/QAOA libraries, C++ interop, embeddable scripting C API, mobile/phone targets, and a JIT tier *only if* scorecard rows show an AOT gap.

---

## Dedicated Track: Concurrency & Parallelism (VISION 14, D-022)

| Layer | Construct | Race-freedom & semantics | Release | Runtime back end | Acceptance gate |
|---|---|---|---|---|---|
| 1. Parallel loops & data-parallel maps | `par for`, `par map`, `par reduce` (associative op) | Pure code only (syntactic in 0.1.1; effect-checked in 0.2); value semantics prevents aliasing | **0.1.1** → **0.3** | Python `multiprocessing` (0.1.1) → C work-stealing pool (0.3) | C1 row: ≥ 0.5× cores speed-up above calibrated size; ≤ 5% slowdown below |
| 2. Structured concurrency | `scope` + `spawn` | Tasks cannot outlive lexical `scope`; cancellation propagates | **0.2** → **0.3** | Python threads (0.2) → C fibers/work-stealing (0.3) | Zero leaked tasks across normal & error exits |
| 3. Async I/O without function colouring | Effect-driven suspension (`uses Network`/`Disk`) | No `async`/`await` keyword split; pure callers cannot silently suspend | **0.2** → **0.3** | Thread-backed I/O (0.2) → non-blocking C fiber scheduler (0.3) | Concurrent I/O tests pass without colour duplication |
| 4. Channels & controlled shared state | `Channel[T]`, `Shared[T]` | Values copied/moved across channels; shared mutation only via `Shared[T]` (mutex/atomic); `Unknown` interop excluded from proof | **0.2** → **0.3** | Python queue/locks (0.2) → C lock/atomic runtime (0.3) | Unsynchronized cross-task mutation is a compile error |
| 5. SIMD / vectorization | Auto-vectorized pure loops (0.3); explicit `Vec[T, n]` (0.5) | Multiversioned from `gencai hw` (SSE4.2/AVX2/AVX-512/NEON); `strict` mode fixes FP reduction order | **0.3** → **0.5** | C compiler vectorization + dispatch | C2 row: ≥ 1.5× over scalar single-thread C; exact types bit-identical |
| 6. Supervision trees | `supervise` (one-for-one / rest-for-one) | Isolated processes communicating by copied values ("let it crash") | **0.5** (Track A) | C process/actor runtime | Crash-injection tests: child restarts within policy, parent survives |
| 7. Accelerator & distributed scaling | Pure `Array[T]` → GPU/TPU (0.5); distributed processes with same API (1.x) | Purity + cost-model placement (0.5); location-transparent message passing (1.x) | **0.5** → **1.x** | `jax.lax`/`jax.export` → PJRT (0.5); portable StableHLO/IREE & networked runtime (1.x) | D1–D3 rows (0.5); multi-node fault-injection suite (1.x) |

---

## Placement of All 14 VISION Goals (none dropped)

| # | VISION goal | Initial landing | Full / expanded landing | Status |
|---|---|---|---|---|
| 1 | Learnability (progressive disclosure, one canonical form) | **0.1** (Level 0 dial, `print "hello"`, vocab-limited errors) | **0.2** (`gencai fmt`), **0.8** (skins & H3 RCT) | in progress |
| 2 | Readability (near-English, precise; money/units/%) | **0.1** (`$`, `% of`, `shares`/`days`, trailing `if`) | **0.2** (closed phrase labels `buy 3 shares of SPY`, full Money/FX/Date) | in progress |
| 3 | Writing speed (inference + AI-native workflow) | **0.1** (bidirectional local inference, JSON diagnostics) | **0.2** (`AI` effect `ask`), **0.4** (`gencai mcp`, `gencai fix`, HumanEval corpus) | in progress |
| 4 | Friendly errors (plain English + concrete fix) | **0.1** (code, caret, level-checked fix, `explain`) | **0.2** (`messages/en.json`, A1 proxy), **0.8** (es/tr/hi catalogs & H2/H3) | in progress |
| 5 | Safety (no null, no races, effects, contracts) | **0.1** (no null, checked Int64, value semantics, E040) | **0.2** (Option/Result/effects/contracts), **0.3** (Perceus RC), **0.7** (proved contracts) | in progress |
| 6 | Run speed (tiered execution, near-C native) | **0.1.1** (baseline vs CPython; no speed claim) | **0.3** (C back end, B1–B4 & L4 rows), **0.5** (arrays + PGO), **1.x** (JIT if needed) | planned |
| 7 | Build speed (incremental, content-addressed) | **0.1** (L3 cold ≤ 200 ms/1k lines) | **0.3** (content-addressed C cache; L3 incremental ≤ 100 ms) | planned |
| 8 | Portability (Linux/macOS/Windows/Wasm/GPU/phones) | **0.1** (6 OS/CPU installers & binaries) | **0.4** (Pyodide browser playground), **0.5** (native Wasm + cross-compile), **1.x** (phones) | planned |
| 9 | Interop (Python day one, C/C++ later) | **0.1** (`use python` + source maps) | **0.3** (C `extern fn`), **0.4** (Python wheels), **0.5** (C headers), **1.x** (C++) | in progress |
| 10 | Installs everywhere (scripts, pipx, native packages, binaries) | **0.1** (step 1b installers/binaries + step 1c APT/Homebrew/winget/etc.) | **0.4** (code signing hooks active when Murat supplies certs) | planned |
| 11 | Uses all the hardware (CPU/SIMD/GPU/TPU/NPU, honest tolerances) | **0.1** (`gencai hw` probe), **0.1.1** (CPU `par`) | **0.3** (C pool + SIMD), **0.5** (`jax.export`/PJRT GPU & TPU), **1.x** (portable StableHLO/IREE/NPUs) | planned |
| 12 | Quantum-ready (linear qubits, QASM3/QIR, simulators & QPUs) | **0.1** (`quantum` keyword reserved) | **0.6** (Track Q: linear Qubit, simulator, QASM3/QIR Base, opt-in QPUs), **1.x** (Adaptive/VQE) | planned |
| 13 | Best human interface & implant-class certified profile | **0.2** (locality lints, JSON catalog, Unicode confusables) | **0.7** (Track C: `mode certified`, `Egress`/`Consent`, CompCert, SBOM), **0.8** (Track H: skins, voice, RCT) | planned |
| 14 | Concurrency & parallelism built in | **0.1.1** (`par` processes) | **0.2** (`scope`/`spawn`/channels), **0.3** (C fibers/SIMD), **0.5** (supervision/GPU), **1.x** (distributed) | planned |

---

## Shared Library Copy Candidates (House Rule 2, D-018)

gencai **never imports** from `~/swhouse/libs/sharedlib` (`D-017`). When the following generic modules are
implemented here, the builder copies each (with its unit tests) into `~/swhouse/libs/sharedlib` in the same session:

- `money` (0.2): decimal128 arithmetic, `settle`, largest-remainder `split`.
- `benchstats` (0.1.1 / 0.3): Kalibera–Jones run plan, geometric mean, bootstrap 95% CIs.
- `hwprofile` (0.1 step 1b): stdlib OS/CPU/SIMD/RAM/GPU/NPU detection + JSON schema.
- `jsonrpc_stdio` (0.4): stdlib JSON-RPC 2.0 stdio transport shared by LSP and MCP.
- `statevector` (0.6): small seeded statevector simulator.
- `sbom` (0.7): minimal SPDX SBOM generator.
- Compiler internals (lexer, parser, checker, IR, back ends) stay in `gencai/` only.
