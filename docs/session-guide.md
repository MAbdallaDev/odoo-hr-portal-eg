# Session guide

The fixed shape of a Claude Code work session in this repository: what one session covers, how it
opens, how it closes and how the next one continues. The task loop itself is in
[implementation-guide.md](implementation-guide.md) §2; this guide does not repeat it.

## 1. Principle: the repository is the memory

A new session never needs a summary of the previous one. Everything it needs is in four places:

| Question | Where the answer is |
|---|---|
| What is finished, what is next? | Ticks in `specs/NNN-name/tasks.md` |
| What was changed and why? | Commits on the branch `NNN-short-name` |
| What was unclear, and what was decided? | `docs/gaps/` and the corrected spec files |
| How do we work? | `AGENTS.md` |

Do not write handoff or summary files. If something matters for the next session, it belongs in
one of the four places above before the session closes.

## 2. Sessions, models and size

| Session | Job | Model |
|---|---|---|
| Main | Plan, decide, change documents, start the next session. No addon code. | Opus 5.5 |
| Work | Tasks of one spec: code, tests, explanation | Sonnet 5.5 (Opus 5.5 when most tasks of the next phase are `[STRONG]`) |
| Review | Review one finished spec before merge (`implementation-guide.md` §4.3) | Opus 5.5 |
| Final review | Second review of the implementation **and** of the review, only when `implementation-guide.md` §7 says so | Strongest model available, fresh session |

- Work sessions never open other sessions. They report and stop; the main session (or the
  maintainer by hand) starts the next one.
- Never two specs in one session. Questions about anything else go to the main session.
- Choose the model when the session starts and keep it: switching in the middle re-reads the whole
  conversation.
- Sonnet may implement a single `[STRONG]` task. It says so in the report, and the Opus review
  checks that diff line by line before the merge.

### When to stop: by size, not by number

There is no fixed number of sessions per spec. A work session continues through `tasks.md` until
one of these limits. Check after every finished task (in the desktop app, the session usage tool
gives both numbers):

| Signal | Do |
|---|---|
| Context at 150k tokens or 50 % of the window, whichever comes first | Start no new task. Close with section 5. |
| End of a phase with context above 100k tokens | Close here: a phase end is the best place to stop. |
| 5-hour plan limit at 85 % | Finish the current task, close, continue after the reset. |
| The conversation was compacted | Finish the current task and close. |
| The same error came back after two fixes | Stop and report the cause found so far. |
| The spec is finished | Close. Next is the review session. |

Never stop in the middle of a task to respect a limit. The main session follows the same 50 % rule:
replace it with a new one; the repository holds the state.

### Spend tokens on the work

- Read what `AGENTS.md` §1 lists for the session type, not every document.
- In a long file, find the section first (`grep -n`), then read only that part.
- Send long output (`make test`, `make lint`, installs) to its log file and read only the result and
  the errors.
- Do not read a file again when it has not changed.
- No subagents unless the maintainer asks.

### Answers to the maintainer

Short, clear and complete, in that balance:

- Start with the result or the answer. Then only what the maintainer needs to understand, decide or
  do.
- Normal answer: about 10-15 lines. Explanations in learning mode: as long as the idea needs, one
  idea at a time, with a small example.
- Never hide or soften to stay short: failed tests, risks, skipped steps, security points and
  anything uncertain are always said, in one clear line each.
- Simple words. Explain a new Odoo term the first time it appears.
- Put extra detail behind an offer ("ask me for X"), not in the answer.
- English, then a 1-2 line summary in Egyptian Arabic. Do not mix both in one sentence.

## 3. Learning mode

The maintainer is learning Odoo 19 through this project, so a work session also teaches. The
teaching happens in the chat; it adds no files and no extra comments in the code.

1. **Before the code** (again at each new phase): explain in about 10 lines what the phase builds, the
   Odoo ideas it uses
   and what to read first (the exact sections of `spec.md`, `plan.md` and `tasks.md`). Offer one
   easy task, not `[STRONG]`, for the maintainer to write by hand. Wait for "go".
2. **During the code:** one task at a time, one commit per task, one or two lines per task on what
   was done and why.
3. **After each phase:** a reading tour of the changed files, in reading order, with one line on why
   each exists. Point to the lines that matter most.
4. **Check:** answer questions, then ask the maintainer 2-3 short questions about the new ideas.
   Explain again what was not clear.

