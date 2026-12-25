# Agent guide

How to help run and assess benchmarks in this repo. [README.md](README.md) is the reference for prompt
format, metrics, the dashboard and the checks; this file covers how to work here.

## What is being measured
**Models are compared with other models on the same machine, never one machine against another.**
There are several machines to cover different hardware capability. They run side by side only to save time.

| Machine | Graphics card | `hardware` in a config |
|---|---|---|
| Prism | RTX 5090 | `"gpu": "RTX 5090", "vram_gb": 32` |
| Area51 | RTX 4090 | `"gpu": "RTX 4090", "vram_gb": 24` |

- An endpoint `name` is only a label. Several names are used for Prism (e.g. `Glimmer`, `Studio`,
  `Prism-NemoChonk`). `dashboard.py` and `report.py` group by the `gpu` string (`MACHINES` in
  `dashboard.py`), so write it exactly as above, with VRAM in `vram_gb`.
- Do not rank machines, compute deltas between them, or average across them.
- When you report results, include the total time for each task. `report.py` prints it.

## Before a run
1. **Ask which models to test and confirm they are loaded.** The model servers are started by the user,
   outside this repo. `GET <base_url>/models` shows what a server is serving.
2. **Make a config with one or two endpoints.** `runner.py` rejects more. Local configs
   (`endpoints*.json`) are git-ignored because they are machine specific, so a fresh clone only has
   `endpoints.example.json`. A local file may hold more than two entries as a catalog: copy the ones you
   need into a new file, and leave the user's files as they are unless asked to edit them.
3. **Never put two endpoints for the same machine in one config, and don't start a second run against a
   busy machine.** Endpoints run in parallel, so shared hardware spoils the timings. One Prism endpoint plus
   one Area51 endpoint is the normal pairing.
4. **Set each entry to match the server:** `model`, `context_tokens` (the context actually loaded),
   `extra_body.reasoning_effort`, and `hardware.notes` (include `engine: <name>` so engines can be told apart).
5. **Keep settings equal between the runs you intend to compare:** `temperature`, `max_tokens`, `repeats`,
   `repair`, `reasoning_effort`, and the prompts. Ask before changing any of them.

## Running
    python selftest.py                                   # the checks must pass before results mean anything
    python runner.py <config>.json --prompts 01 --repeats 1     # quick smoke test
    python runner.py <config>.json                       # everything
    python runner.py <config>.json --tags coding         # prompt files only
    python runner.py <config>.json --tags reasoning,summarization
    python runner.py <config>.json --prompts 09,code_sql  # by name prefix

- Python 3.10+, standard library only. Node is needed for `12_js_deep_clone_equal`; Chrome for the
  behaviour checks on 09-11.
- A full run can take well over an hour with a slow model. Start it in the background and watch the output:
  one line per finished conversation. The `all tasks` line of an earlier `report.txt` gives a rough idea.
- `ok=False` means the request or run failed (the line ends with the error). A low `tests=` count is a
  model result, not a harness failure. If several tasks fail in a row with connection errors, stop and tell
  the user.
- There is no resume. A stopped run keeps its finished rows; rerun the missing prompts with `--prompts`
  (this creates a new run folder). A stopped run has no `report.txt`; make it with `report.py`.
- **The checks execute model-written code** on the machine running the benchmark (Python tests import
  `solution.py`), without a sandbox.

## After a run
| Command | Use |
|---|---|
| `python report.py results/<run> [more runs] --by category` | text summary, one block per machine; also `--by prompt`, `lang`, `tags`, `tier` |
| `python dashboard.py --serve --open` | browse outputs and score by hand |
| `python rescore.py results/<run>` | re-run checks after changing them, without calling a model |
| `python patch_hardware.py results/<run> <config>.json` | correct wrong `hardware` fields in a finished run |

- Name the run folders you pass to `rescore.py`. With no argument it rewrites the scores of every run.
- Each run folder holds `results.csv` (one row per conversation), `turns.csv` (one per request),
  `run_meta.json`, `report.txt` and `<endpoint>/<prompt>_r<N>/t<turn>/` with `response.txt`, `solution.*`
  and `check.json`. `results/` is git-ignored: it is the only copy, so don't delete or hand-edit it.
- To see why a score is low, read `check.json` for the failed checks, then `solution.*` or `response.txt`.
  Before blaming the model, make sure the check is fair: a correct answer in an unexpected form is a bug in
  the check. Fix the check, add a case to `selftest.py` if it is in `suite_checks.py`, then rescore.
  A `finish_reason` of `length` means the reply was cut off at `max_tokens`.

## Assessing results fairly
- Compare only like with like: same machine, same prompts, same settings. `run_meta.json` records
  `prompt_hashes`; a changed hash means the prompt changed and the two results are not comparable. The
  dashboard does not check this for you.
- Check coverage. Runs often include different prompts or repeat counts, which `report.py` marks with `*`.
- One repeat is an anecdote. Say how many there were; 3 or more gives a usable spread.
- Automated scores for manually scored tasks (09, 10, 11, 14, 15 and the creative writing suite) are presence
  checks only. Do not present them as quality. Manual scores live in `scores.json` and are the user's
  judgement: don't enter or change them unless asked.
- Prompt t/s counts only requests of 2,000+ tokens.

## Changing the benchmark
- New prompt: `prompts/NN_name.md` with metadata lines (see README), `tests/NN_name/check.py`, a
  `reference/` solution where the checks can be automated, `rubric.json` if scored by hand, and a row in the
  README table. New short task: an entry in `suites/<category>.json` plus its reply in `suites/reference/`.
- Run `python selftest.py` after any change to tests, suites or the runner.
- Editing an existing prompt breaks comparison with earlier runs, so ask first.
- Other files in `prompts/` (not `*.md`) are not benchmark prompts.
- Commit and push only when asked. Keep server addresses and keys out of tracked files.
