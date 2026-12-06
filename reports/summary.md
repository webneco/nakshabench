# NakshaBench benchmark results

192 accepted tasks across 36 maps. 192/192 accepted answers verified independently.

Live vision scores are available. Matched comparisons use tasks scored in both runs.

| Model or baseline | Accuracy (95% Wilson CI) | Best family | Worst family | Ignored north | Devanagari minus Latin |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | 74.0% (67.3% to 79.7%) | block_count (96.0%) | direction (52.5%) | 6/30 (20.0%) | -40.1 pp |
| claude-sonnet-5-5 | 94.3% (90.0% to 96.8%) | area_compare, label_symbol, road_access (100.0%) | direction (87.5%) | 1/30 (3.3%) | -3.2 pp |
| claude-opus-5-5 | 95.3% (91.3% to 97.5%) | area_compare (100.0%) | direction (90.0%) | 0/30 (0.0%) | -7.4 pp |
| blind:claude-haiku-5-5 | 9.9% (6.4% to 14.9%) | road_access (26.9%) | adjacency_count, block_count, direction, label_symbol (0.0%) | 0/30 (0.0%) | +9.6 pp |
| Oracle (offline key check) | 100.0% (98.0% to 100.0%) | All tied (100.0%) | All tied (100.0%) | 0/30 (0.0%) | +0.0 pp |
| Random (offline draw) | 18.2% (13.4% to 24.3%) | area_compare (44.0%) | label_symbol (0.0%) | 2/30 (6.7%) | -4.8 pp |
| Family majority (in-sample) | 20.8% (15.7% to 27.1%) | road_access (50.0%) | label_symbol (3.8%) | 0/30 (0.0%) | +6.7 pp |
| Random (analytical) | 20.6% expected |  |  |  |  |
| Human audit | Pending |  |  |  |  |

30 of 40 direction tasks have a visible, distinct page-up answer across 13 maps. Each rate uses the scored questions in this diagnostic subset. Reference runs can match the page-up answer by chance.

Analytical chance predicts 39.54 correct answers. The offline draw produced 35 (-0.92 standard deviations).

Provider request failures are listed separately. Accuracy and Wilson intervals use scored responses. The majority reference is fitted on the accepted set. The intervals treat task outcomes as independent.

## Matched comparisons

| Vision model | Reference | Paired tasks | Vision (95% Wilson CI) | Reference (95% Wilson CI) | Accuracy gap |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | blind:claude-haiku-5-5 | 192 | 74.0% (67.3% to 79.7%) | 9.9% (6.4% to 14.9%) | +64.1 pp |
| claude-haiku-5-5 | Random (offline draw) | 192 | 74.0% (67.3% to 79.7%) | 18.2% (13.4% to 24.3%) | +55.7 pp |
| claude-haiku-5-5 | Family majority (in-sample) | 192 | 74.0% (67.3% to 79.7%) | 20.8% (15.7% to 27.1%) | +53.1 pp |
| claude-sonnet-5-5 | blind:claude-haiku-5-5 | 192 | 94.3% (90.0% to 96.8%) | 9.9% (6.4% to 14.9%) | +84.4 pp |
| claude-sonnet-5-5 | Random (offline draw) | 192 | 94.3% (90.0% to 96.8%) | 18.2% (13.4% to 24.3%) | +76.0 pp |
| claude-sonnet-5-5 | Family majority (in-sample) | 192 | 94.3% (90.0% to 96.8%) | 20.8% (15.7% to 27.1%) | +73.4 pp |
| claude-opus-5-5 | blind:claude-haiku-5-5 | 192 | 95.3% (91.3% to 97.5%) | 9.9% (6.4% to 14.9%) | +85.4 pp |
| claude-opus-5-5 | Random (offline draw) | 192 | 95.3% (91.3% to 97.5%) | 18.2% (13.4% to 24.3%) | +77.1 pp |
| claude-opus-5-5 | Family majority (in-sample) | 192 | 95.3% (91.3% to 97.5%) | 20.8% (15.7% to 27.1%) | +74.5 pp |

## API calls

768 API calls recorded, including smoke checks and retries.

| Model | Mode | API calls |
| --- | --- | --- |
| claude-haiku-5-5 | vision | 192 |
| claude-sonnet-5-5 | vision | 192 |
| claude-opus-5-5 | vision | 192 |
| claude-haiku-5-5 | blind | 192 |

## Accuracy by family

