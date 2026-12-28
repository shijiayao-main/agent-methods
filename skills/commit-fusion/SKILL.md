---
name: commit-fusion
description: "Time-decayed git history fusion for single-branch personal repos: commits merge into coarser buckets as they age (day→week→month→quarter→year; newest untouched), splitting at author boundaries, tree-hash verified byte-identical, re-timestamped to bucket start 00:00. Invoke only via `/commit-fusion`; the model must not call it automatically. Use when the user asks to fuse, squash, decay-compress, or clean up commit history. Not for: multi-branch repos, repos with tags, or shared/team repos."
---

# Commit Fusion (time-decayed history compression)

Rewrites a single-branch repository's commit history so commits merge into progressively coarser time buckets as they age. Why: personal snapshot repos accumulate hundreds of noisy commits with no bisect value; decayed fusion keeps the log readable and the object store small, while tree-hash verification guarantees the content never changes by a byte — the rewrite only replaces commit objects, never trees.

Author boundaries are also preserved: commits by different authors never merge into one commit. That keeps fork-owned commits distinguishable from upstream commits so a later upstream sync can lift them cleanly.

**Language**: respond in the language the user writes in; synthesized commit messages follow the bucketed commits' own language.

## 1. Trigger and authority

- **Explicit trigger only**: run only when the user runs `/commit-fusion` or explicitly asks for time-decayed history fusion; the model must not call it automatically and may only recommend it to the user.
- A manual trigger is the authorization for the full sequence — history rewrite and force push. Do not re-ask for confirmation mid-run; do report the plan and the recovery command.
- If the triggering message asks to see the plan first (dry run / 先看方案), present the fusion plan and stop before rewriting.

## 2. Preflight (check every item; refuse on any failure)

1. The working directory is a git repository; otherwise stop.
2. The working tree is clean of staged/unstaged changes (`git status --porcelain` shows only untracked `??` entries at most); otherwise stop — never fuse dirty state.
3. **Single-branch policy**: exactly one local branch, and the remote holds no branches beyond the current one's upstream. Multi-branch is out of scope by policy — a rewrite orphans sibling branches. Refuse and say so.
4. No tags exist (`git tag` empty). Tags would dangle after the rewrite; refuse and tell the user to retag first.
5. `git fetch` first; if the local branch is behind its upstream, stop. If no remote is configured, the push step is skipped.

If every rebuilt segment computed in §3 turns out to hold a single commit, report "nothing to fuse" and stop — no rewrite, no push. (Re-running the skill periodically is the intended pattern: buckets that were fine last time naturally become mergeable as they age.)

## 3. Decay tiers and author boundaries

Age = now minus each commit's **committer date**, in days. Each commit maps to one time bucket; commits merge only with **consecutive** commits sharing the same bucket key **and the same author identity** (history is a line — never reorder, never cherry-pick across buckets):

