# NakshaBench benchmark results

192 accepted tasks across 36 maps. 192/192 accepted answers verified independently.

Live vision accuracy is pending. The offline oracle reads the checked key, and random draws uniformly from the defined answer support. Exact vision model IDs have not been configured. The Gemini model for the question-only baseline has not been configured. Credentials are unavailable in the evaluator for gemini, openrouter.

| Model or baseline | Accuracy (95% Wilson CI) | Best family | Worst family | Ignored north |
| --- | --- | --- | --- | --- |
| Oracle (offline key check) | 100.0% (98.0% to 100.0%) | All tied (100.0%) | All tied (100.0%) | 0/30 (0.0%) |
| Random (offline draw) | 18.2% (13.4% to 24.3%) | area_compare (44.0%) | label_symbol (0.0%) | 2/30 (6.7%) |
| Family majority (in-sample) | 20.8% (15.7% to 27.1%) | road_access (50.0%) | label_symbol (3.8%) | 0/30 (0.0%) |
| Random (analytical) | 20.6% expected |  |  |  |
| Blind (question only) | Pending |  |  |  |
| Human audit | Pending |  |  |  |

30 of 40 direction tasks have a visible, distinct page-up answer across 13 maps. Each rate uses the scored questions in this diagnostic subset. Reference runs can match the page-up answer without interpreting the map.

Analytical chance predicts 39.54 correct answers. The offline draw produced 35 (-0.92 standard deviations).

Provider request failures are listed separately. Accuracy and Wilson intervals use scored responses. The majority reference is fitted on the accepted set. The intervals treat task outcomes as independent.

## Accuracy by family

| Family | Oracle (offline key check) | Random (offline draw) | Family majority (in-sample) |
| --- | --- | --- | --- |
| label_symbol | 26/26 (100.0%) | 0/26 (0.0%) | 1/26 (3.8%) |
| adjacency_count | 25/25 (100.0%) | 1/25 (4.0%) | 11/25 (44.0%) |
| area_compare | 25/25 (100.0%) | 11/25 (44.0%) | 1/25 (4.0%) |
| road_access | 26/26 (100.0%) | 10/26 (38.5%) | 13/26 (50.0%) |
| scale_length | 25/25 (100.0%) | 7/25 (28.0%) | 7/25 (28.0%) |
| direction | 40/40 (100.0%) | 3/40 (7.5%) | 2/40 (5.0%) |
| block_count | 25/25 (100.0%) | 3/25 (12.0%) | 5/25 (20.0%) |

## Accuracy by difficulty knob

| Knob | Level | Oracle (offline key check) | Random (offline draw) | Family majority (in-sample) |
| --- | --- | --- | --- | --- |
| plot_count_tier | easy | 67/67 (100.0%) | 16/67 (23.9%) | 14/67 (20.9%) |
| plot_count_tier | medium | 63/63 (100.0%) | 5/63 (7.9%) | 8/63 (12.7%) |
| plot_count_tier | hard | 62/62 (100.0%) | 14/62 (22.6%) | 18/62 (29.0%) |
| label_px_tier | large | 59/59 (100.0%) | 11/59 (18.6%) | 11/59 (18.6%) |
| label_px_tier | medium | 68/68 (100.0%) | 12/68 (17.6%) | 13/68 (19.1%) |
| label_px_tier | small | 65/65 (100.0%) | 12/65 (18.5%) | 16/65 (24.6%) |
| rotation | none | 86/86 (100.0%) | 16/86 (18.6%) | 17/86 (19.8%) |
| rotation | rotated | 106/106 (100.0%) | 19/106 (17.9%) | 23/106 (21.7%) |
| degradation | 0 | 49/49 (100.0%) | 8/49 (16.3%) | 10/49 (20.4%) |
| degradation | 1 | 48/48 (100.0%) | 8/48 (16.7%) | 11/48 (22.9%) |
| degradation | 2 | 47/47 (100.0%) | 11/47 (23.4%) | 10/47 (21.3%) |
| degradation | 3 | 48/48 (100.0%) | 8/48 (16.7%) | 9/48 (18.8%) |
| script | latin | 97/97 (100.0%) | 20/97 (20.6%) | 17/97 (17.5%) |
| script | devanagari | 95/95 (100.0%) | 15/95 (15.8%) | 23/95 (24.2%) |

## Devanagari versus Latin

| Model or baseline | Devanagari | Latin | Devanagari minus Latin |
| --- | --- | --- | --- |
| Oracle (offline key check) | 95/95 (100.0%) | 97/97 (100.0%) | +0.0 pp |
| Random (offline draw) | 15/95 (15.8%) | 20/97 (20.6%) | -4.8 pp |
| Family majority (in-sample) | 23/95 (24.2%) | 17/97 (17.5%) | +6.7 pp |

## Failure gallery

Live model failure examples are pending.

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
