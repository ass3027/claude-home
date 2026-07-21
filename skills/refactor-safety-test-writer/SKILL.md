---
name: refactor-safety-test-writer
description: >-
  Write a test safety net BEFORE refactoring existing code, with a dual purpose:
  (1) lock the code against regressions so a refactor can be proven not to break
  it, and (2) verify the feature actually behaves CORRECTLY — so a test going red
  is a real signal worth investigating, whether it caught a regression you
  introduced or a pre-existing bug. Use this skill whenever the user is about to
  refactor, rewrite, extract, move, or clean up existing code and wants tests
  first — even if they don't say "safety net" or "characterization test" by name.
  Triggers on phrasings like "I want to test X before I refactor it", "cover the
  existing behavior of <feature> before I touch it", "make a safety net", "I'm
  scared to change this without tests", "lock this down before I rewrite it", or
  "write tests for <feature> so I don't break it". The skill investigates the live
  code paths, writes tests that assert correct observable behavior, runs them,
  and reports the result before any refactoring begins. Language- and
  framework-agnostic.
---

# Refactor Safety Test Writer

## What this skill is for and how it differs from pure characterization

You are writing a **safety net before a refactor**, and it has two jobs at once:

1. **Regression protection** — after the refactor, re-running these tests proves
   behavior didn't change. Anything that goes red is a behavior change you
   introduced.
2. **Feature verification** — the test asserts the feature behaves *correctly*, not
   merely that it behaves *the way it currently does*. If the current code is
   already wrong, the test should expose that — a red here is a pre-existing bug the
   refactor is a good occasion to surface.

This is the deliberate departure from a textbook **characterization test**. A pure
characterization test pins down current behavior *as-is*, even when it's wrong,
because its only job is "prove nothing changed." That is the wrong tool here,
because the user also wants to know the feature *works*. So:

> **Assert the behavior the feature is supposed to have.** When the correct
> behavior and the current behavior agree (the common case), the test is green and
> doubles as a regression net. When they disagree, the test is red — and that red
> is the point: it's either a bug you just found, or a wrong assumption on your
> part. **Do not silently pin a suspicious behavior as "correct" just to get
> green.**

The PASS/FAIL of the test *is* the report. There is no separate "by the way I
noticed something" channel — if a behavior is wrong, encode that as a failing
assertion (or, if you're unsure, see "When expected and actual disagree" below).

## The core loop

Follow in order. Do not skip running the tests — an unrun safety net protects
nothing.

1. **Find the real, live behavior surface.** Identify every observable path through
   the code being refactored: public entry points and externally-visible side
   effects (responses returned, rows inserted, files written, messages sent). Read
   the actual implementation — never guess from a method name. Grep for callers to
   learn which paths are *live* (reachable from a public API/UI) versus *dead*
   (private, no caller). **Only test live paths.** Dead code can't be exercised, so
   a test around it protects nothing and just obstructs the cleanup you're about to
   do — surface it to the user as a deletion candidate instead.

2. **For each path, decide what CORRECT behavior is — then assert that.** This is
   the heart of the dual purpose. Don't reflexively assert "what it does today";
   assert "what it should do," using the feature's contract (the API shape callers
   depend on, validation rules, documented behavior, obvious domain correctness).
   In the overwhelmingly common case these coincide and you get a green regression
   net for free. Where they might not, you've turned the test into a bug detector.

3. **When expected and actual disagree, do NOT guess — confirm with the user.** A
   red test means one of two things: (a) a genuine bug in the current code, or (b)
   your assumption about correct behavior is wrong. You usually cannot tell which on
   your own. Stop and ask the user: "The code currently does X; I expected Y because
   Z — is the current behavior a bug to fix, or is my expectation wrong?" Then encode
   the resolution. **Never** quietly change the assertion to match buggy current
   behavior just to make the bar green; that destroys the verification value.

4. **Assert the highest-fidelity observable behavior, not internal state.** Compare
   the real output a consumer sees — for a file feature, read the bytes back and
   compare exactly (`assertArrayEquals` on content), not "a file exists"; for an
   API, assert the real response body and status. Output-level assertions survive
   internal renames during the refactor; internal-state assertions break even when
   behavior is identical, which defeats both purposes.

5. **Cover error and boundary paths, not just the happy path.** A refactor can
   change error handling, validation, empty/duplicate inputs, and not-found cases
   just as easily as the success case. A net that only covers the happy path lets
   half the regressions through. Decide the *correct* behavior for these too
   (e.g. an unknown id *should* return 404) and assert it.

6. **Write the tests, RUN them, and report the result honestly.** Use the project's
   real test command. Report green/red truthfully — if something is red, that's a
   finding (step 3), not something to paper over. Do not claim a safety net is in
   place when it hasn't been run.

7. **Label it.** Comment the test with: what feature/contract it locks, that it was
   written as a pre-refactor safety net, and that a post-refactor red means a
   behavior change. This tells future-you why the test exists and how to read a red.

## Critical gotchas

These quietly make a "safety net" not actually protective — they cause false greens
(net that doesn't catch real breaks) or false reds (flaky net the team learns to
ignore).

- **Side effects outside the test's rollback aren't cleaned up automatically.** If
  the framework rolls back the DB (e.g. `@Transactional` in Spring), that rollback
  does **not** undo files on disk, sent messages, or external calls. Clean those up
  explicitly in teardown, or runs leak state and you get false greens/reds. The
  reference example shows the disk-cleanup-in-teardown pattern.

- **Time / randomness / UUIDs / unordered queries make naive assertions flaky.** If
  output carries `now()`, a random id, or comes from a `SELECT` without `ORDER BY`,
  you can't assert the whole thing equals a fixed value. Assert the *stable* part
  (uploaded bytes survive; id matches the format `EX` + 14 digits + 4 hex) and look
  up records by a known key rather than by position. A flaky net is worse than none.

- **Test through the public API, not private methods.** Reach behavior the way a
  real consumer does. Private methods are implementation detail that will move or
  vanish in the refactor — a test bound to them goes red *because of the refactor
  itself*, which is exactly backwards. If behavior is only reachable through an
  uncalled private method, it's dead code (step 1).

- **Don't let the desire for green soften the assertion.** The temptation is to
  weaken an assertion until it passes. That produces a net that catches nothing.
  Keep the assertion at "correct behavior" and let a red be a red (step 3).

## Match the project's existing conventions

Before writing anything, read how tests are already written in this repo — an
out-of-style test is friction the team resents. Check: the test framework, runner
command, and base annotations; existing fixtures/helpers for setup (auth, users,
sample data — grep the test tree for a `support`/`fixtures`/`helpers` package) and
reuse them; how other tests handle teardown and isolation; where test config lives
(a dedicated test profile/DB, in-memory store, etc.). Mirror one or two existing
tests in the same module. The reference example is from a Spring Boot + MockMvc +
MyBatis project; treat it as an illustration of the *discipline* and translate it to
whatever stack you're in.

## Reference example

For a fully-worked, annotated example — the write→read round trip, the
disk-cleanup-in-teardown pattern, fixture reuse, boundary/error coverage, and the
safety-net comment — read `references/example-file-upload-test.md`. Read it when you
need a concrete template to adapt, especially for storage/file features or any
write+read pair.

## Output

Produce the test file(s) in the right location for the project's conventions, run
them, and report the result truthfully:

- **All green** → the safety net is in place; the feature behaves as expected; the
  user can refactor and re-run to detect regressions.
- **Something red** → don't bury it. Resolve per step 3 (confirm bug vs. wrong
  expectation with the user), and only then finalize.

A safety net's value is conditional on having been run; never report one as ready
without having seen the result.
