# Brief: rename-1 — pick a new name for the language (currently "Excession")

## Owner's request (Murat, 2026-12-07)
Murat wants a NEW name for the language. It must be: fancy, impressive, memorable, ad-friendly,
aggressive, funny. Positioning: "the best software language for AI".

## Decision mandate
Force a decision. No rejection, no OPEN/pending. The debate ENDS with exactly ONE chosen name
plus two ranked backups. Murat gets the final say, but the team must recommend one.

## Candidates already checked (2026-12-07, may be stale)
Free on PyPI, npm, crates.io, GitHub, AND the .com domain:
- Brainzooka
- Wrecklang
- Grizzbrain
- Smartillery
- Hulkode (risk: Marvel's "Hulk" trademark)

Free on the package stores, but the .com is taken:
- Phrena
- Ratiola

The team MAY propose new names (max 5 new ones), but every finalist must be checked.

## What each finalist must pass
1. Not taken on PyPI, npm, crates.io, GitHub org/repo name (check with real lookups: curl / pip index / npm view).
2. Domain: .com preferred; otherwise a .dev/.org/.ai must be free (RDAP lookup, e.g. https://rdap.org/domain/NAME.com).
3. No obvious trademark clash (search for an existing software product or famous brand with that name).
4. Short command name and file extension that don't clash with common tools (`which CMD`, check common extensions).
5. Easy to say and spell after hearing it once; not offensive in English or Turkish.

## Output (write to debates/rename-1-decision.md)
- Chosen name, command name, file extension, domain to buy, one-line tagline.
- Two backups, ranked.
- Table: every finalist x each check above, with the evidence (URL/command output).
- Rename plan (DO NOT carry it out): files/places in the repo that would change (package name, `exc`
  command, `.exc` extension, README, AUTHORS/NOTICE, release workflow, PyPI/stores), plus how to keep
  old `.exc` files and the `exc` command working during the change.

## Not allowed in this debate
- No renaming in the repo, no commits, no pushes, no domain purchases, no account sign-ups.
- Public credit stays: Murat A. Genc (@muratagenc), creator and lead designer.
