# benchprompts

Prompts and short tasks for comparing local models on identical work, on the same machine.

Agents helping to run or assess benchmarks: start with [AGENTS.md](AGENTS.md).

## Design rules
- **Self-contained**: each prompt includes everything the model needs. No follow-up questions.
- **Exact interface**: function/class names and signatures are fixed so a hidden test file can import `solution.py`.
- **Single output**: the model returns one file in one fenced code block, no prose required.
  (`preamble: none` prompts may also be answered with a bare, complete HTML document.)
- **Stdlib only**: the harness needs Python 3.10+; Python solutions use the standard library.
- **Objectively scorable**: pass/fail via tests (hidden from the model), not vibes.
- **Tiered difficulty**: easy (1), medium (2), hard (3) to separate small and large models.

## Prompt file layout
Each `prompts/NN_name.md` holds metadata lines and the text sent to the model. The runner prepends the shared
preamble for its language.

## Suggested scoring (per prompt)
- Tests passed / total (primary)
- Runs without syntax or import error (gate)
- Followed output format (1/0)
- Tokens, wall time, tokens/sec (record, from your local server)
- Run each prompt N>=3 times at fixed temperature (e.g. 0.2) and report mean and spread.

## Prompts
Each prompt file starts with metadata lines (stripped before sending): `<!-- lang: python|node|html|webgl -->`,
`<!-- tags: a,b -->`, `<!-- tier: 1-3 -->`, optionally `<!-- preamble: none -->` to send the text verbatim.
The preamble used is `preamble.<python|node|html>.md` by language.

| # | Name | Lang | Tier | Scoring |
|---|------|------|------|---------|
| 01 | interval_merge | python | 1 | unit tests |
| 02 | ttl_lru_cache | python | 2 | unit tests (fake clock) |
| 03 | expr_evaluator | python | 2 | unit tests |
| 04 | fix_the_bug | python | 2 | unit tests |
| 05 | token_bucket | python | 2 | unit tests (fake clock) |
| 06 | topo_sort | python | 2 | unit tests incl. 100k chain |
| 07 | async_pool | python | 3 | asyncio tests |
| 08 | strict_format | python | 1 | unit tests |
| 09 | falling_sand | html/canvas | 3 | static checks + manual look |
| 10 | webgl_plasma | webgl | 2 | static checks + manual look |
| 11 | webgl_cube | webgl | 3 | static checks + manual look |
| 12 | js_deep_clone_equal | node | 2 | node tests |
| 13 | py_ledger | python, 3 turns | 3 | unit tests per turn (cumulative) |
| 14 | voxel_pagoda | html | 3 | static checks + manual look |
| 15 | frigate | html (Three.js) | 3 | static checks + manual look |

Static checks for HTML/WebGL only prove required pieces are present; open `solution.html` from the
result folders to judge correctness visually.

