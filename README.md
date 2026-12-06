# NakshaBench

NakshaBench generates fictional village cadastral maps and visual questions with exact, geometry-derived answers.
An independent verifier and pixel-level quality gates check every accepted question.
The evaluation measures where multimodal models struggle with map literacy, Devanagari numerals, and rotated north.

Built for the Innodata AI Hackathon 2026, Challenge 02, Visual Task Factory.

## Headline results

<!-- results:start -->
| Model or baseline | Accuracy (95% Wilson CI) | Best family | Worst family | Ignored north | Devanagari minus Latin (95% CI) |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | 74.0% (67.3% to 79.7%) | block_count (96.0%) | direction (52.5%) | 6/30 (20.0%) | -40.1 pp (-50.6 to -28.4 pp) |
| claude-sonnet-5-5 | 94.3% (90.0% to 96.8%) | area_compare, label_symbol, road_access (100.0%) | direction (87.5%) | 1/30 (3.3%) | -3.2 pp (-10.7 to +3.8 pp) |
| claude-opus-5-5 | 95.3% (91.3% to 97.5%) | area_compare (100.0%) | direction (90.0%) | 0/30 (0.0%) | -7.4 pp (-14.8 to -1.2 pp) |
| Blind (best guess) - claude-haiku-5-5 | 25.0% (19.4% to 31.6%) | area_compare (52.0%) | direction, label_symbol (0.0%) | 1/30 (3.3%) | -12.0 pp (-23.8 to +0.3 pp) |
| Blind (refusals allowed) - claude-haiku-5-5 | 9.9% (6.4% to 14.9%) | road_access (26.9%) | adjacency_count, block_count, direction, label_symbol (0.0%) | 0/30 (0.0%) | +9.6 pp (+1.0 to +18.6 pp) |
| Oracle (offline key check) | 100.0% (98.0% to 100.0%) | All tied (100.0%) | All tied (100.0%) | 0/30 (0.0%) | +0.0 pp (-3.9 to +3.8 pp) |
| Random (offline draw) | 18.2% (13.4% to 24.3%) | area_compare (44.0%) | label_symbol (0.0%) | 2/30 (6.7%) | -4.8 pp (-15.7 to +6.2 pp) |
| Family majority (in-sample) | 38.1% (30.1% to 46.8%) [126/192 applicable] | road_access (50.0%) | block_count (20.0%) | n/a [0/30 scored] | +4.4 pp (-12.3 to +20.8 pp) |
| Effective analytical chance | 23.8% expected |  |  |  |  |
| Human audit | 80.0% (62.7% to 90.5%) |  |  |  |  |

These rows come from the latest recorded benchmark report.
<!-- results:end -->

## Run it in Docker (recommended)

The image runs as a non-root user and does not contain an API key. The default command is the offline selftest. It needs no network and no key.

```powershell
Set-Location -LiteralPath "E:\Webneco Apps\nakshabench"
docker build -t nakshabench .
docker run --rm --network none nakshabench
```

![Recording of docker run --rm --network none nakshabench ending in PASS selftest | 0 API calls](docs/media/docker-run.gif)

Unedited recording of `docker run --rm --network none nakshabench` on Linux (Docker 26.1.5), played at 2x speed. The run takes about 90 seconds and ends with `PASS selftest | 0 API calls`. Full-speed terminal cast: [`docker-run.cast`](docs/media/docker-run.cast) (play with `asciinema play`). Video: [`docker-run.mp4`](docs/media/docker-run.mp4).

Optional live evaluation reads `ANTHROPIC_API_KEY` from the host environment. The value is not written into the command:

```powershell
docker run --rm -e ANTHROPIC_API_KEY nakshabench evaluate --models live
```

Write generated files to a host folder. Quote paths that contain spaces.

PowerShell:

```powershell
docker run --rm -v "E:\Webneco Apps\nakshabench\output:/output" nakshabench generate --out "/output"
```

bash:

```bash
docker run --rm -v "$PWD/output:/output" nakshabench generate --out "/output"
```

On Apple Silicon, add `--platform linux/amd64` to `docker build` and `docker run`.

## Run it locally

The pinned dependencies support Python 3.11 through 3.13. The commands below use Python 3.12, which ran the full suite on Linux.

**Windows PowerShell**

Run `py -0p` to list installed interpreters. If Python 3.12 is missing, install it with `winget install --id Python.Python.3.12 --exact --architecture x64`. The Windows setup uses a separate environment named `.venv312`.

```powershell
Set-Location -LiteralPath "E:\Webneco Apps\nakshabench"
py -3.12 -m venv ".venv312"
if ($LASTEXITCODE -ne 0) { throw "Python 3.12 is required." }
& ".\.venv312\Scripts\python.exe" -m pip install --only-binary=:all: -r "requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "Wheel installation failed." }
& ".\.venv312\Scripts\python.exe" -m pip install --no-deps -e "."
if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }
& ".\.venv312\Scripts\nakshabench.exe" all --models mock
& ".\.venv312\Scripts\python.exe" -m pytest -q
```

The equivalent setup script is `& ".\scripts\run_all.ps1" --models mock`.

**macOS and Linux**

