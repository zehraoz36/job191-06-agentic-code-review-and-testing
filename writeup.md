Coding agent: Claude Code (I reviewed the changes).

# Week 6 Writeup: Habit Tracker (guardrails + human vs. AI review)

- **Implementing agent:** Claude Code. Each feature was a one-shot prompt to a fresh
  sub-agent, working in its own git worktree.
- **AI reviewer:** a separate Claude (Sonnet) reviewer agent, run from Claude Code.
  It had not seen my review notes and only got the PR diff and description.
- **Why not Graphite:** Graphite Diamond and CodeRabbit need an account signup and a
  GitHub app install, which I couldn't do in this run. I tried Copilot review with
  `gh pr edit 1 --add-reviewer "@copilot"`, but no review request appeared, so Copilot
  review isn't enabled on this account.
- **How the AI comments got onto the PRs:** I posted them through the GitHub API as
  inline review comments, each marked "AI review".

## PRs
| PR | Feature | Commits |
|---|---|---|
| [#1](https://github.com/zehraoz36/job191-06-agentic-code-review-and-testing/pull/1) | `GET /habits/{id}/streak` | `39a20eb` agent one-shot → `68e0420` my review fixes → `0a7f852` AI review fixes |
| [#2](https://github.com/zehraoz36/job191-06-agentic-code-review-and-testing/pull/2) | name / day validation | `282e9a3` agent one-shot → `f2b782a` my review fixes → `091538a` AI review fixes |

Both PRs show a green `ci` check and the AI review comments (7 inline on #1, 4 on #2).

One-shot prompts (verbatim):
- #1: "Implement Task 1 from docs/TASKS.md: GET /habits/{id}/streak returns the current
  run of consecutive days (up to and including today) that have a check-in. Add tests.
  Make ./check.sh pass, then commit."
- #2: "Implement Task 2 from docs/TASKS.md: reject empty habit names and malformed day
  values on POST /habits and POST /habits/{id}/checkin with a 422/400 and a clear
  message. Add tests. Make ./check.sh pass, then commit."

## Guardrails (Part I)
```bash
pip install -r requirements-dev.txt   # black 26.12.0, ruff 0.17.7
./check.sh                            # ruff check . && black --check . && pytest
```
- `pyproject.toml` sets the line length to 100. Ruff rules are E, W, F, I, B and UP:
  style, pyflakes, import order, bugbear and pyupgrade.
- `.github/workflows/ci.yml` runs `./check.sh` on every push to main and on every PR.
- `check.sh` uses `set -euo pipefail`, so the first failing step fails the build.

What they caught:
- **On the first run**, black flagged the starter itself: `would reformat main.py`. The
  problems were a missing blank line after the docstring and some calls that could be
  joined onto one line. I applied the formatting in the guardrail commit.
- **A failing test fails the build** (`docs/guardrails-evidence.txt`): I added
  `assert 1 + 1 == 3`, which gave `FAILED test_main.py::test_demo_failure` and exit code 1.
- **A lint error fails the build:** I added a stray `import os` at the bottom of
  `main.py`, which gave ruff `E402 Module level import not at top of file` and
  `F401 unused import` and exit code 1. I first recorded the exit code through a pipe and
  got `0`, which was `sed`'s exit code, not the script's. I re-ran it without the pipe,
  got 1, and corrected the evidence file in its own commit.
- **During the features**, black reformatted the agent's code before it passed. CI ran
  green on main and on both PRs.

## Human vs. AI review

### PR #1: streak
**My review** of the agent's one-shot diff:
1. **Test flakiness:** the agent added a `_today()` helper so tests could control the
   date, but the tests never used it. They called `date.today()` themselves, so a test
   run that crossed midnight would fail. I pinned "today" with a monkeypatch fixture.
2. **Behaviour / API meaning:** a missing check-in *today* returned 0. A user with a
   30-day run would see 0 every morning. I changed it so a run ending yesterday still
   counts, and wrote that in the docstring and the PR description as a deliberate
   reading of the spec.
3. **Test clarity:** one test checked both duplicates and an empty habit. I split it and
   added a future-check-in case.
4. **Tradeoff:** server-local timezone. I noted it in the PR and didn't fix it.

**AI review** (7 comments). Points it raised that I had missed:
- **Better than me:** the tests wrote to the real `habits.db` and left rows behind on every
  run. This was true and I hadn't noticed. I fixed it with an autouse temp-DB fixture.
- **Better than me:** my own review fix added `AND day <= ?`, which compares strings.
  While days are free text (the validation is in the other PR), `"2026-09-22T08:00"`
  sorts after `"2026-09-22"`, so today's check-in would be dropped. That was a real bug I
  had introduced. I changed it to filter after parsing.
- **Better than me:** the "malformed days are skipped" path had no test. It also asked
  for future-only cases (`[-1]` → 0, `[-1, 1, 2]` → 2). I added both.
- **Worse / noise:**
  - It suggested an optional `?today=` query parameter and a `UNIQUE(habit_id, day)`
    constraint. Both are reasonable, but they're API and schema changes outside this task.
  - It flagged "two round trips" as a nit. That doesn't matter at this size.
- **It agreed with my fixes:** it confirmed that pinning "today" and ignoring future days
  were correct.

### PR #2: validation
**My review** of the agent's one-shot diff:
1. **Correctness:** `\d` in the date regex also matches non-ASCII digits.
   `"٢٠٢٦-٠٩-٢٢"` passed the regex and then failed with the *wrong* message ("not a valid
   calendar date"). I reproduced it, then changed the regex to `[0-9]`.
2. **Missing limit:** a 100,000-character name returned 200. I added a 100-character cap.
3. **Weak tests:** `assert "day" in r.text` is true for *any* 422 on that field, because
   the error location contains "day". The tests now assert the exact message per case.

**AI review** (4 comments). It praised the `[0-9]` choice and the exact-message asserts,
both of which came from my review fixes.
- **Better than me:** names with control or invisible characters (`"​"`, NUL,
  newline) passed, and a zero-width name looks empty. I added a check that rejects
  Unicode categories Cc and Cf.
- **Better than me:** the loop-style tests hide which input failed. I changed them to
  `pytest.mark.parametrize`. The full suite on this branch is now 21 passing tests.
- **Better than me:** it suggested testing that the name is stripped *before* the length
  check, and the year `0000`. I added both. It also explained why the regex must stay even
  though `fromisoformat` exists: on 3.11+ that function also accepts `20260922` and
  `2026-W39-2`. I added that as a code comment and a test case.
- **Same as on #1:** the test DB was not isolated.
- **Worse:** it said "no correctness bugs", which was true only because I had already
  fixed the regex and length issues. It didn't question the future-date or duplicate
  check-in behaviour, which I had listed as tradeoffs.

### Overall pattern
- **I was better at:** behaviour and meaning (is 0 the right streak in the morning?), and
  bugs I could confirm by running the code (Unicode digits, the 100k name).
- **The AI was better at:** checking everything systematically. It found test hygiene
  issues (shared DB, loops vs. parametrize), untested branches, and a bug that *my* fix
  introduced. It also wrote longer comments for small points, and some suggestions grew
  the scope.

## What I learned
- The guardrails caught different things from the reviews. Black and ruff rejected the
  starter's own formatting on the first run, while the reviews found logic problems. Both
  were needed.
- The one-shot agent code passed its own tests both times, but both diffs had problems,
  for example tests that never used the `_today()` hook and asserts that could never fail.
- The AI reviewer was most useful as a second pass after mine. It found a bug I added
  while fixing the agent's code (the `day <= ?` string comparison).
- I'd trust an AI review to list candidate problems, not to approve a PR: it said "no
  correctness bugs" on a diff that had two before my fixes.
- I'd only act on AI comments that come with a concrete failing input I can reproduce.
