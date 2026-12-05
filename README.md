# NakshaBench

NakshaBench generates fictional village cadastral maps and visual questions with exact, geometry-derived answers.<br>
An independent verifier and pixel-level quality gates check every accepted question.<br>
The evaluation measures where multimodal models struggle with map literacy, Devanagari numerals, and rotated north.

Built for the Innodata AI Hackathon 2026, Challenge 02, Visual Task Factory.

## Why cadastral maps

A scanned village map may be the visual index to a land record in India. Locating plot numbers, following road frontage, and interpreting a north arrow are everyday map-reading tasks that digitisation systems need to handle. NakshaBench isolates those tasks with known answers and controlled scan variation. It uses fictional maps and carries no ownership or legal claim.

## Quickstart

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

For live evaluation, add exact model IDs under `models` in [config/default.yaml](config/default.yaml) and set the matching provider keys in your process environment. The supported variable names appear in [.env.example](.env.example). Run `nakshabench all --models all`. The pipeline selects configured, keyed models, uses one selected model for the blind baseline, and falls back to offline adapters when no provider is configured. Set `blind_model` to the same Gemini model for the question-only run. Use `nakshabench evaluate --models live` to run only configured live models and the explicit blind model. The command records unavailable inputs in the results directory. Each real model shares its call cap across retries and both modes within the same result directory.

## CLI

| Command | Purpose |
| --- | --- |
| `nakshabench generate --seed 20261206 --out "data"` | Generate maps, scene JSON, rendered evidence, tasks, and the manifest. |
| `nakshabench validate --out "data" --repeat` | Check the ledger and independently reproduce the manifest. |
| `nakshabench evaluate --models all --tasks "data/tasks.jsonl"` | Run all available models or use `--models mock` for offline adapters. |
| `nakshabench baselines` | Calculate analytical chance, score the random and majority references, and run an available blind model. |
| `nakshabench audit --n 30` | Build `reports/human_audit.html` with embedded maps. |
| `nakshabench audit-score "nakshabench-audit-answers.json"` | Save scored human answers to `validation/human_audit.json`. |
| `nakshabench report` | Rebuild the HTML report and Markdown summary from recorded results. |
| `nakshabench all --models mock` | Run offline generation, repeat validation, evaluation, baselines, audit preparation, and reporting. |

## Headline results

<!-- results:start -->
| Model or baseline | Accuracy (95% Wilson CI) | Best family | Worst family | Ignored north |
| --- | --- | --- | --- | --- |
| Oracle (offline key check) | 100.0% (98.0% to 100.0%) | All tied (100.0%) | All tied (100.0%) | 0/30 (0.0%) |
| Random (offline draw) | 18.2% (13.4% to 24.3%) | area_compare (44.0%) | label_symbol (0.0%) | 2/30 (6.7%) |
| Family majority (in-sample) | 20.8% (15.7% to 27.1%) | road_access (50.0%) | label_symbol (3.8%) | 0/30 (0.0%) |
| Random (analytical) | 20.6% expected |  |  |  |
| Blind (question only) | Pending |  |  |  |
| Human audit | Pending |  |  |  |

These rows come from the latest recorded benchmark report.
<!-- results:end -->

## Repository map

| Location | Contents |
| --- | --- |
| `nakshabench/generate/`, `render/`, `tasks/` | Scene construction, scan simulation, task families, and sampling. |
| `nakshabench/verifier/`, `qa/` | Independent geometry and render, leakage, and deduplication checks. |
| `nakshabench/evaluate/`, `audit/`, `report/` | Providers, baselines, human audit, and portable findings. |
| `data/`, `validation/` | Frozen benchmark, SHA-256 manifest, rejection ledger, and validation results. |
| `results/`, `reports/` | Offline evaluation traces and benchmark report. |
| [samples/](samples/README.md) | Ten maps, their questions, and recorded answers. |
| [docs/](docs/TECHNICAL.md) | Technical summary, validation evidence, judging rubric, and demo script. |

The code and synthetic dataset are released under the [MIT License](LICENSE). The bundled Noto fonts carry their own [SIL Open Font Licenses](fonts/LICENSES).
