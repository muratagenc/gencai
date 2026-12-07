# Feature catalog — what 70 years of languages offer (Murat, 2026-12-02)

Murat: "we need a wider list gathered from other old languages" — so nothing is forgotten. Every row is placed
by the team (plan-1) in [ROADMAP.md](ROADMAP.md): **adopt** (release), **restricted** (release + limits),
**later** (`1.x` release), or **superseded by #N** (only when another row delivers the same benefit better, with why).
Under the Decision mandate nothing is dropped. Origins are the best-known sources, not always the first.

Status column (filled by plan-1, 2026-12-02): `0.1` / `0.1.1` / `0.2` / `0.3` / `0.4` / `0.5` / `0.6` / `0.7` / `0.8` / `1.0` / `1.x` / `superseded by #N`.

## 1. Syntax and readability
| # | feature | from | status |
|---|---|---|---|
| 1 | Indentation-based blocks | ISWIM, ABC, Python, Haskell | adopt in 0.1 (4 spaces, no colon, tabs = E002; explicit-end skin in 0.8) |
| 2 | Keyword-light, readable syntax; one canonical form + formatter | ABC, Python, Go (gofmt) | adopt in 0.1 (canonical syntax) / 0.2 (`gencai fmt`, zero options, D-002/D-024) |
| 3 | English-like statements (restricted, unambiguous) | COBOL, HyperTalk, AppleScript, Inform 7 | restricted in 0.1 (trailing `if`) / 0.2 (closed label set `of..per`, no free word order, D-002) |
| 4 | Expression-oriented (if/blocks return values) | Lisp, ML, Rust, Ruby | restricted in 0.2 (`if` and `match` expressions; statements stay distinct to keep trailing `if` unambiguous) |
| 5 | String interpolation and raw/multiline strings | Perl, Ruby, Python f-strings | adopt in 0.1 (interpolation `"{expr}"`) / 0.2 (raw and multiline strings) |
| 6 | Named and default arguments | Smalltalk keywords, Ada, Python | adopt in 0.1 (named record/call args `x: 3.0`) / 0.2 (defaults and phrase labels) |
| 7 | Pipelines / method chaining (`x \|> f \|> g`) | Unix shell, F#, Elixir | restricted in 0.4 (UFCS method chaining; `gencai fmt` canonicalizes; no separate `\|>` synonym) |
| 8 | Comprehensions | SETL, Haskell, Python | adopt in 0.2 (list comprehensions) / 0.5 (query comprehensions, #46) |
| 9 | Ranges and slicing | Pascal, APL, Python | adopt in 0.1 (`..` inclusive, `..<` exclusive ranges) / 0.2 (slicing) |
| 10 | Pattern matching and destructuring | ML, Prolog, Erlang, Rust | adopt in 0.2 (exhaustive `match` on variants/tuples/records) |
| 11 | Literals for money, units, %, dates, durations | COBOL PICTURE, F# units of measure | adopt in 0.1 (`$` USD, `% of`, `shares`/`days`) / 0.2 (full currencies, units, dates, durations) |
| 12 | Localized / multilingual keywords for learners | Hedy, Scratch, Citrine | restricted in 0.8 (reversible skins over canonical English token stream: es, tr, hi; D-021) |
| 13 | Gradual syntax levels for learners | Hedy, Racket teaching languages | restricted in 0.1 (dial levels 0–3 restrict allowed constructs and error vocabulary; D-012) |
| 14 | Literate programming / executable docs | Knuth WEB, Jupyter, Rust doctests | adopt in 0.1 (SPEC `gencai`/`expect` golden docs, D-016) / 0.4 (`gencai doc` doctests) |

## 2. Types and correctness
| # | feature | from | status |
|---|---|---|---|
| 15 | Static types with inference | ML, Haskell, OCaml, Rust | adopt in 0.1 (bidirectional local inference per function, D-036) |
| 16 | Gradual typing / dynamic escape hatch | Common Lisp, TypeScript, Python hints | restricted in 0.1 (`Any` only at Python interop boundary with first-order checks, D-009) |
| 17 | Algebraic data types (records + variants) | Hope, ML, Haskell, Rust enums | adopt in 0.1 (records) / 0.2 (tagged variants) |
| 18 | No null; Option/Maybe | ML, Haskell, Rust, Swift | adopt in 0.1 (no null) / 0.2 (`Option[T]` + exhaustive `match`, D-006) |
| 19 | Generics / parametric polymorphism | CLU, ML, Ada, Java, Go | adopt in 0.2 (type-checked generics) / 0.3 (monomorphized in C back end) |
| 20 | Interfaces / traits / type classes | Haskell type classes, Rust traits, Go interfaces | adopt in 0.4 (traits with coherence rule, D-015) |
| 21 | Multiple dispatch | CLOS, Dylan, Julia | restricted in 0.4 (static compile-time overloading on all argument types + labels with coherence; no open runtime multimethods, D-015) |
| 22 | Structural typing | OCaml objects, TypeScript, Go interfaces | restricted in 0.5 (anonymous structural records for query comprehension results, Track A) |
| 23 | Flow-sensitive narrowing | TypeScript, Kotlin smart casts | adopt in 0.2 (narrowing in `if`/`match` guards and `Option`/`Result` checks) |
| 24 | Refinement / range types (`1..100`) | Pascal subranges, Ada, Liquid Haskell | adopt in 0.4 (runtime-checked range types) / 0.7 (statically proved in `mode certified`) |
| 25 | Units of measure in types | F#, Fortress | adopt in 0.1 (`Qty[shares]`, `Duration[days]`, E040) / 0.2 (general dimensional units + user `unit` types) |
| 26 | Design by contract (pre/post/invariants) | Eiffel, Ada/SPARK, Dafny | adopt in 0.2 (runtime `requires`/`ensures` with switch) / 0.7 (SMT-proved in `gencai prove`) |
| 27 | Dependent types / proofs (optional) | Coq, Agda, Idris, Lean | later 1.x (restricted SMT ghost specs and proof obligations via optional solver; full dependent types avoided to protect learnability) |
| 28 | Linear / affine types (use-once resources) | Clean, Rust, Linear Haskell, quantum PLs | adopt in 0.6 (Track Q: linear `resource` types for `Qubit`, `File`, `GpuBuffer`; explicit `discard`, D-020) |
| 29 | Effect tracking (IO, network, money, AI, random) | Koka, Eff, Unison abilities, Haskell IO | restricted in 0.2 (fixed inferred effect set, required on Level-1 public signatures; no user-defined handlers in 0.x, D-011) |
| 30 | Checked integer overflow, exact decimals | Ada, Swift, COBOL decimal | adopt in 0.1 (checked Int64 E030 + exact `$` Decimal) / 0.2 (full decimal128 Money) / 0.3 (`exc_decimal.c`) |
| 31 | Immutability by default | ML, Clojure, Rust | adopt in 0.1 (`let` fixed by default; `var` required for mutation, D-004) |

## 3. Abstraction and program structure
| # | feature | from | status |
|---|---|---|---|
| 32 | First-class functions, closures | Lisp, Scheme, ML | adopt in 0.2 (value-capturing closures; no hidden mutable aliasing) |
| 33 | Higher-order functions (map/filter/reduce) | Lisp, APL, ML | adopt in 0.2 (stdlib `map`/`filter`/`reduce`) + 0.1.1 (`par map`/`reduce`) |
| 34 | Objects and classes (optional) | Simula, Smalltalk, C++, Java | restricted in 0.4 (methods on records + traits; no implementation inheritance, see #35) |
| 35 | Composition over inheritance; mixins | Self, Ruby, Go embedding | adopt in 0.4 (record composition + traits with default methods; supersedes class inheritance) |
| 36 | Modules and namespaces with visibility | Modula-2, Ada packages, ML modules | adopt in 0.2 (multi-file `use` modules, no import cycles) / 0.4 (`pub`/private visibility) |
| 37 | Iterators and generators | CLU, Icon, Python | adopt in 0.3 (`yield` generators and iterator protocol) |
| 38 | Lazy evaluation (opt-in) | Haskell, Scheme streams | restricted in 0.5 (explicit lazy iterators/streams; strict evaluation stays default for predictable performance) |
| 39 | Coroutines | Simula, Modula-2, Lua | superseded by #37 and #64 (0.3 generators `yield` + effect-suspended fibers deliver coroutine ergonomics without unmanaged stacks) |
| 40 | Exceptions vs result values; `?` propagation | PL/I, Ada, Java; Rust `Result` | adopt in 0.2 (`Result[T, E]` + `?` propagation; no unchecked exceptions) |
| 41 | Resource safety (`with`, RAII, `defer`) | C++ RAII, Python `with`, Go `defer` | adopt in 0.2 (`with` scoped cleanup) / 0.3 (deterministic Perceus drop) / 0.6 (linear resources) |
| 42 | Macros / metaprogramming (hygienic) | Lisp, Scheme, Rust | later 1.x (restricted hygienic macros only; banned in 0.x per D-015) |
| 43 | Compile-time execution | Lisp, D CTFE, Zig comptime | later 1.x (pure compile-time evaluation restricted to constant folding and type-checked tables) |
| 44 | Reflection / introspection | Smalltalk, Java, Python | later 1.x (read-only compile-time schema/type metadata; no runtime monkey-patching) |
| 45 | Operator overloading (restricted) | ALGOL 68, C++, Python | restricted in 0.4 (standard numeric/comparison traits only; no arbitrary custom punctuation operators, D-015) |
| 46 | Declarative queries in the language | SQL, LINQ, Datalog | adopt in 0.5 (typed query comprehensions `from … where … select` compiled to loops, D-015) |
| 47 | Logic rules / unification (restricted) | Prolog, Datalog, miniKanren | later 1.x (stratified Datalog `rules` stdlib, no cut, guaranteed termination, D-015) |
| 48 | Array programming / whole-array ops | APL, Fortran 90, NumPy, Julia | adopt in 0.5 (Track A: `Array[T]` with static/bounded shapes and whole-array ops) |
| 49 | Tensors with automatic differentiation | JAX, Swift for TensorFlow, Julia Zygote | adopt in 0.5 (Track A tensors) / later 1.x (reverse-mode autodiff for pure array functions via JAX/Enzyme) |
| 50 | DSL embedding (internal DSLs) | Lisp, Ruby, Kotlin builders | restricted in 0.2 (closed phrase calls `D-002` + record/block literals; no arbitrary syntax mutation) |

## 4. Memory and performance
| # | feature | from | status |
|---|---|---|---|
| 51 | Garbage collection (option) | Lisp, Java, Go | superseded by #52 and #54 natively (inherent on 0.1 Python back end only; 0.3 C back end uses Perceus RC + value semantics for bounded pauses, D-010) |
| 52 | Reference counting with reuse (Perceus) | Swift ARC, Koka, Lean 4 | adopt in 0.3 (non-atomic Perceus RC + reuse; Lean 4 atomic/borrowed thread crossing, D-010) |
| 53 | Ownership and borrowing | Cyclone, Rust | restricted in 0.3 (inferred moves + `inout` parameters; no user-visible lifetime annotations, D-010) |
| 54 | Mutable value semantics / copy-on-write | Swift, Hylo | adopt in 0.1 (deep-copy value semantics in Python, D-033) / 0.3 (COW collections in C, D-010) |
| 55 | Arenas / regions | ML Kit, Cyclone, Zig allocators | adopt in 0.3 (`Arena[T]` for cyclic/graph structures without GC, D-010) |
| 56 | Explicit allocators, no hidden allocation | Zig, C | restricted in 0.7 (Track C `mode certified`: static pre-init allocation, zero heap after init, D-021) |
| 57 | Zero-cost abstractions, monomorphization | C++, Rust | adopt in 0.3 (monomorphized mid-level IR → C, D-023) |
| 58 | Inline assembly / intrinsics (unsafe) | C, C++, Rust | restricted in 0.3 (C `extern fn` and intrinsics inside `unsafe` blocks; audited via `gencai check --unsafe`) |
| 59 | Control of data layout (structs-of-arrays) | C, Jai, Zig | adopt in 0.5 (Track A SoA layout for `Array[Record]`) + 0.3 (`extern struct`, #126) |
| 60 | Tiered execution: interpreter → JIT → AOT | Smalltalk, Self, Java HotSpot, Julia | restricted in 0.3 (Python dev tier + C AOT tier; JIT deferred to 1.x only if scorecard shows AOT gap, D-023) |
| 61 | Profile-guided optimization | GCC/LLVM PGO, HotSpot | adopt in 0.5 (`gencai build --pgo` driving C compiler PGO) |
| 62 | Tail calls | Scheme, ML | restricted in 0.3 (guaranteed self-tail-call lowering to C loops; general mutual TCO in 1.x if needed) |

## 5. Concurrency, parallelism, distribution
| # | feature | from | status |
|---|---|---|---|
| 63 | Threads with race-free guarantees | Rust Send/Sync, Ada tasks | adopt in 0.2 (value semantics + `Shared[T]` check; `Unknown` excluded) / 0.3 (native C runtime, D-022) |
| 64 | Lightweight tasks / green threads | Erlang, Go goroutines, Java virtual threads | adopt in 0.3 (C work-stealing fibers; thread-backed prototype in 0.2) |
| 65 | Channels / CSP | Occam, Go, Clojure core.async | adopt in 0.2 (`Channel[T]` with value-copied messages) / 0.3 (native C channels) |
| 66 | Actors and supervision trees ("let it crash") | Erlang/OTP, Akka, Pony | adopt in 0.5 (Track A: `supervise` restart policies over isolated value-passing processes, D-022) |
| 67 | async/await and structured concurrency | C#, Python, Kotlin, Swift, Trio | restricted in 0.2 (structured `scope`/`spawn` + effect-driven suspension; no `async`/`await` function colouring, D-022) |
| 68 | Parallel loops, map/reduce, work-stealing | Cilk, OpenMP, Rayon, Chapel `forall` | adopt in 0.1.1 (pure `par` over Python processes, D-038) / 0.3 (C work-stealing pool) |
| 69 | SIMD / vector types | Fortran vectorization, C intrinsics, Mojo SIMD | adopt in 0.3 (auto-vectorized SIMD multiversioning via `gencai hw`) / 0.5 (explicit `Vec[T, n]`) |
| 70 | GPU/TPU kernels from high-level code | CUDA, Triton, JAX/XLA, Julia CUDA.jl, Mojo | restricted in 0.5 (Track A: pure `Array[T]` IR → `jax.lax`/`jax.numpy` via `jax.jit`/`jax.export` + PJRT cost-model placement, D-019/D-023; portable StableHLO bytecode/IREE in 1.x) |
| 71 | Software transactional memory | Haskell STM, Clojure refs | later 1.x (`atomic` transactions restricted to `Shared[T]` cells; no side effects inside transactions) |
| 72 | Distributed processes, location transparency | Erlang, Chapel locales, Unison | later 1.x (same API as 0.5 supervised processes extended across nodes, D-022) |
| 73 | Deterministic parallelism | Haskell par, deterministic reductions | adopt in 0.3 (`strict` mode fixed-order reductions + bit-identical exact types, D-026) |
| 74 | Real-time / bounded-time code | Ada Ravenscar, SPARK | adopt in 0.7 (Track C `mode certified`: bounded loops/recursion + static stack/WCET report, D-021) |

## 6. Interop and platforms
| # | feature | from | status |
|---|---|---|---|
| 75 | Call Python libraries | Mojo, Julia PyCall, PyO3 | adopt in 0.1 (`use python` with `Any` checks + source maps, D-013) / 0.4 (`gencai build --wheel`, D-034) |
| 76 | Call C (and C++) directly | Zig `@cImport`, Swift, Nim | adopt in 0.3 (C `extern fn` in `unsafe`) / 0.5 (C header import `use c`) / 1.x (C++, D-034) |
| 77 | Run on existing platforms (JVM, BEAM, JS) | Kotlin, Elixir, Gleam, TypeScript | superseded by #75 and #78 (Python ecosystem + WebAssembly/WASI cover scripting, web, and server reach without maintaining 3 VM backends) |
| 78 | WebAssembly / browser target | Rust, Go, Zig | adopt in 0.4 (Pyodide browser playground) / 0.5 (native C → `wasm32-wasi` via clang) |
| 79 | Embedded / microcontrollers | C, Ada, Rust embedded, MicroPython | adopt in 0.7 (Track C `mode certified` zero-heap C output targeting microcontrollers) |
| 80 | Embeddable as a scripting language | Lua, Tcl | later 1.x (C embedding API around the gencai runtime) |
| 81 | Quantum kernels (OpenQASM 3 / QIR) | Q#, Qiskit, Guppy, CUDA-Q | adopt in 0.6 (Track Q: OpenQASM 3 + QIR Base, D-020) / 1.x (QIR Adaptive) |
| 82 | Cross-compilation to every OS/CPU | Go, Zig | adopt in 0.1 (CI 6-platform binaries + pure wheel) / 0.5 (`gencai build --target` via `zig cc`/clang) |

## 7. Tooling and developer experience
| # | feature | from | status |
|---|---|---|---|
| 83 | Friendly error messages with fixes, `explain` | Elm, Rust | adopt in 0.1 (level-checked plain English + caret + concrete fix + `gencai explain`, D-012) |
| 84 | Machine-readable errors + safe auto-fix | rustc JSON + `cargo fix` | adopt in 0.1 (`gencai check --format=json` with applicability, D-025) / 0.4 (`gencai fix`, D-031) |
| 85 | REPL and live programming | Lisp, Smalltalk, Python | adopt in 0.2 (`gencai repl`) / 1.x (live hot-reload) |
| 86 | Hot code reloading | Erlang, Smalltalk | later 1.x (module reload for supervised processes) |
| 87 | Notebooks | Mathematica, Jupyter | restricted in 0.4 (optional Jupyter kernel package built on `gencai repl`, outside stdlib core) |
| 88 | Language server (editor support) | rust-analyzer, gleam | adopt in 0.4 (built-in `gencai lsp` via stdlib JSON-RPC + VS Code extension) |
| 89 | Formatter | gofmt, rustfmt, black | adopt in 0.2 (`gencai fmt`, zero options, over 0.1 lossless token stream, D-024) |
| 90 | Package manager + lockfile + registry | CPAN, npm, cargo, uv | restricted in 0.4 (`gencai.toml` + `gencai.lock.json` + git deps + PyPI wheels; own registry only if >200 packages, D-028) |
| 91 | Built-in test runner, doctests, property tests | Rust, Python, QuickCheck (Haskell) | adopt in 0.2 (`gencai test`) / 0.4 (doctests + property tests) |
| 92 | Benchmark harness | Go testing.B, criterion | adopt in 0.3 (`gencai bench` implementing Kalibera–Jones protocol + bootstrap CI) |
| 93 | Debugger and time-travel debugging | gdb, rr, Elm time travel | adopt in 0.4 (source-mapped debugger) / later 1.x (time-travel replay over deterministic logs, #127) |
| 94 | Online playground | Go, Rust, Gleam playgrounds | adopt in 0.2 (soft-preview Pyodide runner for H1 feedback) / 0.4 (public GitHub Pages 20-step money/CSV tour, D-027) |
| 95 | Documentation generator | javadoc, rustdoc | adopt in 0.4 (`gencai doc` + machine-readable `llms.txt` and per-error `.md` pages) |
| 96 | Editions / compatibility promise + migration tool | Rust editions, Go 1 promise, `go fix` | adopt in 0.4 (`edition = "2027"` field) / 1.0 (Core compatibility promise + `gencai fix --edition`, D-037) |
| 97 | Content-addressed code, no dependency hell | Unison | restricted in 0.3 (content-addressed per-function build cache; source files remain Git-friendly text) |
| 98 | Reproducible builds | Nix, Bazel, Go | adopt in 0.3 (deterministic C output aim) / 0.7 (bit-identical verified builds in Track C) |

## 8. AI-native, safety-critical, human interface
| # | feature | from | status |
|---|---|---|---|
| 99 | AI calls as a typed, logged, failure-aware effect | new (gencai) | adopt in 0.2 (`ask` with `AI` effect, `Result`, timeout, audit log, stdlib `urllib`, D-032) |
| 100 | Docs and tools for AI agents (llms.txt, MCP server) | Go gopls MCP, 2025 practice | adopt in 0.4 (`gencai mcp`, `llms.txt`, per-error `.md`, Apache-2.0 HumanEval corpus, D-031) |
| 101 | Probabilistic values and testing | Church, Stan, quantum PLs | adopt in 0.2 (seeded `Random` effect) / 0.6 (`expect_distribution` chi-square/CI assertions) |
| 102 | Safety-critical subset (no GC pauses, bounded memory) | Ada Ravenscar, MISRA C, SPARK | adopt in 0.7 (Track C `mode certified`: zero post-init heap, bounded loops/stack, D-021) |
| 103 | Qualified / verified compiler path | CompCert, Ferrocene | restricted in 0.7 (MISRA-oriented C emission targeting CompCert + IEC 62304 qualification roadmap, D-021) |
| 104 | Data-flow / privacy labels (data leaving a device) | Jif, information-flow types | adopt in 0.7 (Track C: `Neural`/`Personal` labels + `Egress` requiring `Consent` capability, D-021) |
| 105 | Accessibility: voice-codable, screen-reader friendly | Talon practice, Quorum | adopt in 0.8 (Track H: spoken-name table, explicit-end skin, constrained `gencai intent`, D-021) |
| 106 | Evidence-based syntax design (user studies) | Quorum | adopt in 0.2 (H1 Round 1 starts before syntax freeze) / 0.4 (H2 telemetry) / 0.8 (H3 preregistered RCT with Randomo placebo, D-021) |

## 9. Quantum computing
| # | feature | from | status |
|---|---|---|---|
| 107 | Qubit type with no-cloning enforced (linear/affine qubits) | Guppy `@owned`, Silq, QWIRE | adopt in 0.6 (Track Q: linear `Qubit` resource; explicit `measure` or `discard`, D-020) |
| 108 | Quantum kernels inside a classical program (host/kernel split) | Q# operations, CUDA-Q `@kernel`, Catalyst `@qjit`, Guppy | adopt in 0.6 (Track Q: `quantum fn` kernel subset, `quantum` reserved in 0.1) |
| 109 | Gates and circuits as first-class values; circuit builders | Qiskit, Cirq, Quipper | adopt in 0.6 (Track Q: gate stdlib + composable circuit values) |
| 110 | Measurement as an effect (consumes the qubit, yields a classical bit) | Guppy, Q#, OpenQASM 3 | adopt in 0.6 (Track Q: `measure` consumes `Qubit`, returns `Bool`, carries `Measure` effect) |
| 111 | Mid-circuit measurement and classical feedback (real-time control flow) | OpenQASM 3, QIR Adaptive profile | restricted in 0.6 (`if` branching on measurement results) / later 1.x (Adaptive dynamic loops) |
| 112 | Automatic uncomputation of temporary qubits | Silq, Qrisp, Q# `within…apply` | restricted in 0.6 (Track Q: `with ancilla` auto-uncompute for `qfree` blocks only, D-020) |
| 113 | Reversible functions; adjoint (inverse) and controlled versions generated automatically | Q# `Adj + Ctl`, Quipper, Silq | restricted in 0.6 (Track Q: auto-adjoint and auto-controlled for `qfree` kernels only) |
| 114 | Compile-time resource estimation (qubits, gates, depth, T-count) | Azure resource estimator, Quipper | adopt in 0.6 (Track Q: `gencai check` prints qubit/2Q-gate/depth/success estimate) |
| 115 | Hardware capability profiles checked at compile time | QIR Base/Adaptive profiles | adopt in 0.6 (Track Q: compile-time target profile verification, D-020) |
| 116 | Output standard formats: OpenQASM 3 and QIR | OpenQASM 3 (Cross et al. 2022), QIR Alliance | adopt in 0.6 (Track Q: OpenQASM 3 first, QIR Base next) / 1.x (QIR Adaptive) |
| 117 | Simulators: CPU and GPU statevector, seeded and replayable for tests | Qiskit Aer, cuQuantum, Quantinuum Selene | adopt in 0.6 (Track Q: built-in Python ≤16q & C ≤26q seeded simulator; optional GPU via CUDA-Q/Aer) |
| 118 | Run on cloud quantum hardware (IBM, Azure, Braket, Quantinuum) — opt-in, never by default | Qiskit Runtime, Azure Quantum, Amazon Braket | adopt in 0.6 (Track Q: optional Python provider plugins; billable QPU requires explicit confirmation) |
| 119 | QPU as one more device beside CPU/GPU/TPU (async jobs, capabilities descriptor) | CUDA-Q targets, PJRT-style devices | adopt in 0.6 (Track Q: async `Job` + capability descriptor; never auto-selected when billable) |
| 120 | Statistical testing of probabilistic results (shots, confidence bounds) | Qiskit testing practice, property testing | adopt in 0.6 (Track Q: `expect_distribution` + seeded replay, Q2 row) |
| 121 | Differentiable quantum programs (variational / hybrid optimization) | PennyLane, Catalyst | later 1.x (parameter-shift / hybrid gradient support once autodiff #49 lands) |
| 122 | Error-correction and logical-qubit awareness (future hardware) | Guppy/HUGR, Q# roadmap, IBM Starling plans | later 1.x (logical-qubit annotations and surface-code resource estimates as hardware matures) |
| 123 | Quantum algorithm library (Grover, QFT, phase estimation, VQE, QAOA) | Qiskit, Q# libraries | adopt in 0.6 (Grover, QFT, phase estimation) / later 1.x (VQE, QAOA) |

## 10. Systems, serialization, capabilities & auditability (plan-1 additions)
| # | feature | from | status |
|---|---|---|---|
| 124 | Structured schema serialization & deserialization (JSON, CSV, binary codecs from types) | Rust Serde, Protobuf, Go `encoding/json` | adopt in 0.2 (stdlib JSON/CSV for ledger beachhead, D-027) / 0.4 (derived type-checked codecs) |
| 125 | Object-capability sandboxing & explicit authority passing | E, Pony capabilities, WASI | adopt in 0.5 (Track A: WASI filesystem/net capabilities) / 0.7 (Track C: `Consent` capability for `Egress`) |
| 126 | Explicit C-ABI memory layout control (`extern struct`, alignment, packed/bitfields) | C, Rust `#[repr(C)]`, Zig `extern struct` | adopt in 0.3 (`extern struct` in `unsafe` for C FFI) / 0.7 (certified deterministic layout) |
| 127 | Deterministic replay & structured audit logging (clocks, RNG, AI calls, quantum shots) | rr, Temporal, Quantinuum Selene | adopt in 0.2 (seeded `Random` + logged `AI` effect, D-032) / 0.6 (quantum shot replay, D-020) |
