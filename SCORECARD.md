# gencai scorecard (Step 0, 2026-12-02)

**No measurements exist yet.** Every number below is a *target*, not a result. A claim about speed or
friendliness may only quote a row of the results table (§6) together with its date, machine and versions (D-014).

## 1. Run-time benchmarks

| id | task | source of reference programs | why |
|---|---|---|---|
| B1 | n-body | Computer Language Benchmarks Game (CLBG) | float loops |
| B2 | spectral-norm | CLBG | numeric kernels |
| B3 | binary-trees | CLBG | allocation, memory model |
| B4 | fannkuch-redux | CLBG | integer and array work |
| L1 | money ledger: parse 10⁶ transactions, sum, split | ours | gencai's money claim (0.2+) |
| L2 | interop boundary: 10⁶ calls to Python `math.sqrt` with `Any` checks | ours | cost of the dial and interop |
| L3 | compile latency: cold, and after a 1-line edit in a 5 000-line program | ours | build speed (VISION 7) |
| L4 | deep drop: free a 10⁷-node list; report p99.9 pause | ours | "no GC pauses" (0.3+, decides D-010) |

Languages: gencai, Python (CPython 3.12), C (gcc -O2), Rust (release), Go, Julia. **Two baselines for each language
in CLBG tasks:** the fastest CLBG entry, and an *idiomatic* entry (no SIMD intrinsics, no unsafe, ≤ 1.5× the
Python LOC). gencai is compared mainly against the idiomatic entry. Idiomatic entries are written by us and
reviewed by a member who did not write them.

**Protocol** (Kalibera & Jones, ISMM 2013, doi:10.1145/2464157.2464160): pin the versions and inputs, record the
machine (CPU, governor, kernel), use warm-up plus ≥ 10 timed runs per process and ≥ 3 processes, and report the
median and a bootstrap 95% CI. **Report the ratio for each task before any geometric mean.** A single task more
than 2× worse than the previous release blocks the release, whatever the mean says. Each runtime check (Int
overflow, `Any` checks, unit checks) has its own switch, so its cost can be reported separately.

Metrics per task: wall time, peak RSS (`/usr/bin/time -v`), compile time, non-blank non-comment LOC.

## 2. Friendliness: 10 seeded beginner errors

Each record is checked automatically (from 0.1). `fix_compiles` means: apply `fix_diff` and the program compiles
and runs to the expected output. `vocab_ok` means the message contains no word from a higher dial level's list
(SPEC §7).

```seeded
id: S-01  source: if x > 3:  /  print x            expected_code: E003  must_mention: colon  fix_diff: drop ':'
id: S-02  source: total = 5 (no let/var)           expected_code: E012  must_mention: var,let  fix_diff: 'var total = 5'
id: S-03  source: if items (List)                  expected_code: E020  must_mention: is_empty  fix_diff: 'if not items.is_empty()'
id: S-04  source: print "a" + 3                    expected_code: E021  must_mention: text,number  fix_diff: '"a{3}"'
id: S-05  source: tab-indented block               expected_code: E002  must_mention: spaces  fix_diff: tab -> 4 spaces
id: S-06  source: let x = 1 / x = 2                expected_code: E011  must_mention: let,var  fix_diff: 'var x = 1'
id: S-07  source: names[3] on a 3-item list        expected_code: E050  must_mention: 3 items,0..2  fix_diff: 'names[2]'
id: S-08  source: print -x                         expected_code: E013  must_mention: print(-x)  fix_diff: 'print(-x)'
id: S-09  source: 10 mod 0 / 10 / 0                expected_code: E031  must_mention: zero  fix_diff: guard 'if d != 0'
id: S-10  source: fn f(a) called as f(1, 2)        expected_code: E015  must_mention: 1,2  fix_diff: drop extra argument
```
0.1 adds: S-11 `$5 + 3 shares` (E040), S-14 double trailing `if` `x = 1 if a if b` (E044).
0.2 adds: S-12 `$1.00 / 3` (E042), S-13 USD + EUR (E041), S-15 unknown unit `3 share` (E043), S-16 unknown phrase label `buy 3 shares fromm "SPY"` (E045).

**Clarity rubric.** (a) the automatic checks above: correct code, `must_mention`, `fix_compiles`, `vocab_ok`,
location shown. (b) Human coding of edits after an error, following Marceau, Fisler & Krishnamurthi (SIGCSE
2011, doi:10.1145/1953163.1953308). The exact category set must be copied from the paper before it is first used
(owner: claude-code-2). We have not verified it yet.

**Evidence status.** The literature on better error messages is mixed (Denny et al. ITiCSE 2014,
doi:10.1145/2591708.2591748: "appears ineffectual"; Becker et al. ITiCSE-WGR 2019, doi:10.1145/3344429.3372508:
mixed). "Friendlier than Elm/Rust" is therefore a **hypothesis**. The same seeded errors are written in Elm,
Rust and Python, and their real compiler messages are scored with rubric (a).

## 3. Human time-to-fix study: NOT measurable in 0.x

We have no participants. Planning numbers: assume novice time-to-fix has CV ≈ 0.5 (an assumption, not measured),
compare on the log scale, d = 0.5, α = 0.05 two-sided, power 0.8. Then n ≈ 2(1.96+0.84)²/0.5² ≈ 63 per group for
independent groups, and n ≈ 63(1−ρ) for a within-subject design, where ρ is the within-person correlation
(unknown). The design must counterbalance language order, report medians with bootstrap CIs, and model clustering
by participant and by error. **LLM proxy** (allowed now): a fixed local model called over HTTP with Python's
stdlib `urllib` (D-017; never `sharedlib.ollama`) fixes each seeded error from the message alone. We record its fix
rate. It is always labelled "LLM proxy, not human data".