If the maintainer takes the easy task, review their code as a reviewer: say what is wrong and why,
and let them fix it.

**Fast mode** (001 T001-T008 only): the maintainer already knows this tooling from `odoo-real-estate-eg`.
Copy and adapt the files and explain only what differs. Skip steps 1 and 4.

## 4. Opening message

The same text every time; change only the spec number. Title the session by its first task, for
example `001 from T009`.

```text
Spec 001. Continue from the first unticked task.

Work as described in docs/session-guide.md, in learning mode.
First tell me in a few lines: the branch, the last ticked task, the next phase, and any blocking
gap. Then do the "before the code" step and wait for my "go".
Commit each finished task on the spec's branch. Do not push.
```

What Claude does on this message:

1. Read the files `AGENTS.md` §1 lists for a work session.
2. Check `git status` and the branch. If there are uncommitted changes it did not make, stop and
   ask. Create the spec's branch from `main` if it does not exist.
3. Check that the specs this one depends on are merged ([roadmap.md](roadmap.md) §2).
4. Run `make test` once to confirm a green start (skip it until T001 has created the `Makefile`).
5. Report, teach, wait for "go", then follow the task loop.

The message authorises local commits only. Push, pull request, merge and tag each need a separate
request.

## 5. Closing a session

A session is closed only when all of these are true:

- [ ] Every task worked on is either finished (test passed, ticked, committed) or untouched. No
      half-finished task is left behind; if one must stop midway, its state is written as a note
      under the task in `tasks.md` and the task stays unticked.
- [ ] `make test ADDON=<addon>` and `make lint` were run, and their real result is reported.
- [ ] New gaps are in `docs/gaps/` and wrong documents are corrected.
- [ ] Every ticked task has its `Evidence:` line filled with a real command and result; no
      `[MANUAL]` task or Definition of done line was ticked.
- [ ] `git status` is clean.
- [ ] The reading tour and the check of learning mode are done, or the maintainer skipped them.

The closing report uses the template of [AGENTS.md](../AGENTS.md) §9 (tasks with evidence, what was
not run, requirements touched, numbers changed, documents changed, `[STRONG]` tasks, sudo changes,
design rules, gaps). The chat answer to the maintainer stays short (section 2); the template is the
full report. Do not open or propose the next session; that is decided in the main session.

## 6. Review session (one per spec)

```text
Review spec 001 before merge.

Work as described in docs/session-guide.md.
Review the whole branch against main with docs/implementation-guide.md §4.3 first (evidence
checks R1 to R9), then §4.1 and §4.2, then the definition of done in §6.2.
Report the findings first as a table, then the ticks audited, the requirement matrix, the numbers
searched, the mutations tried and what you did not check. Do not fix anything yet.
```

A fresh session reviews better than the one that wrote the code. The manual quickstart is done by
the maintainer; the reviewer never ticks it.

### Final review (only when `implementation-guide.md` §7 applies)

```text
Final review of spec 003 after the review and its fixes.

Work as described in docs/session-guide.md and docs/implementation-guide.md §7.
Inputs: the branch against main, specs/003-profile-contract/tasks.md, the implementer's report,
the reviewer's report and the fix commits.
Repeat §4.3 on every [STRONG] tick and every SC, then audit the reviewer's work: each finding and
its fix, three areas the reviewer called fine, and three of the reviewer's mutations.
Report the findings and a decision (merge / merge after fixes / back to the implementer).
Do not fix anything.
```

## 7. When a session goes wrong

| Situation | Do |
|---|---|
| Answers get worse before any limit of section 2 | Finish or revert the current task, close with section 5, start a new work session for the remaining tasks from the main session |
| The same error was "fixed" twice and is back | Stop, ask for the cause before another attempt; if still stuck, report it to the main session, which starts a session for that error only |
| A change to the plan is needed | Change the documents in the main session and commit, then continue the code |

## 8. Parallel sessions

Only specs 003, 004 and 005 can run in parallel, and only after 002 is merged.

- Each session needs its own git worktree and branch.
- `odoo-src/`, the virtual environment and `odoo.conf` are not in git, so each worktree needs its
  own `make setup`.
- All worktrees share the `hrp_test` database and port 8020: never run `make test`, `make demo` or
  `make run` in two sessions at the same time.

Working in sequence is simpler and is the default.
