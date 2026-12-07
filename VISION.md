# gencai — vision (Murat, 2026-12-02)

Name (2026-12-02, Murat): **gencai**, after Iain M. Banks' 1996 novel: an object so far ahead that it outclasses
every civilization's technology. Source files end in `.gai`; the command is `gencai`.

Murat: "it has to be much more user friendly than any other language, it has to be the fastest, in other words,
optimize every aspect of language skills" — and include the best of ALL languages (Python, C/C++, Rust and beyond).

Core idea: the programmer writes what they mean; the compiler does the hard work.

Aspects to optimize (each needs a measurable target on the scorecard):
1. Learnability — progressive disclosure: `print "hello"` is a whole program; types/ownership/contracts invisible
   until wanted; one obvious way to do things.
2. Readability — near-English, but precise: `buy 3 shares of SPY if price < average(200 days)`; money, %, dates,
   units built in.
3. Writing speed — inference everywhere; AI assistant that knows the language rules.
4. Errors — plain English + a concrete fix for every error ("you're adding dollars to shares...").
5. Safety — no null, no memory bugs, no data races; effects (Network, Disk, Broker, AI, Random) in signatures;
   contracts (`ensures spent <= $10`) checked.
6. Run speed — tiered execution (interpret -> JIT -> AOT with profiles), automatic parallelism from effect info,
   automatic data layout, no GC pauses (ownership), search-based optimization of hot loops. Claimed only when
   measured: public benchmark scorecard vs C, Rust, Go, Julia, Python.
7. Build speed — incremental, content-addressed.
8. Portability — Linux/Windows/Mac/phone/browser (wasm)/GPU.
9. Interop — call Python, C and C++ libraries directly from day one.
Borrowed ideas: Python (readability, ecosystem), C/C++ (speed, hardware), Rust (ownership, cargo tooling), Go
(simplicity, concurrency), Erlang (supervised processes), Haskell/OCaml (types, no null, pattern matching),
Koka/Unison (effects, content-addressed code), Zig (comptime), Julia (multiple dispatch), APL (arrays), SQL/Prolog
(declarative), Lisp/Smalltalk (live programming), Ada/SPARK/Dafny (contracts/proofs), Swift/Kotlin (ergonomics),
JS/wasm (runs everywhere). New: AI calls as a typed, logged, failure-aware effect.

Roadmap (each step: debate -> consensus -> build -> tests, by the debate team):
0.0 spec + scorecard  ·  0.1 syntax + friendly errors, compiles to Python (whole Python ecosystem)  ·
0.2 effects, money/units, contracts  ·  0.3 fast path: typed subset -> C (later LLVM), measured on the scorecard.

Added by Murat (2026-12-02):
10. Installs everywhere — Windows, macOS, Linux, on every CPU (x86_64, ARM64, ...): installer scripts, pip/pipx,
    and standalone binaries.
11. Uses all the hardware — the installer checks the machine (CPU cores and SIMD, RAM, GPU, TPU/NPU) and gencai
    takes advantage of everything available, without the programmer writing device-specific code, with automatic
    fallback and identical results on every device. Claimed only with measured speed-ups on the scorecard.
12. Quantum-ready — gencai learns from quantum programming (e.g. linear types for no-cloning, automatic
    uncomputation, hybrid classical–quantum control) and can write and run quantum programs: emit standard formats
    (OpenQASM 3 / QIR), run on simulators (CPU/GPU) and real quantum hardware through cloud backends, treating a QPU
    as one more device beside CPU, GPU and TPU. Claims only for what is demonstrated.
13. The best human–computer interface — gencai learns from human languages and cognitive science (how people
    read, remember and disambiguate language; non-English speakers; voice and accessibility) so it is the clearest
    bridge between people and machines. It must be fit for future human-interfacing and implanted devices (e.g.
    brain–computer interfaces and AI chip implants): safety-critical, certifiable (medical-device software
    standards), bounded in time and memory, and strict about personal and neural data leaving the device.
14. Concurrency and parallelism built in — multithreading, parallel processing, async I/O, and distributed work
    are first-class and safe: no data races (checked by the compiler), structured concurrency (tasks can't leak),
    Erlang-style supervised processes for programs that must never die, parallel loops/maps over all CPU cores,
    SIMD, and the same model scaling out to GPUs/TPUs and many machines. Easy by default; speed-ups claimed only
    when measured.