## Short task suites
`suites/<category>.json` holds many short single-reply tasks per file, ported from
[aibench](https://github.com/flybfree/AIBenchmarking): code_generation (6, incl. SQL), reasoning (33),
summarization (3), long_context (5), creative_writing (8), tool_use (4), agents (3). The prompt files
above are category `coding`.

- Each task runs like a prompt file named after its id, sent verbatim (no preamble) with its own
  system message and temperature. `max_tokens` comes from the run config. No repair rounds.
- Scored from the reply text by `suite_checks.py`: `score` (0-1) is the weighted mean of the checks;
  `tests_passed/total` counts checks with full marks.
- `suites/reference/` holds a full-marks reply per task for `selftest.py` (for tool tasks, a scripted
  model that is played through the real tool loop).
- Tool tasks send tool definitions, so the server must support OpenAI-style `tools`. For agent tasks
  the runner executes the calls (canned tools in `suite_tools.py`) and asks again, up to the task's
  `max_turns`. Calls and results are saved to `t1/tools.json` and shown in the dashboard's **Tools** view.
- Select with `--tags reasoning,summarization` or `--prompts reason_expert,code_sql`; `--tags coding`
  runs only the prompt files. With no filter, everything runs.

### Creative writing
Eight tasks: four short ones and four longer stories (`cw_long_*`, 1,200-2,000 words: fair-play mystery,
two narrators, planted details that must pay off, four generations). Automated checks only cover length
and required names or objects, so they show grey as "static". Score the writing in the dashboard under
**Outputs -> Score**; each task's rubric is its `criteria` list in `suites/creative_writing.json`.

## Running
    cp endpoints.example.json endpoints.json   # edit: 1-2 OpenAI-compatible endpoints, on different machines
    python runner.py endpoints.json [--prompts 01,09] [--tags webgl,python] [--repeats 3]

Endpoints run concurrently (one request at a time per endpoint). Output in `results/<run_id>/`:
`run_meta.json` (settings, hardware, model/server info), `results.csv` (one row per run), and
`turns.csv` (one row per request: turn, repair round, compaction), and per-conversation folders
`<prompt>_rN/` with `t1/`, `t2/`... (`response.txt`, extracted `solution.*`), `compaction_N.txt`, `result.json`.

Prompts with `<!-- preamble: none -->` are sent verbatim (self-contained prompts). Tests: `tests/<prompt>/check.py <outdir>` prints
JSON `{"passed": n, "total": n}`; language-agnostic.

Prompt t/s in the dashboard and `report.py` only counts requests whose prompt is 2,000+ tokens (shorter ones
mostly measure start-up delay; `results.csv` keeps every value). The `lc_long_log` task (~20k generated tokens,
new first line each run so it isn't cached) is there to measure it.

`report.py` accepts one or more runs and prints one block per machine, comparing the models run on it.
Each block ends with the total time spent on every task (wall time and model-request time).
The runner saves that report as `report.txt` in the run folder, and `rescore.py` refreshes it.

Metrics: ttft_s, total_s, prompt_tps, decode_tps (server `timings` if available e.g. llama.cpp,
else client-derived; see tps_source), prompt/completion tokens, compactions.

## Validate the tests / summarize
    python selftest.py                       # every check must pass its tests/<p>/reference/ solution
    python report.py results/<run_id> [more runs] --by category   # or lang | tags | tier | prompt

## Multi-turn
- **Scripted turns**: separate turns in a prompt file with a line `<!-- turn -->`. Turn 1 gets the
  preamble; later turns are sent as written. Each turn is scored by `tests/<p>/check_t<N>.py`
  (falls back to `check.py`), so later checks can re-test earlier behavior (see `13_py_ledger`).
  `turn_scores` in results.csv looks like `7/7;15/15;21/21`.
- **Repair loop**: `--repair N` (or `"repair": N` in the config, or `<!-- repair: N -->` in a prompt)
  tells the model which checks failed (names only) and gives it up to N extra rounds per turn.
  Scores show as `3/8>8/8`; `turns_to_pass` is the number of requests until the final turn passed.
- **Compaction**: each endpoint has `context_tokens` (set it to the real context you loaded) and
  `compact_at` (default 0.8). If the next request would push past that, the model is asked to
  summarize the conversation (including the current code) and the conversation restarts from the
  summary. Counted in `compactions`, timed in `compaction_s`. `server_truncations` counts
  truncation flags reported by the server itself (llama.cpp).
- Cold-start metrics (`ttft_s`, `prompt_tps`) come from turn 1; `ttft_mean_s` averages all turns;
  `decode_tps` is token-weighted over every request in the conversation.
- To force compaction in short tasks, set a small `context_tokens` on one endpoint (it only
  changes when the client compacts, not the server's actual context).

## Dashboard
    python dashboard.py --open      # writes dashboard.html (self-contained) and opens it
    python dashboard.py --serve     # http://localhost:8765, re-reads results/ on every refresh
Models are only compared with other models on the same machine. A machine is identified by its graphics card
(`MACHINES` in `dashboard.py`: the RTX 5090 is Prism, the RTX 4090 is Area51), so every endpoint name used
on one machine falls in one group. Each machine gets its own
section, chart scale and totals, and the two output panes show results from one machine. Within a machine
the models are compared (split by reasoning effort or engine if one model was run with several);
**Compare by** can regroup by engine (from `engine: ...` in the hardware notes). Filter by run, endpoint,
model, engine, category or language; click a column header to sort.
**Results -> Time per task** lists the time spent on every task, as a total or an average per attempt.
Tabs: **Results** (one card per model, a category scorecard, and a table either by prompt with mean,
spread and min-max across repeats, or one line per result), **Charts** (any metric, grouped by category
or prompt), **Outputs** (two panes side by side: live sandboxed preview of HTML/WebGL output, code,
raw response, tool calls, per-check pass/fail, compaction summaries). Deep links: `dashboard.html#outputs`.
In category averages every prompt weighs the same however often it was repeated, and ± is the typical
standard deviation between repeats of one prompt.
Per-check detail (`check.json`) is saved by runs made after this feature was added.

## Manual scoring (09-11, 14, 15 and creative writing)
These tasks have `scoring: manual` set; their automated score is shown grey as "static" (presence
checks only). Score them yourself in the dashboard: **Outputs -> Score** tab, per turn, rubric items
marked 0 (fails) / 1 (partial) / 2 (good) plus notes. Rubrics live in `tests/<prompt>/rubric.json`
(edit freely; `tests/_default_rubric.json` is used for prompts without one). Totals appear in the
**Manual** column, on the model cards and as a chart metric.
Run `python dashboard.py --serve --open` so scores are saved to `scores.json` on disk; opening the plain
`dashboard.html` file keeps scores in the browser only (use "Export scores.json" to keep a copy).

## Behavioural check for 09 (headless Chrome)
`tests/09_falling_sand/check.py` also drives the page in headless Chrome (`behavior.py` + `harness.js`):
it selects Water, drag-paints a stream, steps exactly 600 animation frames (a deterministic
`requestAnimationFrame` clock is injected, so results don't depend on machine speed), then reads the
canvas pixels. `peakRatio` = tallest column / average column height of the settled mass: level water ~1.0,
a mound ~2. `water_seeks_level` needs <= 1.3 after 10 s; `sand_piles` needs >= 1.6. Thresholds were
calibrated on `tests/09_falling_sand/reference/solution.html`. Skipped silently if Chrome isn't installed.
Both checks go in the Checks tab; they inform, but the manual rubric stays the final score.

## Behavioural checks for the WebGL prompts (10, 11)
`tests/_webgl.py` runs the page in headless Chrome (software WebGL, no GPU needed) with one fake clock for
`requestAnimationFrame`, `performance.now` and `Date.now` (advanced by the harness, so results don't depend on
machine speed) and reads framebuffer pixels. Harnesses: `tests/10_webgl_plasma/harness.js`,
`tests/11_webgl_cube/harness.js`; helpers in `tests/webgl_common.js`.
- **10 plasma**: renders non-blank, animates, speed slider min freezes and max is faster, a mouse jump changes the
  image far more than one frame of time, three palettes give distinct colours, no page/GL errors.
- **11 cube**: cube visible (3-70% of the frame), auto-rotates, >=3 distinct face colours, dragging rotates more than
  the same time of auto-rotation, auto-rotation pauses after release and resumes after ~2 s, FPS label shows a
  number, no page/GL errors.
Measurements appear in the dashboard Checks tab. Reference pages (`tests/<p>/reference/solution.html`) pass every
check; deliberately broken copies fail exactly the matching checks. If Chrome is missing the behavioural part is
skipped. Rendering quality, lighting correctness and polish remain for your manual rubric.

`<!-- base: <prompt stem> -->` in a prompt file starts from another prompt's turns and adds its own.

## License

The [MITNC-1.0 (MIT + NO CLAUDE)](LICENSE) license (`LicenseRef-MITNC-1.0`) applies only to original copyrightable material that flybfree owns or has authority to license. Third-party material, public-domain material, existing third-party license terms, attribution notices, and previously granted rights remain unaffected.