| Family | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | blind:claude-haiku-5-5 | Oracle (offline key check) | Random (offline draw) | Family majority (in-sample) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| label_symbol | 19/26 (73.1%) | 26/26 (100.0%) | 25/26 (96.2%) | 0/26 (0.0%) | 26/26 (100.0%) | 0/26 (0.0%) | 1/26 (3.8%) |
| adjacency_count | 17/25 (68.0%) | 22/25 (88.0%) | 24/25 (96.0%) | 0/25 (0.0%) | 25/25 (100.0%) | 1/25 (4.0%) | 11/25 (44.0%) |
| area_compare | 22/25 (88.0%) | 25/25 (100.0%) | 25/25 (100.0%) | 6/25 (24.0%) | 25/25 (100.0%) | 11/25 (44.0%) | 1/25 (4.0%) |
| road_access | 19/26 (73.1%) | 26/26 (100.0%) | 25/26 (96.2%) | 7/26 (26.9%) | 26/26 (100.0%) | 10/26 (38.5%) | 13/26 (50.0%) |
| scale_length | 20/25 (80.0%) | 23/25 (92.0%) | 24/25 (96.0%) | 6/25 (24.0%) | 25/25 (100.0%) | 7/25 (28.0%) | 7/25 (28.0%) |
| direction | 21/40 (52.5%) | 35/40 (87.5%) | 36/40 (90.0%) | 0/40 (0.0%) | 40/40 (100.0%) | 3/40 (7.5%) | 2/40 (5.0%) |
| block_count | 24/25 (96.0%) | 24/25 (96.0%) | 24/25 (96.0%) | 0/25 (0.0%) | 25/25 (100.0%) | 3/25 (12.0%) | 5/25 (20.0%) |

## Accuracy across model tiers by family

| Family | Shared tasks | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Improves at every step |
| --- | --- | --- | --- | --- | --- |
| label_symbol | 26 | 73.1% | 100.0% | 96.2% | No |
| adjacency_count | 25 | 68.0% | 88.0% | 96.0% | Yes |
| area_compare | 25 | 88.0% | 100.0% | 100.0% | No |
| road_access | 26 | 73.1% | 100.0% | 96.2% | No |
| scale_length | 25 | 80.0% | 92.0% | 96.0% | Yes |
| direction | 40 | 52.5% | 87.5% | 90.0% | Yes |
| block_count | 25 | 96.0% | 96.0% | 96.0% | No |

## Accuracy by difficulty knob

| Knob | Level | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | blind:claude-haiku-5-5 | Oracle (offline key check) | Random (offline draw) | Family majority (in-sample) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| plot_count_tier | easy | 53/67 (79.1%) | 63/67 (94.0%) | 64/67 (95.5%) | 7/67 (10.4%) | 67/67 (100.0%) | 16/67 (23.9%) | 14/67 (20.9%) |
| plot_count_tier | medium | 48/63 (76.2%) | 60/63 (95.2%) | 61/63 (96.8%) | 3/63 (4.8%) | 63/63 (100.0%) | 5/63 (7.9%) | 8/63 (12.7%) |
| plot_count_tier | hard | 41/62 (66.1%) | 58/62 (93.5%) | 58/62 (93.5%) | 9/62 (14.5%) | 62/62 (100.0%) | 14/62 (22.6%) | 18/62 (29.0%) |
| label_px_tier | large | 44/59 (74.6%) | 54/59 (91.5%) | 57/59 (96.6%) | 1/59 (1.7%) | 59/59 (100.0%) | 11/59 (18.6%) | 11/59 (18.6%) |
| label_px_tier | medium | 50/68 (73.5%) | 64/68 (94.1%) | 65/68 (95.6%) | 9/68 (13.2%) | 68/68 (100.0%) | 12/68 (17.6%) | 13/68 (19.1%) |
| label_px_tier | small | 48/65 (73.8%) | 63/65 (96.9%) | 61/65 (93.8%) | 9/65 (13.8%) | 65/65 (100.0%) | 12/65 (18.5%) | 16/65 (24.6%) |
| rotation | none | 64/86 (74.4%) | 83/86 (96.5%) | 83/86 (96.5%) | 9/86 (10.5%) | 86/86 (100.0%) | 16/86 (18.6%) | 17/86 (19.8%) |
| rotation | rotated | 78/106 (73.6%) | 98/106 (92.5%) | 100/106 (94.3%) | 10/106 (9.4%) | 106/106 (100.0%) | 19/106 (17.9%) | 23/106 (21.7%) |
| degradation | 0 | 37/49 (75.5%) | 48/49 (98.0%) | 47/49 (95.9%) | 5/49 (10.2%) | 49/49 (100.0%) | 8/49 (16.3%) | 10/49 (20.4%) |
| degradation | 1 | 30/48 (62.5%) | 46/48 (95.8%) | 44/48 (91.7%) | 5/48 (10.4%) | 48/48 (100.0%) | 8/48 (16.7%) | 11/48 (22.9%) |
| degradation | 2 | 37/47 (78.7%) | 44/47 (93.6%) | 45/47 (95.7%) | 7/47 (14.9%) | 47/47 (100.0%) | 11/47 (23.4%) | 10/47 (21.3%) |
| degradation | 3 | 38/48 (79.2%) | 43/48 (89.6%) | 47/48 (97.9%) | 2/48 (4.2%) | 48/48 (100.0%) | 8/48 (16.7%) | 9/48 (18.8%) |
| script | latin | 91/97 (93.8%) | 93/97 (95.9%) | 96/97 (99.0%) | 5/97 (5.2%) | 97/97 (100.0%) | 20/97 (20.6%) | 17/97 (17.5%) |
| script | devanagari | 51/95 (53.7%) | 88/95 (92.6%) | 87/95 (91.6%) | 14/95 (14.7%) | 95/95 (100.0%) | 15/95 (15.8%) | 23/95 (24.2%) |

