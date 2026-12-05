# NakshaBench benchmark results

180 accepted tasks across 36 maps. 180/180 accepted answers verified independently.

Live image-model and question-only results are pending. The oracle reads the checked key, and random draws uniformly from the defined answer support.

| Model or baseline | Accuracy (95% Wilson CI) | Best family | Worst family | Ignored north |
| --- | --- | --- | --- | --- |
| Oracle (offline key check) | 100.0% (97.9% to 100.0%) | All tied (100.0%) | All tied (100.0%) | 0/6 (0.0%) |
| Random (offline draw) | 20.0% (14.8% to 26.4%) | area_compare, road_access (46.2%) | label_symbol (0.0%) | 1/6 (16.7%) |
| Random (analytical) | 22.1% expected |  |  |  |
| Family majority (in-sample) | 21.7% (16.3% to 28.2%) | road_access (50.0%) | label_symbol (3.8%) |  |
| Blind (question only) | Pending |  |  |  |
| Human audit | Pending |  |  |  |

6 of 25 direction tasks have a distinct page-up answer. The ignored-north rate is measured on those tasks.

Analytical chance predicts 39.81 correct answers. The offline draw produced 36 (-0.77 standard deviations).

## Validation

| Check | Result |
| --- | --- |
| Proposals | 6902 |
| Oversampled for verifier and render QA | 540 |
| Accepted | 180 |
| Rejected | 6722 |
| Verifier agreement on oversample | 539/540 |
| Render QA passes on oversample | 414/540 |
| Determinism | pass |
| Perceptual deduplication | pass |
| Minimum image hash distance | 10 |
| Road access yes rate | 50.0% |
| Area comparison first-option rate | 50.0% |
| Scale choice answers | A 6, B 7, C 7, D 6 |
| Plot label vs. area Pearson r | 0.0182 |
| Direction tasks on rotated maps | 52.0% |

## Rejections

| Reason | Count |
| --- | --- |
| adjacency_ambiguous | 112 |
| adjacency_out_of_range | 9 |
| area_ratio_below_minimum | 311 |
| block_count_out_of_range | 40 |
| block_marker_missing | 12 |
| direction_adjacency_ambiguous | 120 |
| direction_no_unique_neighbour | 921 |
| outside_oversample | 4473 |
| road_contact_ambiguous | 9 |
| scale_edge_too_short | 355 |
| stratified_not_selected | 234 |
| unlabelable_plot | 125 |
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
