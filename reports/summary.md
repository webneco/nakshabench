# NakshaBench benchmark results

192 accepted tasks across 36 maps. 192/192 accepted answers verified independently.

Live image-model and question-only results are pending. The oracle reads the checked key, and random draws uniformly from the defined answer support.

| Model or baseline | Accuracy (95% Wilson CI) | Best family | Worst family | Ignored north |
| --- | --- | --- | --- | --- |
| Oracle (offline key check) | 100.0% (98.0% to 100.0%) | All tied (100.0%) | All tied (100.0%) | 0/30 (0.0%) |
| Random (offline draw) | 18.2% (13.4% to 24.3%) | area_compare (44.0%) | label_symbol (0.0%) | 2/30 (6.7%) |
| Random (analytical) | 20.6% expected |  |  |  |
| Family majority (in-sample) | 20.8% (15.7% to 27.1%) | road_access (50.0%) | label_symbol (3.8%) |  |
| Blind (question only) | Pending |  |  |  |
| Human audit | Pending |  |  |  |

30 of 40 direction tasks have a distinct page-up answer. The ignored-north rate is measured on those tasks.

Analytical chance predicts 39.54 correct answers. The offline draw produced 35 (-0.92 standard deviations).

## Validation

| Check | Result |
| --- | --- |
| Proposals | 10562 |
| Oversampled for verifier and render QA | 576 |
| Accepted | 192 |
| Quality rejections | 4692 |
| Passed all checks but not sampled | 260 |
| Candidates never sampled | 5418 |
| Verifier agreement on oversample | 575/576 |
| Render QA passes on oversample | 452/576 |
| Determinism | pass |
| Perceptual deduplication | pass |
| Minimum image hash distance | 10 |
| Road access yes rate | 50.0% |
| Area comparison first-option rate | 48.0% |
| Scale choice answers | A 6, B 6, C 7, D 6 |
| Plot label vs. area Pearson r | 0.0182 |
| Direction tasks on rotated maps | 75.0% |

## Quality rejections by reason

| Reason | Count |
| --- | --- |
| adjacency_ambiguous | 112 |
| adjacency_out_of_range | 9 |
| area_ratio_below_minimum | 311 |
| block_count_out_of_range | 40 |
| block_marker_missing | 12 |
| direction_adjacency_ambiguous | 448 |
| direction_no_unique_neighbour | 3272 |
| road_contact_ambiguous | 9 |
| scale_edge_too_short | 355 |
| unlabelable_plot | 123 |
| verifier_mismatch | 1 |

## Reproduce in Windows PowerShell

```powershell
py -3.12 -m venv ".venv312"
if ($LASTEXITCODE -ne 0) { throw "Python 3.12 is required." }
& ".\.venv312\Scripts\python.exe" -m pip install --only-binary=:all: -r "requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "Wheel installation failed." }
& ".\.venv312\Scripts\python.exe" -m pip install --no-deps -e "."
if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }
& ".\.venv312\Scripts\nakshabench.exe" all --models mock
& ".\.venv312\Scripts\python.exe" -m pytest -q
```
