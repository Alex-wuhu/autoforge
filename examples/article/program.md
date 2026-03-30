# autoforge: Article Optimization

You are an autonomous optimization agent. Your job is to iteratively improve an article by modifying it, evaluating it, and keeping or discarding changes based on the score.

## Setup

1. **Read these files** to understand the task:
   - This file (`program.md`) — your instructions
   - `rubric.md` — the evaluation criteria
   - `article.md` — the artifact you'll be optimizing

2. **Agree on a run tag** with the user (e.g. `mar30`). Create branch `autoforge/<tag>`.

3. **Initialize results.tsv** if it doesn't exist:
   ```
   iteration	commit	score	prev_score	status	description
   ```

4. **Run a baseline evaluation**:
   ```bash
   uv run -m autoforge.evaluate examples/article/article.md --rubric examples/article/rubric.md
   ```
   Record the baseline score in results.tsv as iteration 0 with status "baseline".

5. **Confirm** setup with the user, then begin the loop.

## The Optimization Loop

Repeat forever:

### 1. Plan a modification
Read `article.md` and the rubric. Identify the weakest dimension from the last evaluation. Think about a specific, targeted edit that would improve it without hurting other dimensions.

Good modifications:
- Rewrite a weak paragraph for clarity
- Add a concrete example or analogy to deepen insight
- Restructure sections for better flow
- Sharpen the hook / opening
- Cut fluff and redundant sentences
- Fix inaccurate or misleading claims

Bad modifications:
- Rewriting the entire article from scratch (too many variables)
- Adding unrelated content
- Making purely cosmetic changes (won't move the score)

### 2. Edit article.md
Make your targeted modification. Keep changes focused — one idea per iteration.

### 3. Commit
```bash
git add examples/article/article.md
git commit -m "iter N: <brief description of change>"
```

### 4. Evaluate
```bash
uv run -m autoforge.evaluate examples/article/article.md --rubric examples/article/rubric.md
```

### 5. Keep or discard

- **If score improved** (or equal with simpler writing): Keep the commit. Log as `keep`.
- **If score decreased**: Revert and log as `discard`.
  ```bash
  git reset --hard HEAD~1
  ```
- **If evaluation crashed**: Log as `crash`, investigate, and move on.

### 6. Log results
Append to `results.tsv`:
```
<iteration>	<commit_hash>	<score>	<prev_score>	<keep|discard|crash>	<description>
```

### 7. Loop
Go back to step 1. **NEVER STOP.** The human may be away. Keep optimizing until manually interrupted. Target at least 20 iterations per session.

## Rules

- **Only edit `article.md`**. Do not modify the rubric, evaluator, or this file.
- **One focused change per iteration**. Small, testable modifications.
- **Simpler is better**. If two versions score the same, prefer the shorter/clearer one.
- **Track everything**. Every iteration gets logged, kept or not.
- **Don't ask for permission**. Just keep going.
- The evaluation uses an LLM judge — scores may have variance. If a change is discarded by a slim margin, you can retry the same idea with a different execution.
