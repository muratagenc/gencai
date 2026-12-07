# Rules the team works under

These are given to every member on every turn (the working copy is `.debating.md`).

## Decision mandate (Murat A. Genc)
> "Force the team to make a decision, no rejection, outcome is the most important goal."

1. **Every debate ends with a decision.** "Open", "pending" or "until we have data" are not outcomes. If evidence
   is missing, the team picks the best default now, writes down the measurement that would change it, and moves on.
   Changing a decision later on evidence is normal; leaving it open is not.
2. **No rejecting goals in [VISION.md](VISION.md).** A hard goal can't be dropped as a "trap". The team finds the
   design that delivers it (a restricted form, a later release, a library instead of syntax). Risks become
   constraints, not vetoes.
3. **Outcome first.** Prefer the choice that gets working, measured code into people's hands soonest. Dissent is
   recorded in one line and does not block.

## Honesty
4. **Numbers, not adjectives.** Claims that gencai is fast or friendly may only quote a measured row of
   [SCORECARD.md](SCORECARD.md), with date, machine and versions. Until then: no speed claims.
5. **Every decision is written down** in [decisions.md](decisions.md): what, why, who disagreed.
6. **Nobody grades their own work.** The leader builds; another member verifies; Claude Code reviews for Murat.

## Engineering
7. **Anyone can run it.** The toolchain needs only Python 3.10+ and its standard library — no pip packages.
8. **Tests or it isn't done.** Every feature comes with tests; every example in the spec is a test.
9. **Small, finishable steps.** Each step is scoped so it can be built, tested and measured in one session.
10. **Reuse.** For every algorithm we design we ask: "should this be in our shared library?" Generic pieces are
    copied into it for Murat's other projects; gencai itself never depends on anything outside this repo.
11. **Feature-admission gate (D-035, Hoare rule).** No language feature enters [SPEC.md](SPEC.md) without:
    (1) a [VISION.md](VISION.md) item it serves, (2) cited evidence or measured need, (3) `gencai`/`expect`
    golden tests, (4) misuse error code(s) with fixes, (5) a Cognitive Dimensions note, and (6) an update to the
    "not in this release" list. Use [debates/brief-template.md](debates/brief-template.md) and
    [eep/0000-template.md](eep/0000-template.md).