## Devanagari versus Latin

| Model or baseline | Devanagari | Latin | Devanagari minus Latin |
| --- | --- | --- | --- |
| claude-haiku-5-5 | 51/95 (53.7%) | 91/97 (93.8%) | -40.1 pp |
| claude-sonnet-5-5 | 88/95 (92.6%) | 93/97 (95.9%) | -3.2 pp |
| claude-opus-5-5 | 87/95 (91.6%) | 96/97 (99.0%) | -7.4 pp |
| blind:claude-haiku-5-5 | 14/95 (14.7%) | 5/97 (5.2%) | +9.6 pp |
| Oracle (offline key check) | 95/95 (100.0%) | 97/97 (100.0%) | +0.0 pp |
| Random (offline draw) | 15/95 (15.8%) | 20/97 (20.6%) | -4.8 pp |
| Family majority (in-sample) | 23/95 (24.2%) | 17/97 (17.5%) | +6.7 pp |

## Failure gallery

12 examples from recorded live vision responses.

| Model | Task | Question | Correct | Model answer | Error category |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | map-002-7422958c-direction-693-west | Using the north arrow, which plot directly adjacent to plot 693 lies to its west? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 895 | 894 | ignored_north |
| claude-opus-5-5 | map-028-281826a7-road_access-251 | Does plot 251 touch a road? Plot numbers on the map are written in Devanagari numerals. Reply with only yes or no. | no | yes | other |
| claude-sonnet-5-5 | map-010-2cb70ad1-scale_length-148-957 | Using the scale bar, approximately how long is the straight boundary shared by plot 148 and plot 957? A) 95 m, B) 35 m, C) 45 m, D) 65 m. Reply with only the letter A, B, C, or D. | C | B | other |
| claude-haiku-5-5 | map-006-81d7977f-adjacency_count-107 | How many other plots share a boundary with plot 107? Reply with only a whole number. | 2 | 4 | other |
| claude-opus-5-5 | map-028-281826a7-label_symbol-well | What is the plot number of the plot that contains the well symbol? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 209 | 201 | wrong_script_read |
| claude-sonnet-5-5 | map-014-902a95c3-block_count-B | How many plots are in block B? Reply with only a whole number. | 6 | 7 | off_by_one |
| claude-haiku-5-5 | map-019-467ee194-area_compare-864-887 | Which plot has the larger area, plot 887 or plot 864? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 887 | 864 | other |
| claude-sonnet-5-5 | map-002-7422958c-direction-894-east | Using the north arrow, which plot directly adjacent to plot 894 lies to its east? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 928 | 128 | wrong_script_read |
| claude-haiku-5-5 | map-005-626c478c-road_access-186 | Does plot 186 touch a road? Plot numbers on the map are written in Devanagari numerals. Reply with only yes or no. | no | yes | other |
| claude-sonnet-5-5 | map-022-fb092cc0-scale_length-206-498 | Using the scale bar, approximately how long is the straight boundary shared by plot 206 and plot 498? A) 40 m, B) 80 m, C) 110 m, D) 55 m. Reply with only the letter A, B, C, or D. | D | B | other |
| claude-opus-5-5 | map-030-a236ac37-adjacency_count-637 | How many other plots share a boundary with plot 637? Plot numbers on the map are written in Devanagari numerals. Reply with only a whole number. | 2 | 1 | off_by_one |
| claude-haiku-5-5 | map-007-27289965-label_symbol-temple | What is the plot number of the plot that contains the temple symbol? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 651 | 649 | other |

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

## Limitations

The maps use synthetic geometry and selected scan artefacts. Tasks can share a map. All configured live models are from one provider.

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
