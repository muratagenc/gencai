# Excession decisions (newest at the bottom)

Format: ## D-NNN YYYY-MM-DD short title / Decision / Why / Dissent / Status
All entries below: Step 0, decided by [opus] after debate round 1; Murat has final say. Decision round decide-1 (2026-12-02) rewrote D-002, D-010, D-015, D-017, D-018 and added D-019..D-022 and D-033; plan-1 (2026-12-02) recorded D-023..D-032 and D-034..D-038, and reconciled D-002/D-019/D-022; step 1a (2026-12-02) added D-039..D-041.

## D-001 2026-12-02 0.1 compiles to Python; no speed claim before 0.3
Decision: Keep the roadmap. 0.1 emits Python. Its speed is reported as a measured ratio vs CPython with all checks on (budget ≤1.5× geomean, no task >3×).
Why: Python output gives the ecosystem on day one. Checked Int overflow, `Any` checks and unit checks all add cost, so a ≤1.05× target would be broken by construction.
Dissent: sonnet proposed ≤1.05×. Rejected (claude-code-1's overhead argument).
Status: decided.

## D-002 2026-12-02 English-like word order through a closed phrase grammar; one canonical form
Decision (supersedes the Step-0 "no English" text; VISION item 2 is delivered, not rejected):
1. **Labels.** A closed reserved set `of to from at by with into over per` may label parameters: `fn buy(qty: Qty[shares], of sym: Symbol)`. A call is then written as a phrase, `buy 3 shares of SPY`. Labels are part of the overload key (D-015). No user-defined labels in 0.x.
2. **Quantities are ordinary values.** `3 shares`, `200 days` are `Qty`/`Duration` literals (SPEC §5), so `let n = 3 shares; buy n of SPY` composes. Unit words come from a closed stdlib table plus declared `unit` types; an unknown or clashing unit is an error at the literal. No count-noun syntax in signatures.
3. **Trailing `if`.** Allowed after one simple statement (not an expression, no `else`): `STMT if COND`. Only one guard per statement. No `unless` (it would be a synonym of `if not`).
4. **`of` after a `%` literal** is the percent operator; everywhere else it is a label (lexical rule).
5. **Names in a guard must be bound** (no implicit subject): `price` must be a parameter, `let`/`var`, or a field (`SPY.price`).
6. **`exc fmt`** emits the trailing form when the statement is a single command call with no `else` and the line fits in 80 columns; otherwise the block form. `fmt(fmt(x)) == fmt(x)` is a 0.2 property test.
Golden examples (SPEC §9): the VISION sentence parses unchanged (0.2); `buy 3 share of SPY` → E043 (unknown unit, did you mean `shares`); `x = a if b if c` → E044 (one trailing `if`, on statements only). (Renumbered from E040/E041 in plan-1 to avoid colliding with SPEC §5's Money±Qty E040 and currency-mismatch E041.)
Why: AppleScript/COBOL fail through open word order; Inform 7 / ACE work with a closed phrase grammar (report, "human language" note). Fixed labels + typed literals give the VISION sentence with one parse. gemini: quantities stay first-class values. deepseek: error codes E043/E044 avoid collision with E040/E041.
Switch rule: if the LLM-proxy fix rate on seeded phrase errors S-14..S-16 is below Python's rate on comparable errors, shrink the label set; if ≥3 real programs need a label outside the set, add it by EEP.
Dissent: sonnet wanted `unless` (rejected: synonym). claude-code-2 wanted count nouns in signatures (rejected: duplicates `Qty`, breaks `let n = 3 shares`). deepseek preferred deferring trailing `if` to 0.2 (kept in 0.1's narrow slice to match step1-brief.md).
Release: 0.1 (narrow slice: `$` USD, `% of`, `shares`/`days` literals, E040 Money±Qty check, single-statement trailing `if` + E044, reserved label words); 0.2 (closed phrase labels `of..per`, full Money/FX/`settle`/`split`, user units, E041–E043, `exc fmt`).
Status: decided.

## D-003 `print "hello"` via a statement-level command call
Decision: `IDENT arg, ...` at the start of a statement is a call only if the next token cannot continue a binary expression. `print -x` gives E013 with the fix `print(-x)`.
Why: Meets VISION's learnability goal while keeping the grammar unambiguous (gemini raised the clash).
Dissent: gemini preferred plain `print("hello")`. Kept the command call because VISION names it explicitly. The rule is narrow and has seeded error S-08.
Status: decided.

## D-004 Names need `let`/`var`; conditions must be Bool; no block colon; tabs are an error
Decision: See SPEC §2.
Why: Each rule removes a silent Python bug class (typo creates a new variable; truthiness). Dropping the colon removes a syntax-error class. That part is a hypothesis, measured with S-01.
Dissent: none recorded.
Status: decided.

## D-005 `%` is only for percent; `mod` and `div` are words
Decision: `5% of x` is percent. Modulo is `mod`, floor division is `div`.
Why: [opus] found that `%` cannot be both the percent suffix and modulo without ambiguity (`5% of $x` vs `a % b`).
Dissent: none yet. Python users will type `%` out of habit, so E-code it with a fix.
Status: decided.

## D-006 No null
Decision: 0.1 has no null value; a failed lookup is a runtime error. `Option` + `match` come in 0.2.
Why: Keeps 0.1 small and meets VISION's safety goal.
Status: decided.

## D-007 The spec owns the semantics: Int64 with checked overflow, Float64, `/` gives a Float
Decision: SPEC §3. Every golden test must pass on both the Python backend and the C backend.
Why: claude-code-2. Python's unbounded ints and banker's `round` would otherwise leak into 0.3 C. Verified: `round(2.5)` → 2 on CPython 3.12.
Dissent: chatgpt. This is a semantic commitment with a run-time cost in Python. Accepted; the cost is reported through the per-check switch.
Status: decided.

## D-008 Money algebra and split
Decision: SPEC §5 table. Exact decimal128 arithmetic, settled only explicitly or for display. `Money / Int` is an error with fixes `split` or `settle`. `Money/Money` gives a Ratio. `Money/Qty` gives a price. FX conversion only with an explicit dated rate. `split`: largest remainder, n>0, sign follows x, remainder goes to the first parts.
Why: sonnet/haiku (no floats; `Decimal(1)/3*3` = 0.999…, verified), gemini (division needs more than split), kimi (edge cases). Split invariants checked: 0 violations in 100 000 random cases.
Dissent: claude-code-1 wanted all money division to be an error. Narrowed per gemini.
Status: decided, implemented in 0.2.

## D-009 Level 0 is inferred static typing; interop values are `Any` with first-order checks
Decision: No dynamic duck-typed level. `Any` exists only at the Python boundary and is checked on first concrete use.
Why: gemini (Takikawa 2016 overheads). Reversible, because no code depends on it yet.
Dissent: kimi/chatgpt: the gradual strategy should stay OPEN. Partly accepted: the cost is measured in L2 before 0.3 commits to it.
Status: decided for 0.1; reviewed at 0.3.

## D-010 2026-12-02 Memory model for the "owned" level: value semantics + RC with reuse
Decision: Value semantics for lists and records everywhere (D-033). C back end (0.3): non-atomic RC with Perceus-style drop/reuse, copy-on-write collections, `inout` parameters, inferred moves, `Arena[T]` for graphs, no user-visible lifetimes. `mode certified` (D-021): no heap after initialisation.
Thread crossing (gemini, chatgpt): a value shared across threads must never be counted non-atomically. Guarantee fixed now: values passed into `par`/`spawn` are either borrowed for the lifetime of the structured scope (no count changes) or marked shared and counted atomically (Lean 4's approach: Ullrich & de Moura, "Counting Immutable Beans", IFL 2019, arXiv:1908.05647). The representation is chosen in 0.3 by measurement.
0.1 (Python back end) guarantees source-level ownership checking only; pause times are CPython's and are not claimed.
Why: Perceus (Reinking, Xie, de Moura, Leijen, PLDI 2021; DOI to be verified by haiku) and Lean 4 show RC + reuse for functional code; Hylo shows value semantics without lifetimes; Rust's lifetimes cost learnability (report D-010 row).
Switch rule: first measurable in 0.3. L4 p99.9 pause > 1 ms on a deep drop → budgeted deferred frees become the default. B3 > 2× idiomatic Rust → arena inference for that allocation pattern. Atomic-count overhead > 10% on the D-022 parallel benchmarks → switch shared values to scope-borrowing only.
Dissent: haiku proposed p99 > 10 ms (rejected: SPEC promises no GC pauses for `owned`).
Release: 0.3 (C back end); ownership checks 0.2.
Status: decided.

## D-011 Effects in 0.2; keywords reserved in 0.1
Decision: Reserve `uses effect owned unsafe ensures requires mode match type` (E001). Interop calls get effect `Unknown`. Effects are a static guarantee only.
Why: claude-code-2 (later releases must not break user code), sonnet (Python cannot enforce effects at run time).
Status: decided.

## D-012 Error style: code, location, fix as code, vocabulary limited by level; AI fixes never applied silently
Decision: SPEC §7.
Why: claude-code-2 (Marceau 2011 language levels), sonnet (AI fixes shown as a diff).
Dissent: claude-code-2's "evidence says friendlier errors don't work" was overstated. gemini cited Becker 2019 (mixed evidence). Recorded as a hypothesis, not a result.
Status: decided.

## D-013 Interop: `use python` in 0.1, C in 0.3; source maps required in 0.1
Decision: `use python` lands in 0.1 with source-mapped `.exc` tracebacks; C interop arrives in 0.3 (expanded in D-034).
Why: sonnet. Tracebacks must show `.exc` lines.
Status: decided.

## D-014 Scorecard method
Decision: CLBG tasks plus idiomatic baselines plus Excession tasks L1–L4. Kalibera & Jones protocol. Per-task ratios first; one task >2× worse blocks a release. Human study marked not measurable; LLM proxy labelled. Power uses n≈63(1−ρ) for paired designs, with counterbalancing.
Why: claude-code-2, gemini, chatgpt, haiku, kimi (kimi corrected the paired-n claim; [opus] re-derived it: σ_d² = 2σ²(1−ρ)).
Status: decided.

## D-015 2026-12-02 Multiple dispatch, queries and rules enter in restricted forms
Decision (VISION goals kept; free forms are what is restricted):
- **Multiple dispatch (Julia)** = static overloading on all argument types (labels included, D-002) plus traits, resolved at compile time. Coherence rule, checkable locally: (a) overloads generic in any position may only be written in the function's own module; (b) another module may add an overload only if every position is a concrete type and at least one type is its own; (c) overloads travel with the function or the type, and module import cycles are an error. Then two colliding overloads `f(Foo, Bar)` can only be written by a module that sees both, so ambiguity is an error at definition, never at the call. Closes gemini's `f(Foo, T: Tr)` vs `f(U: Tr, Bar)` hole by forbidding both outside `f`'s module. No open runtime multimethods. Release 0.4.
- **SQL** → query comprehensions over `series`/tables (`from x in t where … select …`), typed, compiled to loops. Release 0.5 (Track A).
- **Prolog** → stratified Datalog as a library (`rules`), no cut, no unification on arbitrary terms, termination guaranteed. Release 1.x.
- Kept bans (they remove no VISION goal): truthiness; implicit numeric/currency conversion; free word order (D-002 delivers English-like code instead); user macros and operator overloading in 0.x (restricted hygienic macros 1.x).
Why: Julia correctness debt, Fortress dispatch cost, Prolog cut, Scala implicits (report D-015 row); coherence after Rust's orphan rule.
Switch rule: if 3 real programs need open extension, add dynamic dispatch on the first argument only through trait objects. If compile time for overload resolution exceeds 10% of L3 cold compile, cap overload sets per name.
Dissent: chatgpt asked for a cross-module collision example in SPEC (accepted; added at 0.4 with the feature).
Status: decided.

## D-016 Executable docs and a Step-0 acceptance checklist (not quotas)
Decision: Use `excession`/`expect` pairs and `seeded` records (claude-code-1). `tests/test_docs.py` checks the shape: every excession block is paired, ≥10 examples for 0.1, 10 seeded errors with all fields, and every D-entry has Decision/Why/Status.
Why: kimi: a `grep -c` quota can be gamed. The test checks completeness of structure instead.
Status: decided.

## D-017 2026-12-02 Dependencies: standard library only (Murat's order)
Decision: Excession is a public product. The toolchain (`excession/`) and its tests use only the Python 3.10+ standard library: no sharedlib, claude_cli or pip packages. The scaffold's sharedlib imports are removed from `excession/__main__.py`. House rule 2 runs one way: generic code written here is COPIED into ~/swhouse/libs/sharedlib for other projects; Excession never imports it. Measurement tools call a local model over HTTP with `urllib`, not `sharedlib.ollama`.
Why: anyone who clones the repo must run it with plain Python. Verified 2026-12-02: `python3 -I -m unittest discover -s tests -t .` failed with `ModuleNotFoundError: No module named 'sharedlib'` before the fix.
Switch rule: none (owner decision). Gate: `tests/test_stdlib_only.py` (AST scan against `sys.stdlib_module_names` minus modules added after 3.10). When CI exists, run it on 3.10 and on the newest Python.
Dissent: gemini preferred a pinned 3.10 module allowlist (rejected for now: the 3.10 CI run is the real check; the deny-list covers the known gap, `tomllib`).
Status: decided.

## D-018 2026-12-02 Rule 2 (shared library): copy, never import
Decision: `money` (decimal Money, settle, split by largest remainder) and `benchstats` (bootstrap CI, geomean, Kalibera–Jones run plan) are generic. When Excession writes them (0.2 and 0.3), the builder copies each into ~/swhouse/libs/sharedlib with its tests in the same session. The compiler (parser, checker, back ends) stays here.
Why: house rule 2 plus D-017.
Switch rule: if the two copies drift (a bug fixed in one only), add a diff check to `proj test all`.
Status: decided.

## D-019 2026-12-02 Hardware: detect everything, use what is safe, claim only what is measured
Decision:
- **Profile.** `exc hw` and the installer write `~/.config/excession/hw.json`: CPU arch, cores/threads, SIMD (SSE4.2/AVX2/AVX-512/NEON/SVE), RAM, GPUs (NVIDIA CUDA, AMD ROCm, Apple Metal, Intel), NPUs/TPUs (Google TPU, Apple Neural Engine, Intel/Qualcomm NPU), driver versions, and a fingerprint. Detection reads OS files (`/proc/cpuinfo`, `/sys`, `sysctl`), may run vendor tools by absolute path with a 2 s timeout, never fails (unknown = "not detected"), and re-runs when the fingerprint changes. `exc hw --explain` shows the device each construct would use.
- **No device code.** Pure `par for`/`map`/`reduce` (D-022) runs on all CPU cores; pure array/tensor functions go to GPU/TPU through a cost model; CPU fallback is automatic and logged, never silent.
- **Results.** Exact types (Int, Money, Bool) bit-identical on every device; floats within a per-dtype tolerance declared in the golden test (D-026); `strict` mode fixes the reduction order.
- **Releases.** 0.1: detect and report (`exc hw`). 0.1.1: pure `par` over processes above a calibrated size (D-022, D-038). 0.3: C thread pool + SIMD multiversioning from the profile. 0.5 (Track A): pure `Array[T]` IR lowered to `jax.lax`/`jax.numpy` via user-installed `jax.jit`/`jax.export` (6-month compatibility guarantee; CUDA, ROCm, TPU; compiler stays stdlib-only). 1.x: versioned portable StableHLO bytecode / IREE for standalone C (Metal/Vulkan) and vendor NPUs.
- **Claims gate.** "Uses your GPU/TPU" is published only after SCORECARD has a device row (device, driver, speed-up vs CPU with 95% CI) on ≥2 vendors and the golden tests pass on that device.
Why: report D-019 row (PJRT, launch overhead, jax-metal skew); `heterogeneous_hardware.md:59-64` (pretty-printed/raw StableHLO text has no compatibility guarantee, whereas `jax.export` guarantees 6-month forward compatibility); sonnet (float non-associativity; no silent fallback).
Switch rule: placement picks the slower device in >10% of the size sweep → recalibrate the cost model; the `jax.export`/PJRT path fails on a vendor → that vendor moves to IREE; a device exceeds tolerance → disabled for that dtype.
Status: decided.

## D-020 2026-12-02 Quantum: linear qubits, measurement as an effect, OpenQASM 3 first
Decision: `Qubit` is a **linear** resource: it cannot be copied (no-cloning) and must be consumed by `measure` (returns Bool, effect `Measure`) or by an explicit `discard q` (traces the qubit out; no hidden measurement). `quantum fn` is a kernel subset; automatic uncomputation and `adjoint` only for `qfree` code (Silq). Output: OpenQASM 3 first, then QIR Base. Built-in statevector simulator with seeded replay (golden test: Bell pair, 10 000 shots, |P(00)−0.5| < 0.02 at a fixed seed). Cloud QPUs through optional Python packages; a billable QPU is never chosen automatically.
Why: report D-020 row (Guppy, Silq, Braket/QDK formats). chatgpt: dropping a qubit is a partial trace, not a measurement, so the language makes discard explicit rather than calling affine types unsound.
Switch rule: a provider rejects valid QASM3 features → emit that provider's profile subset; QIR Adaptive is added when a target used by users needs loops.
Dissent: sonnet proposed affine qubits (rejected: silent drop hides entanglement loss).
Release: 0.6; QIR Adaptive 1.x. Reserved word `quantum` from 0.1.
Status: decided.

## D-021 2026-12-02 Human interface and the certified (implant-class) profile
Decision:
- **Syntax and errors (now).** Locality rules: max-nesting lint, full-word names in the stdlib, no garden-path grammar (D-002 phrase grammar is closed). Errors follow D-012 and D-025; measured by the LLM-proxy fix rate (SCORECARD §3), a soft-preview Pyodide playground + H1 Round 1 think-aloud pulled forward to 0.2 (before freezing 0.2 phrase syntax / 0.3 IR; public announcement stays at 0.4), and the H3 human study (0.8).
- **Languages.** English canonical keywords. Translatable error catalog from 0.2. Reversible skins (localized keywords, explicit-end, spoken names) in 0.8; a skin that does not round-trip through `exc fmt` does not ship. Unicode identifiers with bidi/confusable lint from 0.2.
- **`mode certified`** (implant-class): the subset with no heap after initialisation, no recursion without a proven bound, no `unsafe`, no `Unknown` effect, bounded loops, `requires`/`ensures` contracts checked statically where possible, an `Egress` effect gated by a `Consent` capability for every path where data leaves the device, MISRA-oriented C emission targeting CompCert, and a static WCET/stack bounds report. Guarantees are claimed only for the C back end. Track C (`0.7`); never claimed for the Python back end.
Why: report D-021 row (Ivanova, Cowan, Hedy, Guo, CodeTalk, Ferrocene, IEC 62304).
Switch rule: "friendlier" claims only after the H3 RCT row; if a certified-profile program exceeds its reported stack/WCET bound in testing, the profile's analysis is fixed before the next release.
Status: decided.

## D-022 2026-12-02 Concurrency and parallelism: layered model
Decision: (1) `par for`/`map`/`reduce` over pure code, work-stealing; (2) structured tasks `scope` + `spawn` (tasks cannot outlive their scope); (3) suspension driven by effects, no async/await colouring; (4) channels; (5) supervised processes exchanging values (Erlang style); (6) distributed processes with the same API; SIMD from the hardware profile (D-019); GPU/TPU offload only for pure array functions.
Race guarantee (kimi): data-race freedom holds for Excession values without `Unknown` or `unsafe` effects; shared mutation only through `Shared[T]` (mutex/atomic). Python interop values carry `Unknown` and are excluded from the proof.
0.1.1 honestly offers: threads for I/O, and `multiprocessing` for pure CPU work above a calibrated size using a module-level worker in `excession/par_runtime.py` plus `Pool(initializer=...)` compiling a **definitions-only** payload (records and functions only, never top-level statements). Verified 2026-12-02: `exec()`-compiled functions have `__module__ = None` and raise `PicklingError` in `Pool.map` on **every** start method (both `fork` and `spawn`); definitions-only worker init also prevents duplicating top-level `print`s/side effects. Gated on both `fork` and `spawn` proving top-level `print` runs once. C back end: fibers plus work-stealing.
Why: Cilk/Rayon, Erlang, Pony, OCaml 5 effects (report D-022 row). kimi: moving `par` to 0.1.1 keeps 0.1 single-session buildable and faithful to step1-brief.md.
Switch rule: measured speed-up on pure workloads < 0.5 × cores at the calibrated size → raise the threshold; CPython free-threading is the default at 0.3 time → the Python back end switches from processes to threads.
Release: 0.1.1 (`par` over processes), 0.2 (scope/spawn, channels), 0.3 (C runtime + SIMD), 0.5 (supervision, Track A), 1.x (distributed).
Status: decided.

## D-023 2026-12-02 Python stdlib host; single mid-level IR feeding text-emitter back ends
Decision: The compiler host stays Python 3.10+ (standard library only, D-017). The front end lowers to one mid-level Excession IR (0.3), which prints text for four consumers: Python (0.1 dev tier, oracle, Pyodide playground), C (0.3 native speed, Wasm, CompCert), `jax.lax`/`jax.numpy` via `jax.jit`/`jax.export` (0.5 Track A accelerators, avoiding unguaranteed raw StableHLO text; portable versioned StableHLO bytecode / IREE moves to standalone C in 1.x), and OpenQASM 3 / QIR (0.6 Track Q quantum). No linking of LLVM or MLIR C++ APIs in 0.x.
Why: Zig/Lean/Koka show C emission delivers near-C speed cheaply; lowering pure array IR through `jax.export` (and QASM3 text for quantum) avoids tracking LLVM HEAD or unguaranteed raw StableHLO text (`heterogeneous_hardware.md:59-64`); Go 1.5 and Roc rewrites prove premature host rewrites stall progress by >1 year (report, compiler_architecture.md).
Switch rule: If L3 cold compile > 200 ms/1k lines or L3 incremental > 100 ms at Core 1.0, self-host the front end via the C back end. If C back end exceeds 2× idiomatic C for C-level reasons on B1–B4, add LLVM IR text emission.
Dissent: The compiler_architecture research note favored Rust as host (rejected: conflicts with D-017 stdlib-only portability and browser Pyodide execution).
Release: 0.1 (Python emitter), 0.3 (IR + C emitter), 0.5 (`jax.lax`/`jax.export`), 0.6 (OpenQASM 3 / QIR), 1.x (portable StableHLO bytecode / IREE).
Status: decided.

## D-024 2026-12-02 Single lossless front end from 0.1 (flat token stream + token-span AST)
Decision: Build ONE hand-written lossless front end in 0.1 using a flat lossless token stream (preserving whitespace, indentation, newlines, and comments as trivia tokens) paired with an AST whose nodes store token-index spans. Concatenating the token stream reproduces the input byte-for-byte for `exc fmt`, `exc fix`, and skins without rewriting the parser in 0.2 or implementing Roslyn-style red–green object facades in pure Python. Defer an incremental query engine until L3 incremental exceeds 100 ms.
Why: The report's plan (`P2-1`) scheduled a throwaway 0.1 parser immediately replaced by a red–green tree + salsa query engine in 0.2, repeating Roc's rewrite tax while bloating Python object allocation against the 200 ms cold-compile budget (gemini, kimi).
Switch rule: If a 1-line edit in a 5,000-line program (L3 incremental) exceeds 100 ms in 0.2/0.3, add per-item memoized semantic queries keyed by item path (keeping positions out of query results).
Dissent: Report `P2-1` preferred a Roslyn red–green tree + salsa query engine in 0.2 (rejected: premature complexity and Python allocation overhead).
Release: 0.1 (lossless token stream + AST), 0.2 (`exc fmt`), 0.3+ (incremental queries if L3 triggers).
Status: decided.

## D-025 2026-12-02 Structured diagnostic model, applicability levels, and JSON error catalog
Decision: One diagnostic data model (code, spans, message id, level-checked text, fixes with rustc-style applicability `MachineApplicable` / `HasPlaceholders` / `MaybeIncorrect`) rendered as human text, `exc check --format=json` (JSONL), and LSP diagnostics. Error templates live in `messages/en.json` (JSON, not TOML, for zero-dependency Python 3.10 compatibility under D-017) shared by `exc check`, `exc explain`, and translations. Opt-in local error-frequency log guides which messages get rewritten next.
Why: rustc JSON + applicability makes `exc fix` and AI agents safe; Decaf (Becker 2016) and Santos & Becker (2024) show hand-written frequency-ranked messages beat stock and raw LLM explanations; JSON avoids Python 3.11+ `tomllib` (gemini).
Switch rule: Any error code covering > 2% of logged errors whose A1 fix rate trails peer codes is rewritten before the next minor release.
Dissent: Report `P2-11` specified `messages/en.toml` (changed to `.json` to satisfy Python 3.10 stdlib-only D-017 without a TOML parser in 0.1–0.2).
Release: 0.1 (diagnostic model + JSONL + `explain`), 0.2 (`messages/en.json` catalog + opt-in log).
Status: decided.

## D-026 2026-12-02 Cross-device numerics contract
Decision: Exact types (`Int`, `Money`, `Bool`, `Fixed`) are bit-identical across CPU, GPU, and TPU. Floating-point types follow IEEE-754 per operation with a documented per-dtype tolerance table across devices. `strict` mode enforces fixed reduction order, disables FMA contraction, requires explicit matmul precision, and forbids silent bf16 downcast.
Why: ORNL (arXiv:2408.05148) shows cross-device FP non-associativity is physical reality (reordered FP64 sums drift ~3e-14; deterministic scatter costs up to 12.6× on H100, while deterministic reductions cost 0.2–7.8%). Honest tolerances deliver VISION 11 without false claims.
Switch rule: Any device exceeding the declared golden tolerance for a dtype is automatically disabled for that dtype until fixed.
Dissent: None recorded.
Release: 0.3 (`strict` CPU/SIMD), 0.5 (Track A GPU/TPU tolerance table).
Status: decided.

## D-027 2026-12-02 First killer domain (beachhead): local, deterministic money and CSV ledger automation
Decision: Excession's launch beachhead is local, deterministic money- and unit-safe ledger/CSV automation (reconciliation, splitting, personal finance, billing rules, backtest tables) backed by flagship stdlib modules `money`, `ledger`, and `series` plus seamless Python interop. The 0.4 browser tour leads with exact decimal splitting, compile-time rejection of dollars-plus-shares, and Python interop — requiring zero API keys or brokerage accounts. Live trading rules and audited `AI` effects remain 0.2+ features, not launch prerequisites.
Why: TypeScript succeeded by solving a bug class the host ecosystem cannot absorb at near-zero migration cost. Generic "data scripts" collide with pandas/polars; live broker trading requires credentials and risk; local money/CSV automation showcases exact decimals, unit safety, and value semantics in 60 seconds (kimi, gemini).
Switch rule: If the 0.4 announcement draws < 100 opt-in tour completions on the money/ledger tour within 60 days, re-run the beachhead debate with playground telemetry.
Dissent: Report proposed broader "trading rules and data scripts" (narrowed per kimi to remove external-account friction at launch).
Release: 0.1 (vertical slice), 0.2 (`money`/`ledger`), 0.4 (`series` + playground tour).
Status: decided.

## D-028 2026-12-02 Packages, editions, and 3.10-compatible config formats
Decision: Projects use `exc.toml` (with `edition = "2027"`) parsed by a strict <=150-LOC stdlib TOML-subset parser (tables, strings, numbers, bools, arrays, comments) tested differentially against Python 3.11+ `tomllib` in CI to preserve Python 3.10 compatibility (D-017). Lockfiles use `exc.lock.json` (stdlib `json`, SHA-256 hashes). Git dependencies and Excession-to-Python wheels published to PyPI via trusted publishing (OIDC); no custom package registry in 0.x.
Why: Gleam reusing Hex and `uv`/PyPI trusted publishing show reusing an existing registry saves years of infrastructure work; a small subset parser gives humans readable `exc.toml` while staying Python 3.10 stdlib-only.
Switch rule: Start an Excession registry only when > 200 public Excession packages exist. If the subset TOML parser accumulates > 2 spec-mismatch bugs in 0.4, switch project manifests to `exc.json`.
Dissent: gemini noted `exc.json` avoids writing even a 150-LOC parser (kept `exc.toml` for human ergonomics, gated by differential `tomllib` tests).
Release: 0.4.
Status: decided.

## D-029 2026-12-02 Governance, authorship, and community openness
Decision: Murat A. Genc is BDFL and sole owner; the AI debate team is an advisory/engineering tool whose debates and decisions are published transparently in `debates/` and `decisions.md`. Publish `GOVERNANCE.md` (with succession note), `CONTRIBUTING.md` (0.x: issues and EEPs welcome; external code PRs open at 0.4 once CI and differential tests make review cheap), `TRADEMARKS.md` (draft for comment modeled on Rust's final permissive policy), and `eep/0000-template.md`. No foundation until sponsorship exceeds one full-time salary or >= 3 organizations use Excession in production.
Why: Elm suffered backlash from invisible decisions; Rust 2023 showed trademark drafts must seek comment early; Zig/Anthropic 2026 debates show AI-built projects need explicit human ownership and contribution rules (governance_and_launch.md).
Switch rule: Open external code PRs at 0.4 once differential fuzzing + CI verify every PR automatically; evaluate a foundation when funding or 3 production users trigger it.
Dissent: None recorded.
Release: Phase 0 (docs), 0.4 (external PRs).
Status: decided.

## D-030 2026-12-02 Credibility gates, honest status labels, and launch discipline
Decision: Every feature in public docs carries one of three labels: `shipped`, `in progress`, or `planned`. Automated `tests/test_claims.py` rejects unqualified superlatives (`fastest`, `friendliest`, `as fast as C`, etc.) unless backed by a dated `SCORECARD.md` §6 row. External oracles (CPython, gcc/clang, external OpenQASM 3 parser, NumPy) verify correctness. The README quick start runs verbatim on clean machines in CI. No public announcement before 0.4 (playground, LSP, tour, signed or transparently documented binaries); the launch post includes known limitations and a transparency log (debates, models, costs).
Why: V, early Mojo, and Anthropic's C-compiler hello-world issue #1 show overclaiming destroys trust instantly; external verifiers and runnable tests are how AI-built work earns credibility.
Switch rule: Any broken quick-start CI run or uncited superlative blocks merge immediately (policy; no relaxation).
Dissent: None recorded.
Release: Phase 0 (`tests/test_claims.py` + labels), 0.1 (clean-machine CI), 0.4 (public launch).
Status: decided.

## D-031 2026-12-02 AI-native syntax policy: tolerant input, canonical output
Decision: Common Python habits (`:` after block headers, `%` as modulo, truthiness, `None`, bare assignment) remain compile errors (preserving bug-class elimination) but emit `MachineApplicable` fixes; `exc fix --python-habits` rewrites them to canonical Excession. Pair with `exc mcp` (0.4), `llms.txt`, per-error `.md` pages, and an Apache-2.0 compiler-validated HumanEval corpus (MultiPL-E style) to escape the no-resource LLM trap.
Why: 2026 studies show 0–1% pass rates on no-resource languages, while MultiPL-T test-validated data doubled Racket/OCaml scores and transferred best from Python-close syntax (developer_experience.md).
Switch rule: If A2 shows > 25% of LLM failures on Excession are Python-habit syntax even after `exc fix` is available, promote those habits to parser-level fix-and-warn diagnostics.
Dissent: None recorded.
Release: 0.2 (habit fix table), 0.4 (`exc fix --python-habits`, `exc mcp`, corpus, A2 row).
Status: decided.

## D-032 2026-12-02 AI calls as a typed, logged, failure-aware `AI` effect
Decision: `ask` carries effect `AI`, returns `Result[T, AiError]`, requires a timeout, logs model/prompt-hash/latency/cost (when reported), and calls any user-configured HTTP endpoint via stdlib `urllib` (D-017). The compiler/toolchain itself never calls an AI. Tests use a deterministic fake HTTP provider.
Why: Delivers VISION's AI-native effect safely without vendor lock-in or pip dependencies.
Switch rule: If > 3 real programs require streaming token callbacks, add `ask_stream` returning a fallible iterator in 0.4+.
Dissent: None recorded.
Release: 0.2.
Status: decided.

## D-033 2026-12-02 Value semantics for lists and records, correctness first in Python output
Decision: assignment, argument passing and return behave as copies for lists and records. 0.1's Python output copies mutable aggregates (deep) on every binding, argument pass and return; immutable scalars and strings are shared. Copy elision / copy-on-write come later, only where alias analysis proves the same output.
Why: kimi showed that copying only into `var` lets `var a = [1]; let b = a; a.append(2)` print `2` for `b.length()`; D-007 parity requires `1`. 0.1 makes no speed claim (D-001), so correctness wins.
Switch rule: when the B-tasks show copying costs > 1.5× geomean (D-001 budget), add elision for the hot pattern, gated by the SPEC §9 D-033 golden tests on both back ends.
Status: decided.

## D-034 2026-12-02 Staged interop path (Python, C, wheels, C++)
Decision: Python→Excession (`use python`) in 0.1; C FFI (`extern fn` inside `unsafe`) in 0.3; Excession→Python wheels (`exc build --wheel`) in 0.4; C header import (`use c "m.h"`) in 0.5; C++ interop in 1.x.
Why: Day-one Python ecosystem access prevents the Swift-for-TensorFlow/Dart-1 isolation trap; staged C/wheel/header interop matches backend maturity without blocking early releases.
Switch rule: If >= 3 beachhead users need C header import before 0.5, pull `use c` forward into 0.4.1 via libclang-free header subset parsing.
Dissent: None recorded.
Release: 0.1 / 0.3 / 0.4 / 0.5 / 1.x.
Status: decided.

## D-035 2026-12-02 Feature-admission gate (Hoare rule)
Decision: No language feature enters SPEC without: (1) a VISION item it serves, (2) cited evidence or measured need, (3) `excession`/`expect` golden tests, (4) error code(s) for misuse with fixes, (5) a Cognitive Dimensions note, and (6) an update to the "not in this release" list. Every debate brief also answers "should this be in sharedlib?" (D-018).
Why: Hoare (1980/81): "a feature which is included before it is fully understood can never be removed later." Guards against PL/I and ALGOL 68 bloat.
Switch rule: None (permanent engineering gate; audited in `tests/test_docs.py` and PR/session review).
Dissent: None recorded.
Release: Phase 0 (active immediately).
Status: decided.

## D-036 2026-12-02 Bidirectional local type inference per function
Decision: Type inference is bidirectional and local per function (refining SPEC §3's "Hindley–Milner style"); no whole-program cross-module inference. Level 0 infers local and function types within a module and surfaces signatures on hover/check; Level 1 requires annotations on public functions.
Why: Whole-program inference (Crystal) kills incremental compilation and produces nonlocal error messages; bidirectional local inference keeps separate compilation fast and error locations exact.
Switch rule: If novice testing (H2/H3) shows inferred Level-0 function boundaries cause > 20% nonlocal error confusion, add an opt-in quick-fix to insert inferred signatures.
Dissent: None recorded.
Release: 0.1.
Status: decided.

## D-037 2026-12-02 Release train and compatibility editions
Decision: Starting at 0.1, ship a patch release every 4 weeks containing whatever passed its tests; ship minor versions when their phase gate passes. After Core 1.0, ship language editions every 3 years with automated `exc fix --edition` migration and keep named compatibility switches for >= 2 years.
Why: C++ (3-year train), Java (6-month cadence), Rust editions, and Go GODEBUG prevent the Python 2→3 / Scala 2→3 / Perl 6 decade-long ecosystem splits.
Switch rule: If a 4-week patch window has zero user-visible fixes, skip that patch rather than shipping an empty tag.
Dissent: None recorded.
Release: 0.1 (patch train), 0.4 (edition field), 1.0 (compatibility promise).
Status: decided.

## D-038 2026-12-02 Decoupled Core 1.0 plus independent Profile tracks; `0.1.1` boundary
Decision: Keep all 14 VISION goals (none dropped), but decouple **Core 1.0** (`0.1` → `0.1.1` → `0.2` → `0.3` → `0.4` launch → `1.0` core stability, ~267 pts) from four independent **Profile tracks** that branch off 0.3's IR/C runtime and ship on their own acceptance gates without delaying Core 1.0: Track A (`0.5` Arrays/Accelerators/Supervision/Wasm), Track Q (`0.6` Quantum), Track C (`0.7` Certified Implant-Class), and Track H (`0.8` Human Interface & RCT, starting H1 evidence collection in 0.2's soft-preview playground). Move first benchmarks (`P1-5`) and process-based `par` (`P1-6`) to **`0.1.1`** so `0.1` (step 1a + 1b) stays buildable in single sessions.
Why: The report's 515-point pre-1.0 waterfall coupled core language stability to external GPU/TPU/QPU hardware and human RCT timelines, risking the Red/Perl 6 stall (gemini, kimi). Gleam won 70% admiration by stabilizing a small core + tooling first.
Switch rule: If Core 0.3→0.4 takes > 6 months, split `0.4` into `0.4` (LSP + packages + playground) and `0.4.1` (traits/overloading/corpus) rather than delaying the first public launch.
Dissent: Report coupled 0.5–0.8 as prerequisites to 1.0 (rejected: hardware/RCT calendars must not block core stability).
Release: Active immediately in ROADMAP.md.
Status: decided.

## D-039 2026-12-02 Range semantics: inclusive `..` and exclusive `..<`
Decision: `a..b` is inclusive `[a, b]` and `a..<b` is exclusive `[a, b)`, `Int` endpoints only, ascending step `+1`. Reversed ranges (`3..1`, `1..<1`) are empty (zero iterations).
Why: kimi noted SPEC §9 used `1..10` without fixing endpoint inclusivity, endpoint types, or reversed behavior, risking Python/C backend divergence under D-007.
Switch rule: if real programs frequently need descending ranges, add an explicit step helper rather than making `..` implicitly reverse.
Dissent: none.
Release: 0.1.
Status: decided.

## D-040 2026-12-02 0.1 function inference: intra-file monomorphic inference for unannotated `fn`
Decision: Refining D-036 for Level-0 unannotated functions in 0.1 (e.g. `fn area(w, h) return w * h`): parameter and return types are inferred across the current file from function bodies and call sites, monomorphically (one concrete type per parameter; forward calls supported; no implicit numeric default and no polymorphism in 0.1). Unconstrained parameters emit `E022` (with an annotation fix); incompatible call sites emit `E023`.
Why: kimi showed `fn area(w, h) return w * h` cannot be typed purely locally without call-site constraints because `*` supports multiple numeric/money types. Single-file monomorphic inference keeps 0.1 deterministic and sound without adding generics prematurely.
Switch rule: if real 0.1/0.2 programs routinely call one helper at multiple concrete numeric types, add explicit Level-1 generics in 0.2 (already planned in SPEC §3).
Dissent: none.
Release: 0.1.
Status: decided.

## D-041 2026-12-02 0.1 Python AST backend and tolerant-input habit fixes (`E004`, `E005`)
Decision: (1) The 0.1 Python backend emits a Python `ast.Module` directly (with original `.exc` line/column offsets attached to every AST node and compiled with the `.exc` filename) rather than string-templated Python source, catching all runtime exceptions at the runner boundary so zero `.py` tracebacks leak. (2) Canonical Python interop syntax stays `use python "math"` (SPEC §6/§8); unquoted `use python math` emits `E004` with a `MachineApplicable` fix to add quotes (D-002 no synonyms, D-031 tolerant input). Binary `%` emits `E005` with a `MachineApplicable` fix to use `mod` (D-005). (3) D-033 deep-copy runtime helper copies Excession lists and records only and leaves opaque Python `Any` objects untouched.
Why: kimi showed AST emission eliminates string-escaping bugs and gives exact bytecode source locations; gemini caught that `copy.deepcopy` on Python `Any` modules/handles breaks interop.
Switch rule: if Python AST emission exceeds L3 cold compile budget (>200 ms / 1k lines in 0.1.1), profile AST construction vs text emission before changing backends.
Dissent: none.
Release: 0.1.
Status: decided.

## D-042 2026-12-02 0.1 soundness hardening: no nested shadowing, action-only trailing `if`, fail-closed `Any`, definite returns, and lvalue mutation receivers
Decision: (1) Nested blocks (`if`/`while`/`for`) may not shadow an already visible binding in the same function or top-level scope (`E016`), and non-parameter locals inside a function may not shadow a top-level global inside a nested block or after reading it; function parameters may reuse top-level names (e.g. `examples/trading_rule.exc`) and sequential sibling `for` loops may reuse loop names. (2) Trailing `if` applies only to action statements (`assign`, `return`, `cmdcall`, `expr`), rejecting `let`/`var`/`use` with `E044`. (3) Reserved 0.2 phrase labels (`of to from at by with into over per`) emit `E001` everywhere in 0.1 except `% of`. (4) D-009 transient `Any` checks fail closed and run on all `Any`→concrete boundaries (`let`, assignment, `return`, typed `fn` args, record fields, `List.append`). (5) Value-returning functions require definite `return` on every control-flow path (`E023`, upholding D-006 "No null"). (6) Indexed mutation receivers (`xs[0].append(...)`, `xs[0][0] = ...`, `boxes[0].v = ...`) resolve live bounds-checked references (`_exc_index_ref`) while value reads keep D-033 copying (`_exc_index_get`). (7) Mixed `Int / Float` is rejected (`E023`, SPEC §3) and record fields are mangled safely in Python AST while preserving display names.
Why: Code audit by gemini and kimi caught six soundness/spec bugs plus nested-collection mutation failure on the initial 0.1 build; forbidding nested shadowing keeps Python and future C scoping identical without an alpha-renaming pass.
Switch rule: If real 0.2+ programs require intentional block shadowing, add scope-id alpha-renaming in the 0.3 IR/C lowering rather than silently overwriting outer Python locals.
Dissent: gemini initially preferred codegen alpha-renaming for block shadowing; accepted kimi's simpler `E016` restriction for 0.1 while keeping parameter shadowing of globals so `examples/trading_rule.exc` works cleanly.
Release: 0.1.
Status: decided.

## D-043 2026-12-02 0.1 semantics & codegen refinements: `% of` promotion, `Any`-to-`Bool` condition guard, and in-range literal folding
Decision: (1) `p% of x`: `Money[CUR]` and `Qty[u]` retain their outer type (`Money` stays exact decimal128), while `Int` and `Float` promote to `Float` (`5% of 200` → `10.0`, `5% of 3` → `0.15`), matching SPEC §5's amended table and `Int / Int → Float`. (2) Extending D-009/D-042, Python `Any` values entering `if`, `while`, trailing `if`, `not`, `and`, or `or` conditions are checked via `_exc_check_any(..., "Bool")` (`E052`), preventing Python truthiness from leaking through interop. (3) In `excession/codegen.py`, elide `_exc_check_i64` for compile-time in-range `IntLit`, negated `IntLit` (including `-9223372036854775808`), and integer `UnitLit` while retaining runtime `E030` timing for out-of-range literals so earlier side effects (e.g. `print "before"`) are not suppressed.
Why: deepseek caught the SPEC §5 vs runtime divergence on `% of Int` and the per-literal `_exc_check_i64` overhead; kimi proved moving out-of-range literals to check time is not output-identical and breaks `-9223372036854775808` if done naively; gemini found `if math.sqrt(4.0)` still leaked Python truthiness after D-042.
Switch rule: If B1–B4 benchmarks (0.1.1) show remaining runtime checks exceed the ≤1.5× geomean budget (D-001), profile and fold statically-bounded loop counters next; if real users expect `5% of 200` to be `Int` when exact, revisit only before Core 1.0 with a cross-backend conformance test.
Dissent: deepseek preferred check-time `E030` on out-of-range literals (rejected per kimi's output-equivalence proof on earlier side effects).
Release: 0.1.
Status: decided.

## D-044 2026-12-02 0.1 installers, pure-Python wheel, CI release matrix, and `hw.json` v1
Decision: (1) Ship a zero-dependency pure-Python wheel (`py3-none-any`, `pyproject.toml` using PEP 639 `setuptools>=77.0.0`, `license = "Apache-2.0"`, explicit `license-files = ["LICENSE", "NOTICE", "AUTHORS.md"]`, console script `exc = excession.__main__:main`, author Murat A. Genc, `requires-python >=3.10`) alongside user-space installers (`install.sh`/`uninstall.sh` for Linux/macOS into `~/.local/share/excession` + `~/.local/bin`; `install.ps1` + `exc.cmd` only — no `exc.ps1` shim — for Windows x64/ARM64 into `%LOCALAPPDATA%\excession` without admin rights, UTF-8 without BOM, missing-Python error guards, and local uninstaller copy) and `.gitattributes` enforcing LF for POSIX scripts and CRLF for Windows `.ps1`/`.cmd`. (2) Build standalone `--onefile` binaries in CI only (`.github/workflows/release.yml` on `v*` tags via PyInstaller; never a runtime dependency) with five required targets (`ubuntu-latest`/`linux-x86_64`, `ubuntu-24.04-arm`/`linux-arm64`, `macos-15`/`macos-arm64`, `macos-15-intel`/`macos-x86_64`, `windows-latest`/`windows-x64`) plus a separate optional `build-windows-arm64` job (`windows-11-arm`, `continue-on-error: true`, `timeout-minutes: 30`) so an unavailable Windows ARM64 runner never skips the `release` job; smoke-test `run`, `explain`, `check --format=json`, and `hw --no-save --json` arch before upload, validate required assets, and publish `SHA256SUMS.txt` plus wheel/sdist (`workflow_dispatch` runs build + verification only). Document unsigned SmartScreen/Gatekeeper prompts honestly in `INSTALL.md`. (3) Implement stdlib-only `excession/hwprofile.py` + `exc hw` (`--json`, `--explain`, `--no-save`) writing `hw.json` v1 (`schema_version: 1`, `os`, `cpu` with `simd`, `ram`, `unified_memory`, `gpus`, `npus`, `fingerprint`) with a 2 s tool timeout, batched single-PowerShell WQL/registry probe on Windows (64-bit `qwMemorySize` with honest `None` fallback when 32-bit `AdapterRAM` saturates), and zero-crash missing-tool fallback. (4) Defer the physical copy of the generic `hwprofile` core + tests into `~/swhouse/libs/sharedlib` (D-018) to a separate sharedlib session / Lead action because project house rules restrict the builder to files inside this repository; Excession never imports `sharedlib`.
Why: Delivers cross-OS, cross-CPU installation in under 60 seconds with plain Python 3.10+ or a standalone binary while upholding D-017 (stdlib-only), D-019 (honest hardware profiling), D-030 (no false signing/VRAM/speed claims), PEP 639 packaging before setuptools' 2027-02-18 cutoff, and Windows default `ExecutionPolicy Restricted` compatibility.
Switch rule: If GitHub retires `macos-15-intel`, fall back to `universal2` on Apple Silicon runners or document the pure-Python wheel for Intel Macs; if `hw.json` gains breaking fields in 0.3/0.5, bump `schema_version` to `2` while keeping v1 readable.
Dissent: gemini initially pushed to complete the `~/swhouse/libs/sharedlib` copy inside Step 1b; deepseek and kimi noted the builder's project-only boundary rule, resolved by recording the explicit sharedlib copy deferral here.
Release: 0.1.
Status: decided.

## D-045 2026-12-02 Step 1b installer, hardware-probe, and CI hardening
Decision: (1) `excession/hwprofile.py` adds ROCm VRAM (`rocm-smi --showmeminfo vram`), Linux 6.2+ DRM accel nodes (`/dev/accel/accel*`, ignoring the bare `/dev/accel` directory) and Google Coral Edge TPU (`/dev/apex_*`), Windows 64-bit `qwMemorySize` display-registry lookup with a `>= 4293918720` (`0xFFF00000`) cap guard on 32-bit `AdapterRAM`, unconditional `unified_memory = (arch == "arm64")` on Windows ARM64, and full-profile comparison excluding `detected_at` in `save_profile()` so OS/Python upgrades refresh `hw.json` even when the hardware fingerprint is unchanged. (2) `install.sh`/`uninstall.sh` and `install.ps1` stamp a managed-launcher marker, refuse to overwrite foreign `exc` launchers (e.g., `pipx`) unless `--force`/`-Force` is passed, never delete foreign launchers on uninstall, and validate that the recorded Python interpreter still exists; `install.ps1` ships `exc.cmd` only (dropping `exc.ps1` because PowerShell resolves `.ps1` before `.cmd` on `PATH` and blocks unsigned `.ps1` shims under default `ExecutionPolicy Restricted`, whereas `exc.cmd` works in both PowerShell and CMD with local `PYTHONPATH` via `setlocal` and batch-safe paths without parenthesized blocks; legacy managed `exc.ps1` files are still cleaned up), writes `exc.cmd` as UTF-8 without BOM (with `chcp 65001` save/restore for non-ASCII install or Python paths), removes managed launchers on `-Uninstall` even when `EXCESSION_BIN_DIR` is outside `$InstallRoot`, and guards the post-install `exc hw` run with `try`/`catch`. (3) `pyproject.toml` uses PEP 639 `license = "Apache-2.0"` and `license-files = ["LICENSE", "NOTICE", "AUTHORS.md"]` (`setuptools>=77.0.0`); CI adds `macos-15-intel` (and optional `windows-11-arm`) plus Windows foreign-launcher, Unicode-path, `PYTHONPATH`, and uninstall assertions; `release.yml` invokes PyInstaller on `excession/__main__.py` with `--paths .` and generates `SHA256SUMS.txt` outside `release-assets/` before moving it in; `test_wheel_builds_and_installs_into_temp_venv` builds from a temp source copy (keeping the repo clean), verifies license files inside the wheel, tries `--no-build-isolation` offline, and never skips in CI. (4) Keep `excession/hwprofile.py` zero-dependency and copy-ready for `~/swhouse/libs/sharedlib/sharedlib/hwprofile.py` (copied by Murat / Claude Code outside the repo boundary per builder rules, D-018).
Why: Review by gemini, deepseek, and kimi caught stale `hw.json` writes on Python/OS upgrades, `pipx` launcher clobbering, Windows `AdapterRAM` 4095 MiB saturation, Windows Unicode/`PYTHONPATH`/uninstall defects, and Linux `/dev/accel` directory matching.
Switch rule: If a future Windows-on-ARM system ships with discrete non-unified VRAM, narrow Windows ARM64 `unified_memory` to exclude discrete PCIe GPUs; if `hwprofile.py` and the `sharedlib` copy drift, add a diff check per D-018.
Dissent: gemini initially asked for zero local wheel skips; kimi noted Python 3.12 offline venvs may lack setuptools, so zero skips is enforced in CI while local runs attempt `--no-build-isolation` and report `ran` vs `skipped` explicitly.
Release: 0.1.
Status: decided.

## D-046 2026-12-07 rename-1: recommend "Brainzooka" as the new language name
Decision: Recommend **Brainzooka** (command `bzk`, extension `.bzk`, domain brainzooka.com, tagline "Brainzooka: point it at the problem."); backups 1. Savantron (`svt`), 2. Brainapult (`bpt`). Evidence table and rename plan (not executed) in `debates/rename-1-decision.md`.
Why: All three pass PyPI/npm/crates/GitHub-user/RDAP (.com/.dev/.ai) lookups run 2026-12-07; Brainzooka best fits Murat's "aggressive, funny, memorable" brief. Smartillery fails: GitHub org "Smartillery" exists since 2014. `brz` rejected (Breezy VCS command).
Switch rule: If USPTO/EUIPO/TÜRKPATENT shows a software-class (9/42) mark for "Brandzooka" or "BrainZooka", switch to Savantron.
Dissent: gemini preferred Smartillery and flagged a "BrainZooka" trivia game; haiku flagged Brandzooka (ad-tech) as confusion risk.
Release: 0.2 (rename not executed; Murat has final say).
Status: decided.

## D-048 2026-12-07 rename-3: the language is renamed Excession → gencai (Murat's order); how it was done
Decision: Name **gencai** (lowercase), command `gencai`, no short alias (`gai` clashes with existing CLI tools and `/etc/gai.conf`), source extension **`.gai`** (not in `/etc/mime.types` on the build machine; no `.gai` language in GitHub Linguist, per claude-code-2/sonnet/gemini reads). Package `excession/` → `gencai/`. Repo launchers live in `bin/gencai` and `bin/gencai.cmd`, because a root file `./gencai` cannot coexist with the `gencai/` package folder. Kept until 0.3.0 with a one-line stderr `note:` (never in JSON mode): `exc` command (root `./exc`, `exc.cmd`, pip script, install.sh alias), `.exc` files, `excession` shim (submodules aliased in `sys.modules`, so `excession.parser is gencai.parser` and `ExcessionError is GencaiError`), `EXCESSION_*` env fallbacks, legacy `~/.config/excession/hw.json` read until the new file exists. Packages `Replaces`/`Breaks`/`Obsoletes` the old names; MSI UpgradeCode unchanged. Repo URLs point at `muratagenc/gencai`; the manual steps (rename the GitHub repo first, APT on Pages, secrets, store IDs) are in `RENAME.md`. Gate: `tests/test_rename_gate.py` allows the old name only in history files, the shim, RENAME.md, and lines marked `rename-compat`. Numbered D-048 because `gencai/packaging.py` already cites D-046/D-047 for Step 1c packaging decisions never written here (D-046 above is rename-1).
Why: Murat's order. Compat for one minor release means scripts, saved profiles and installs from 0.1.0 keep working. `bin/` costs 2 files; the alternative src-layout costs ~15 code sites plus 9 packaging recipes, and breaks `python3 -m gencai` in a checkout.
Switch rule: If Murat wants `./gencai` at the repo root, move the package to `src/gencai/` in its own step. If any Windows user reports two side-by-side installs, add `%LOCALAPPDATA%\excession` cleanup to install.ps1 with a Windows CI test. Remove the shim and the `exc`/`.exc` compat in 0.3.0.
Dissent: claude-code-2 wanted to keep the old GitHub URL until the repo rename (rejected: GitHub redirects; RENAME.md orders the repo rename before the push). deepseek wanted the shim to survive `-W error::DeprecationWarning` (rejected: that flag asks for the error).
Release: first gencai release 0.1.1 (no language change); shim removed in 0.3.0.
Status: decided.

## D-049 2026-12-07 hw-tune-1: `gencai tune`, install-time hw/sw check with opt-in gencai settings (Murat's order)
Decision: Command `gencai tune [--yes|--no|--undo|--show|--json]`, env `GENCAI_TUNE=yes|no`. Precedence: `--no` / `GENCAI_TUNE=no` > `--yes` / `GENCAI_TUNE=yes` > `--json` or `CI` (never asks) > TTY asks > no TTY changes nothing. In a prompt, the default answer and EOF both mean no. Answers are y / N / a(ll) / q(none). **Files:** tune only ever CREATES `tune-NNNN.json` (mode "x", schema_version 1, `created_by`, SHA-256 `checksum`) in the gencai config folder. It never edits, moves or deletes any existing file. `settings.json` belongs to the user and gencai never writes it. Precedence when reading: `GENCAI_WORKERS|GPU|CACHE_DIR` > `settings.json` > newest valid `tune-NNNN.json` > defaults. Bad values (bool for int, out of range, relative path, unknown schema) get one warning each and fall back to the default; they never stop a run (`gencai/settings.py`). Tune never offers a key the user set in settings.json. `--undo` deletes the newest tune file only if its checksum still matches. **0.1 suggestions:** the only applied setting is `workers` (usable CPUs = min(logical, affinity, cgroup cpu.max)), labelled "no effect in 0.1; used from 0.1.1". Everything else is print-only advice: low RAM (Linux MemAvailable, Windows GlobalMemoryStatusEx), low disk (< 1 GiB) at the config, install or cache folder, Python < 3.11 or a non-CPython interpreter, no C compiler (0.3), NVIDIA without nvidia-smi or AMD without rocm-smi (0.5). There are no speed numbers, because SCORECARD §6 has none. **Installers:** `gencai hw --no-overwrite` now creates hw.json only when it is missing, fixing the existing breach of Murat's rule 2 that haiku, deepseek, claude-code-1, claude-code-2 and sonnet all found. install.sh runs tune with `</dev/tty` only when a terminal exists and CI is unset, and otherwise with `</dev/null`, so under `curl | sh` the script is never eaten. A tune failure only warns. A disk gate (need = 2 × copied files + 1 MiB, `GENCAI_MIN_FREE_KB` override, nearest existing parent folder) runs before `rm -rf`/copy in install.sh and install.ps1. pip, deb and snap packages run no root hooks. Instead, the first interactive `gencai run` prints one stderr tip and creates `.tune-hint-shown`. `_resolve_tool` refuses a tool that would resolve only from the current directory.
Why: Every member found the same `save_profile` overwrite and the same stdin hazard; immutable numbered files make "never edit" and "undo" provable by hash instead of by restore logic. Settings that have no effect yet are labelled with the version that uses them, so nobody reads a speed claim into them.
Measurement and switch rule: when P1-5 benchmarks give a `par` speed-up with a 95% CI in SCORECARD.md, tune may quote that number. If any measured `workers` value other than usable CPUs is faster, change the suggested value. If the Windows PowerShell probe times out at 2 s in Windows CI (haiku's hypothesis, not yet measured), raise TOOL_TIMEOUT_SEC for that one call.
Rule 2: The TTY-aware default-no yes/all/none prompt and the create-only numbered file with checksum undo are generic. Mark them copy-ready and copy them into sharedlib, with tests, in a separate sharedlib session (gencai stays stdlib-only and never imports sharedlib). The hardware probes and suggestions stay in gencai.
Dissent: claude-code-2 and claude-code-1 wanted a manifest file. Rejected: a manifest is a file tune would have to edit, and the filename pattern plus the in-file checksum does the same job. gemini wanted a cache_dir relocation setting. Deferred to the step that adds a cache, because 0.1 has no cache, so today it is advice only.
Status: decided.