| Commit age | Fusion granularity | Bucket key | Rebuilt timestamp |
|---|---|---|---|
| < 1 day | none (kept as-is) | — | that day 00:00 (only if re-parented) |
| 1 day – < 1 week | per-day | `YYYY-MM-DD` (commit's calendar day) | that day 00:00 |
| 1 week – < 1 month | per-week | ISO week `YYYY-Www` | the week's Monday 00:00 |
| 1 month – < 1 quarter | per-month | `YYYY-MM` | the month's 1st 00:00 |
| 1 quarter – < 1 year | per-quarter | `YYYY-Qn` | the quarter's 1st 00:00 |
| ≥ 1 year | per-year | `YYYY` | Jan 1 00:00 |

Why tiers: near history keeps debugging value; old history is archaeological — one summary commit per period carries the same information at a fraction of the objects. The table is deliberate policy from the repo owner, not a suggestion; do not coarsen or refine tiers on your own judgment.

### Author segmentation

Time buckets stay exactly as above; the author condition is added as a second split boundary inside each bucket.

- Author identity is the normalized author email (`%ae`, trimmed and lowercased). A display-name change by the same email does not split a segment.
- Merge only consecutive commits that share both the time bucket key and the author identity. Any author change starts a new segment even inside the same bucket: A → B → A in one bucket becomes three segments in original order.
- A segment inherits its time bucket's rebuilt timestamp and uses the tree of its last original commit. Its author name/email come from that same last commit.
- Verify every segment's tree (`NEW_SHA^{tree}` equals the segment tip tree), not just the bucket tip.
- Single-commit segments reuse the original message verbatim; only multi-commit same-author segments are synthesized, using themes from that segment's commits alone.

Compute the inventory with `git log --format="%H|%cI|%s|%ae"`; derive bucket keys from each commit date (`date -d` with `+%Y-%m-%d`, ISO `+%G-W%V`, `+%Y-%m`, quarter from month, `+%Y`) and ages from epoch-second math. Split consecutive inventory entries whenever the bucket key or normalized author email changes.

## 4. Fusion protocol

1. **Snapshot**: `OLD_HEAD=$(git rev-parse HEAD)`. The recovery command goes in the final report; old shas stay reachable via reflog.
2. **Plan**: one line per rebuilt segment — bucket key, author identity, commit range, count, action (keep / fuse). Include it in the report (or show it and stop, if asked). A multi-author bucket appears as multiple segment lines.
3. **Rebuild** oldest bucket → newest and left to right within each bucket, using plumbing only (never interactive rebase). For each segment, let `$TIP` be its newest original commit and `$PARENT` the previous rebuilt segment (omit `-p` only for the segment containing the root commit):
   ```bash
   git log -1 --format=%B "$TIP" > /tmp/fusion-msg.txt   # single-commit segment: original message verbatim
   # multi-commit same-author segment: write the synthesized message (§5) to /tmp/fusion-msg.txt instead
   BUCKET_TS="$(date -d '<bucket-start date> 00:00:00' --iso-8601=seconds)"   # per §3 table, e.g. 2026-12-14T00:00:00+08:00
   AN=$(git log -1 --format=%an "$TIP"); AE=$(git log -1 --format=%ae "$TIP")
   NEW_SHA=$(GIT_AUTHOR_NAME="$AN" GIT_AUTHOR_EMAIL="$AE" \
     GIT_AUTHOR_DATE="$BUCKET_TS" GIT_COMMITTER_DATE="$BUCKET_TS" \
     git commit-tree "$TIP^{tree}" -p "$PARENT" -F /tmp/fusion-msg.txt)
   ```
   Reusing `$TIP`'s tree object verbatim is what makes the rewrite content-safe. Every rebuilt commit is re-timestamped to its **bucket's start at 00:00** — a month bucket dated `2026-12` becomes 2026-12-01 00:00, a day bucket for `2026-03-22` becomes 2026-03-22 00:00: original commit times leak the user's working habits (late-night runs, activity rhythms), so the rewrite normalizes them to period-aligned midnight — privacy is preserved while the log still shows the real decay structure, each fused commit sitting at the start of the period it aggregates.
4. **Verify (mandatory, before any reset or push)**:
   - Per rebuilt segment: `git rev-parse "$NEW_SHA^{tree}"` equals `git rev-parse "$TIP^{tree}"`.
   - Head: `git rev-parse "$NEW_HEAD^{tree}"` equals `git rev-parse "$OLD_HEAD^{tree}"` — byte-identical content.
   - Any mismatch → `git reset --hard "$OLD_HEAD"`, report the failure, stop. Never push an unverified chain.
5. **Switch and push**: `git reset --hard "$NEW_HEAD"` (content identical, so this only moves the pointer), then `git push --force-with-lease`. If the lease fails because the remote moved, stop and report — never bare-`--force` past a moved remote without the user's word.

## 5. Segment message synthesis (multi-commit same-author segments)

- One line in the segment's commits' own language, e.g. `chore: fused 2026-12-22 increments — <theme list>` / `chore: 聚合 2026-12-22 增量——<主题列表>`.
- Themes come only from the segment's commits' subjects, grouped and deduplicated; keep it within ~120 characters.
- If the segment tip's message already aggregates the same range (starts with `fused` / `聚合`), reuse it — re-fusion is idempotent.
- Single-commit segments reuse the original message verbatim.

## 6. Report (mandatory)

- Before → after commit count; one line per rebuilt segment (bucket key, author identity, range, count, action), including author-split segments; verification results (all segment trees equal); push result or skip reason.
- Always include the recovery command: `git reset --hard <OLD_HEAD>`.

## 7. Boundaries (never)

- Never reorder commits; never merge across author boundaries; never touch trees; never preserve original timestamps in rebuilt commits (all get their bucket's start at 00:00 — privacy); never fuse a multi-branch or tagged repo; never fuse dirty state; never push an unverified chain; never auto-trigger.