```bash
cd "/path/to/nakshabench"
python3.12 -m venv ".venv"
"./.venv/bin/python" -m pip install --only-binary=:all: -r "requirements.txt"
"./.venv/bin/python" -m pip install --no-deps -e "."
"./.venv/bin/nakshabench" all --models mock
"./.venv/bin/python" -m pytest -q
```

The equivalent setup script is `bash "./scripts/run_all.sh" --models mock`. Open [report.html](reports/report.html) in a browser after the run.

The live benchmark uses the Anthropic models in [config/default.yaml](config/default.yaml) and reads `ANTHROPIC_API_KEY` from the process environment. Run `nakshabench evaluate --models live --smoke` to print five parsed answers per model before running `nakshabench evaluate --models live` against the frozen dataset. The full run reuses successful smoke replies and evaluates the vision models in configuration order, then runs the question-only prompt that allows refusals. These calls and their retries share the 400-call cap per model. Run `nakshabench baselines --best-guess` for the question-only prompt that requires a guess, with its own 220-call cap including retries. `nakshabench report` rebuilds the report from the recorded results.

## Where to read next

- [Technical explanation](docs/TECHNICAL.md)
- [Validation evidence](docs/VALIDATION.md)
- [Benchmark report](reports/report.html)
- [Mutation report](validation/mutation_report.json)

## Why cadastral maps

A scanned village map may be the visual index to a land record in India. Locating plot numbers, following road frontage, and interpreting a north arrow are everyday map-reading tasks that digitisation systems need to handle. NakshaBench isolates those tasks with known answers and controlled scan variation. It uses fictional maps and carries no ownership or legal claim.

## CLI

| Command | Purpose |
| --- | --- |
| `nakshabench selftest` | Offline judge check: regenerate, hash, verify, mutate, mock-evaluate, rebuild the report, and run pytest. |
| `nakshabench mutate` | Corrupt accepted tasks and checker code, then write `validation/mutation_report.json`. |
| `nakshabench generate --seed 20261206 --out "data"` | Generate maps, scene JSON, rendered evidence, tasks, and the manifest. |
| `nakshabench validate --out "data" --repeat` | Check the ledger and repeat the Linux byte-level SHA-256 comparison. |
| `nakshabench validate --out "data" --cross-platform` | Regenerate and compare task IDs, answers, decoded pixels, and metadata rounded to six decimals. |
| `nakshabench evaluate --models all --tasks "data/tasks.jsonl"` | Run all available models or use `--models mock` for offline adapters. |
| `nakshabench baselines --best-guess` | Score the reference baselines and run the question-only best-guess prompt under its own call cap. |
| `nakshabench audit --n 30` | Build `reports/human_audit.html` with embedded maps. |
| `nakshabench audit-score "nakshabench-audit-answers.json"` | Save scored human answers to `validation/human_audit.json`. |
| `nakshabench report` | Rebuild the HTML report and Markdown summary from recorded results. |
| `nakshabench all --models mock` | Run offline generation, repeat validation, evaluation, baselines, audit preparation, and reporting. |

The frozen dataset was byte-identical on repeat generation on Linux. Windows reproduced the task IDs, answers, and decoded pixels. The Windows check also compares metadata rounded to six decimal places.

## Answer priors by family

<!-- answer-priors:start -->
| Family | Analytical chance | Majority (in-sample) | Best-guess blind |
| --- | --- | --- | --- |
| label_symbol | 4.7% | Not applicable* | 0/26 (0.0%) |
| adjacency_count | 11.1% | 11/25 (44.0%) | 11/25 (44.0%) |
| area_compare | 50.0% | 12/25 (48.0%) | 13/25 (52.0%) |
| road_access | 50.0% | 13/26 (50.0%) | 13/26 (50.0%) |
| scale_length | 50.0% (middle-rank pick) | 7/25 (28.0%) | 9/25 (36.0%) |
| direction | 4.7% | Not applicable* | 0/40 (0.0%) |
| block_count | 7.7% | 5/25 (20.0%) | 2/25 (8.0%) |

The majority baseline chooses the first-listed plot for area comparison and uses the in-sample mode for families with non-plot-ID answers. * Not applicable for symbol label and direction because plot IDs are local to each map.

The correct scale length always occupies one of the two middle numerical ranks. Choosing uniformly between them gives a 50% effective guessing floor for scale length.

See the [full answer distributions and scale ranks](docs/VALIDATION.md#answer-prior-audit).
<!-- answer-priors:end -->

## Repository map

| Location | Contents |
| --- | --- |
| `nakshabench/generate/`, `render/`, `tasks/` | Scene construction, scan simulation, task families, and sampling. |
| `nakshabench/verifier/`, `qa/` | Independent geometry and render, leakage, and deduplication checks. |
| `nakshabench/evaluate/`, `audit/`, `report/` | Providers, baselines, human audit, and portable findings. |
| `data/`, `validation/` | Frozen benchmark, SHA-256 manifest, rejection ledger, and validation results. |
| `results/`, `reports/` | Live and offline evaluation traces and benchmark report. |
| [samples/](samples/README.md) | Ten maps, their questions, and recorded answers. |
| [docs/](docs/TECHNICAL.md) | Technical summary, validation evidence, judging rubric, and demo script. |

The code and synthetic dataset are released under the [MIT License](LICENSE). The bundled Noto fonts carry their own [SIL Open Font Licenses](fonts/LICENSES).