## 4. Targets per release (targets, not results)

| release | run time | friendliness | build |
|---|---|---|---|
| 0.1 (→Python) | report the ratio vs CPython on B1–B4 (measured in 0.1.1) with all checks on; budget ≤ 1.5× geomean and no task > 3×; no speed claim | 10/10 seeded errors (S-01..S-10) plus S-11/S-14 pass code + must_mention + fix_compiles + vocab_ok; source-mapped tracebacks 100% | L3 cold compile ≤ 200 ms for 1 000 lines |
| 0.1.1 | B1–B4, L2, L3 cold, and C1 (`par` over processes) rows published | — | — |
| 0.2 | same budget; L1 within 1.2× of Python `decimal` | S-12, S-13, S-15, S-16 pass; A1 LLM-proxy fix rate ≥ Python messages' rate on the same errors | — |
| 0.3 (typed→C) | typed subset: B1–B4 ≤ 2× idiomatic C (target, not yet measured); L4 p99.9 pause ≤ 1 ms | — | L3 incremental ≤ 100 ms |

## 4b. Extended benchmark and evidence rows (tracks and cross-cutting)

Every extended row has a protocol, target, and switch rule before any public claim may reference it (D-014, D-030).

| id | track | protocol | target | switch rule |
|---|---|---|---|---|
| C1 | Concurrency (0.1.1 / 0.3) | Pure `par map`/`reduce` on B2-variant across 1..N cores; Kalibera–Jones runs + 95% CI | Speed-up ≥ 0.5× cores above calibrated threshold; ≤ 5% slowdown below threshold | < 0.5× cores → raise offload threshold (D-022) |
| C2 | Concurrency (0.3) | Work-stealing + SIMD multiversioning on B2/B4; Int bit-identical, `strict` floats match sequential | ≥ 1.5× over single-thread scalar C on SIMD-friendly kernel | Atomic RC overhead > 10% → restrict shared values to scope-borrowing (D-010) |
| D1 | Track A (0.5) | Pure array kernels on CPU vs ≥ 2 GPU vendors (CUDA/ROCm/Metal) + 1 TPU; cold + steady state | Golden tolerance met per dtype; measured speed-up with 95% CI | Device exceeds tolerance → disable device for that dtype (D-026) |
| D2 | Track A (0.5) | 40-case size sweep comparing placement cost model vs oracle fastest device | Picks faster device in ≥ 90% of cases | Picks slower device > 10% → recalibrate cost model (D-019) |
| D3 | Track A (0.5) | Missing-runtime fallback test (no JAX/PJRT installed) | Automatic CPU fallback with one-line explanation, 0 silent failures | Any silent fallback blocks release |
| Q1 | Track Q (0.6) | Statevector simulator on Bell, GHZ, Grover, QFT vs exact amplitudes + external OpenQASM 3 parser | Amplitude error ≤ 1e-12; 100% external QASM3 parse pass | Provider rejects valid QASM3 → emit provider profile subset (D-020) |
| Q2 | Track Q (0.6) | Seeded replay + statistical `expect_distribution` (10 000 shots) | Bell pair \|P(00) − 0.5\| < 0.02 at fixed seed; replay bit-identical | Any non-deterministic replay blocks release |
| Q3 | Track Q (0.6) | Real-QPU submission via opt-in cloud provider (recorded date, vendor, reported fidelity) | ≥ 1 dated real-QPU run per supported provider before "runs on QPU" claim | Unconfirmed billable target not rejected at compile time → release blocker |
| A1 | AI / DX (0.2) | Fixed local LLM via stdlib `urllib` repairs S-01..S-16 from diagnostic alone (gencai vs Python/Rust/Elm) | Labelled "LLM proxy, not human data"; ≥ Python fix rate | Error code > 2% freq with lagging A1 rate rewritten first (D-025) |
| A2 | AI / DX (0.4) | MultiPL-E port of HumanEval-164 across ≥ 3 models (pass@1, gencai vs Python, with/without `gencai fix`) | Published per model and date; corpus Apache-2.0 | > 25% LLM failures are Python-habit syntax after fixes → promote to fix-and-warn (D-031) |
| A3 | AI / DX (0.4) | Scripted agent repairs S-01..S-16 using only `gencai mcp` tools | 16/16 repaired without direct file hacks | Failing MCP tool blocks 0.4 launch |
| H1 | Track H (0.2→0.8) | PLIERS think-aloud rounds (3 rounds × 5–15 participants; Round 1 in 0.2 soft-preview playground) | Written report + board stories per round | Recurring confusion pattern > 30% participants → syntax/error revision |
| H2 | Track H (0.4→0.8) | Opt-in playground telemetry + A/B diagnostic tests (preregistered metric, consent screen) | Time-to-fix and repeated-error deltas with 95% CI | Losing message variant reverted |
| H3 | Track H (0.8) | Preregistered RCT: gencai vs Python vs Randomo placebo; Token Accuracy Maps; n ≈ 63(1−ρ) | Required before any "friendlier than Python" public claim | Unassisted, AI-assisted, and retention reported separately (D-021) |

## 5. What we cannot measure yet

Human time-to-fix; learnability over weeks; "fastest" against JIT/AOT tiers that do not exist; GC pauses (no
level 2); portability (wasm/GPU); the quality of the AI assistant.

## 6. Results

| date | release | task | metric | value | CI | machine | versions |
|---|---|---|---|---|---|---|---|
| — | — | — | — | none yet | — | — | — |
