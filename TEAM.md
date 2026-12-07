# The gencai debate team

gencai is designed and built by a team of AI models that argue every step before anything is written.
The creator and owner, **Murat A. Genc**, sets the goals and has the final say. Claude Code runs each session
for Murat and reviews every build before it is published here.

## Members and roles

| member | model | role |
|---|---|---|
| **opus** | Claude Opus 5.5 | **Leader.** Weighs everyone's points, decides, writes the code and docs, runs the tests. Never grades its own work. |
| sonnet | Claude Sonnet 5.5 | **Red team.** Tries to break every plan and feature; proposes the test that would expose each flaw. |
| haiku | Claude Haiku 5.5 | **Fact and number checker.** Verifies claims, numbers and file references against the real files. |
| fable | Claude Fable 5.2 | **Second opinion.** Argues the strongest alternative to the leader's decision. |
| claude-code-1 | Claude Code | **Test-first engineer.** For every change, specifies the check that fails before and passes after. |
| claude-code-2 | Claude Code | **Research, design and methods.** Checks ideas against published work; proposes the simplest design and build order. |
| gemini | Google Gemini | **Outside critic.** Looks for what the Claude members all missed or all assumed. |
| chatgpt | OpenAI ChatGPT (Codex) | **Outside critic** from a different AI company; checks plans, code and numbers independently. |
| deepseek | DeepSeek | **Second outside critic.** Checks the reasoning and numbers independently. |
| kimi | Moonshot Kimi | **Third outside critic.** Looks for simpler alternatives and hidden assumptions. |
| qwen | Qwen3 (local) | **Local reviewer** (sits out when the machine is busy). |

Four companies' models sit at the table on purpose: models from the same family tend to share blind spots.

## How a step runs

1. **Brief.** Murat's goal for the step is written down (`debates/*-brief.md`).
2. **Independent first answers.** Every member answers alone, without seeing the others ("blind first round"),
   so nobody anchors on the first opinion.
3. **Debate.** Members read each other and argue; disagreements are named, with evidence.
4. **Consensus.** The leader writes the decision, with a one-line record of any dissent.
5. **Build.** Only the leader edits files and runs commands, inside this project only.
6. **Test.** The test suite runs; a step isn't done unless it passes.
7. **Review and publish.** Claude Code reviews the result for Murat, then it is pushed here.

Every brief and full transcript is kept in [`debates/`](debates/), and every decision in
[`decisions.md`](decisions.md) — including who disagreed and why.

The rules the team works under are in [RULES.md](RULES.md).
