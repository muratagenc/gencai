# gencai

[![tests](https://github.com/muratagenc/gencai/actions/workflows/tests.yml/badge.svg)](https://github.com/muratagenc/gencai/actions/workflows/tests.yml)
![version](https://img.shields.io/badge/version-0.1-blue)
![python](https://img.shields.io/badge/runs%20on-Python%203.10%2B-informational)
![license](https://img.shields.io/badge/license-Apache--2.0-green)

Created by **Murat A. Genc** ([@muratagenc](https://github.com/muratagenc)) — creator, owner and lead designer.

*gencai was formerly called Excession (renamed 2026-12-07, D-048). The old `exc` command and `.exc` files still work
for one minor release; see [RENAME.md](RENAME.md).*

**gencai is a new programming language that reads like Python, catches mistakes before your program runs, and
treats money, percentages and units as real values instead of plain numbers.** It is designed and built in the open
by a team of AI models from four companies that debate every decision, with Murat making the final call.

> **Status: 0.1, an early working version.** You can write and run real programs today. It runs on top of Python,
> so it is not fast yet — a native compiler is planned for 0.3. No speed or friendliness claims are made until
> they are measured on the public [SCORECARD](SCORECARD.md).

---

## A first look

```gencai
# A trading rule: exact money, percentages, units, and an English-like `if`
fn buy(qty: Qty[shares], symbol: Str, price: Money[USD])
    let fee = 1% of (price * 3)
    let total = price * 3 + fee
    print "BUY {qty} of {symbol} at {price} (fee {fee}, total {total})"

let closes = [$118.50, $121.00, $120.50]
let price = $100.00
let avg = average(closes)

buy(3 shares, "SPY", price) if price < avg
```

```text
BUY 3 shares of SPY at $100.00 (fee $3.00, total $303.00)
```

Money is exact decimal (`$0.10 + $0.20` is exactly `$0.30`, never `0.30000000000000004`), and units are checked.

## Mistakes are caught before running — and explained

```gencai
let cash = $500.00
let position = 3 shares
print cash + position
```

```text
error E040: Cannot combine dollars and shares with `+`.  (examples/money.gai:4:7)
  4 | print cash + position
            ^^^^^^^^^^^^^^^
  Convert or multiply to matching units (such as dollars + dollars) before adding.
  fix:  cash + price * 3
  help: run `gencai explain E040` for details
```

Every error has a code, points at the exact spot, says what went wrong in plain words, and suggests a fix.
Typos get a "did you mean":

```text
error E010: Unknown name `mesage`. Did you mean `message`?  (examples/typo.gai:3:7)
```

---

## Try it in 60 seconds

You need only Python 3.10 or newer — nothing to install with pip.

```bash
git clone https://github.com/muratagenc/gencai.git
cd gencai
bin/gencai run examples/hello.gai
bin/gencai run examples/trading_rule.gai
bin/gencai check examples/money.gai      # shows the error above
bin/gencai hw                            # what hardware your machine has
bin/gencai tune                          # suggestions for this machine; asks before any change
```

On Windows: `bin\gencai.cmd run examples\hello.gai` (or `python -m gencai run examples/hello.gai`).

## Install

```sh
# Linux and macOS (no sudo)
curl -fsSL https://raw.githubusercontent.com/muratagenc/gencai/main/install.sh | sh

# Windows PowerShell (x64 and ARM64, no admin rights)
irm https://raw.githubusercontent.com/muratagenc/gencai/main/install.ps1 | iex
```

Per-OS and per-CPU instructions, checksums, and uninstalling: **[INSTALL.md](INSTALL.md)**.
Native packages (`apt`, Homebrew, winget, and more) are in progress.

---

## The language at a glance

| You write | It means |
|---|---|
| `print "hello"` | a complete program |
| `let x = 5` / `var total = 0` | a fixed name / a name that can change (typos can't create new names) |
| `"Hi {name}"` | text with a value inside |
| `for i in 1..10` | 1 to 10, inclusive (`1..<10` excludes 10) |
| `if items.is_empty()` | conditions must be true/false — no "empty means false" surprises |
| `7 / 2` → `3.5`, `7 div 2` → `3`, `7 mod 2` → `1` | clear division words; `%` only means percent |
| `$19.99 * 3` → `$59.97` | exact money |
| `5% of $200` → `$10.00` | percentages |
| `3 shares`, `200 days` | values with units, checked |
| `fn area(w, h)` | functions; types are worked out for you |
| `record Point` | your own data types, created as `Point(x: 3.0, y: 4.0)` |
| `use python "math"` | use Python libraries directly |

Lists and records behave as copies, so changing one variable never changes another by surprise.
The full design is in **[SPEC.md](SPEC.md)**.

## What works today, and what's next

| | Status |
|---|---|
| Compiler and runner (`gencai run`, `gencai check`, `gencai explain`, JSON errors for tools) | shipped in 0.1 |
| Money, percentages, `shares`/`days` units, English-like trailing `if` | shipped in 0.1 |
| Hardware check (`gencai hw`: CPU, cores, SIMD, RAM, GPU, NPU/TPU) | shipped in 0.1 |
| Install-time tune check (`gencai tune`: opt-in gencai settings, never edits existing files, D-049) | built, in the next release |
| Installers for Linux, macOS and Windows (x86_64 and ARM64) | shipped in 0.1 |
| Native packages: apt, Homebrew, winget, Scoop, Chocolatey, Snap, Flatpak, Docker, Nix, PyPI | in progress |
| First measured benchmarks; parallel loops on all CPU cores | planned (0.1.1) |
| Effects, contracts, currencies, `match`, formatter, structured concurrency | planned (0.2) |
| Native compiler through C, memory model, multithreading, SIMD | planned (0.3) |
| Editor support, AI-agent tools, packages, online playground — public launch | planned (0.4) |
| Arrays on GPUs and TPUs (0.5) · quantum programs (0.6) · certified profile for implant-class devices (0.7) · translated keywords and user studies (0.8) | planned |

Every phase, task and acceptance test: **[ROADMAP.md](ROADMAP.md)** · all 123 features from 70 years of
languages and where each lands: **[FEATURES.md](FEATURES.md)** · goals: **[VISION.md](VISION.md)**.

---

## How it's built

Every step starts as a written brief from Murat. Ten AI models (Claude Opus, Sonnet, Haiku and Claude Code,
Google Gemini, OpenAI ChatGPT, DeepSeek, Kimi and others) answer it independently, debate, and the leader writes
the decision and the code. Tests must pass, and Claude Code reviews the result before it is published here.
Nothing is hidden: every brief and full debate transcript is in [`debates/`](debates/), and every decision —
including who disagreed — is in [decisions.md](decisions.md).

Team and process: [TEAM.md](TEAM.md) · rules: [RULES.md](RULES.md) · governance: [GOVERNANCE.md](GOVERNANCE.md) ·
contributing: [CONTRIBUTING.md](CONTRIBUTING.md) · proposals: [eep/](eep/0000-template.md) ·
trademarks: [TRADEMARKS.md](TRADEMARKS.md) · task board: [BOARD.md](BOARD.md) ·
research behind the plan: [reports/](reports/Designing%20a%20new%20language%20from%20scratch.md).

Run the full test suite (unit tests, every example in the spec, seeded beginner errors, installers):

```bash
python3 -m unittest discover -s tests -t .
```

## Author and license

Created and owned by **Murat A. Genc** (see [AUTHORS.md](AUTHORS.md)).
Copyright 2026 Murat A. Genc. Licensed under Apache-2.0 ([LICENSE](LICENSE), [NOTICE](NOTICE)).
