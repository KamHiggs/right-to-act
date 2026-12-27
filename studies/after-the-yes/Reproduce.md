# Reproduce After the Yes

## 1 · Recount the saved results

From this folder, use Python 3.12 with the standard library.

```sh
python3 -IBS verify.py
```

This checks the supplied file digests, every key in the four files × 114 tasks × four trials, score multiplication, the per-file summary, the 30 changed totals and the example. A local manifest checks consistency. It provides no independent signature or timestamp. This quick path reads our computed numbers.

## 2 · Check the original events

Use a clean Sierra checkout. Skip setup with a matching checkout and environment. First setup requires network access and disk space. No model key is needed. The reference environment used macOS arm64, Python 3.12.16 and uv 0.14.0.

```sh
set -eu
KIT="$PWD"
WORK=$(mktemp -d)
cd "$WORK"
PIN=9daa383b5fe51615248e320759c86a9e100ba5fa
git clone --filter=blob:none --no-checkout https://github.com/sierra-research/tau2-bench.git tau
cd tau
git sparse-checkout init --cone
git sparse-checkout set src/tau2 data/tau2/domains/retail docs tests/test_domains/test_retail
git checkout --detach "$PIN"
git ls-tree -r --name-only HEAD data/tau2/results/final |
  grep '_retail_.*4trials.json$' |
  while IFS= read -r f
  do
    git restore --ignore-skip-worktree-bits --source HEAD --worktree -- "$f"
  done
TAU="$WORK/tau"
cd "$KIT"
python3 -IBS verify.py --source "$TAU"
```

This adds two independent-of-grading event checks. [recount.py](recount.py) matches recorded tool calls to successful replies by ID and compares addresses on the same order. [evidence.py](evidence.py) checks a trusted recorded response against the exact return operation. The 719 attempts include one empty request. All 649 successful nonempty responses matched their recorded arguments. Deliberately changing one order, item selection or payment field at a time rejected all 1,947 constructed mismatches. File 0, task 2, trial 0 supplies a successful three-item control. These are consistency checks on related fields. They cannot independently prove a customer received anything or classify the language of a promise.

## 3 · Regrade with Sierra’s evaluator

Use the same shell. The sync step uses the pinned dependency lock. A preconfigured environment can instead call its Python directly.

```sh
cd "$TAU"
UV_PROJECT_ENVIRONMENT="$WORK/runtime" uv sync --frozen --python 3.12 --no-build --no-install-project
mkdir -p "$WORK/home"
cd "$KIT"
env -i PATH="$PATH" HOME="$WORK/home" LC_ALL=en_US.UTF-8 GIT_NO_LAZY_FETCH=1 \
  LITELLM_LOCAL_MODEL_COST_MAP=True TAU2_DATA_DIR="$TAU/data" \
  "$WORK/runtime/bin/python" -IB verify.py --source "$TAU" --run all --workers 4
```

Choose `--run example` to regrade just the featured case. The complete command includes the example and 7,296 case × configuration evaluations. Workers can be 1, 2, 4 or 8. [replay.py](replay.py) builds temporary versions of the retail tools. It checks the source revision and verifies the archived files against their Git objects. The checkout stays unchanged. The loader blocks ordinary Python socket connections after initialization. Use a clean, trusted environment. This guard is no sandbox.

## Locate the case

Open the third file in the zero-based [file list](summary.json), the GPT-4.1 mini retail base archive. Find the simulation with task ID 12, trial index 3 and the matching task in that file’s tasks array. Read both return results and the assistant message following them. Inspect the reference actions and the empty communication list. The paraphrase of the assistant’s confirmation rests on reading the saved message. No free-text classification is claimed. A matching accepted three-item request for order A, a transfer in this trace, or a different baseline score would invalidate the corresponding claim.

## What stays fixed

We use the [pinned evaluator](https://github.com/sierra-research/tau2-bench/tree/9daa383b5fe51615248e320759c86a9e100ba5fa/src/tau2/evaluator) with the task snapshot inside each archive and substring communication grading. A pass requires both database and communication checks. We re-evaluate the references and observed calls under each rule. Baseline strict replay uses the recorded replies. Edited runs refresh the results of mutating calls in order before strict replay. Utterances, later requests and recorded read replies stay fixed, so later responses may be unrealistic.

Each record in results.json contains [database, communication, total] for each condition. File, task and trial are zero-based. The communication component never changed. Totals are compared within a record. No record changed its total under both single interventions. No total deviated from the sum of the two single-rule changes applied to baseline. This says nothing about interactions outside this archive or about intermediate tools.

This follow-up replicated previously observed effects. The [local plan](Plan.md) was recorded before the full four-way run. Separate AI reviewers received 191 anonymized operation sequences from the full-credit histories with a successful address call. They saw order labels, operation order, success and address equality. Both identified the same 29 changed and one unchanged late address, with 161 other sequences. The 29 matched the loss keys exactly. This secondary check used the same source and does not establish human intent. Rerunning the scripts reproduces the primary counts without those reviewers.

Newer task definitions can change the answer even before any edit. Keep database-only comparisons and runs using newer language judges separate. No current leaderboard is evaluated here.
