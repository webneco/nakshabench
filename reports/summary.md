# NakshaBench benchmark results

192 accepted tasks across 36 maps. 192/192 accepted answers verified independently.

Live vision scores are available. Matched comparisons use tasks scored in both runs.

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

30 of 40 direction tasks have a visible, distinct page-up answer across 13 maps. Each rate uses the scored questions in this diagnostic subset. Reference runs can match the page-up answer by chance.

Effective analytical chance predicts 45.79 correct answers. The saved uniform draw produced 35 correct answers against its own 39.54 expected.

Provider request failures are listed separately. Accuracy and Wilson intervals use scored responses. The intervals treat task outcomes as independent.

The majority baseline chooses the first-listed plot for area comparison and uses the in-sample mode for families with non-plot-ID answers. * Not applicable for symbol label and direction because plot IDs are local to each map. The correct scale length always occupies one of the two middle numerical ranks. Choosing uniformly between them gives a 50% effective guessing floor for scale length.

## Matched comparisons

| Vision model | Reference | Paired tasks | Vision (95% Wilson CI) | Reference (95% Wilson CI) | Accuracy gap |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | Blind (best guess) - claude-haiku-5-5 | 192 | 74.0% (67.3% to 79.7%) | 25.0% (19.4% to 31.6%) | +49.0 pp |
| claude-haiku-5-5 | Blind (refusals allowed) - claude-haiku-5-5 | 192 | 74.0% (67.3% to 79.7%) | 9.9% (6.4% to 14.9%) | +64.1 pp |
| claude-haiku-5-5 | Random (offline draw) | 192 | 74.0% (67.3% to 79.7%) | 18.2% (13.4% to 24.3%) | +55.7 pp |
| claude-haiku-5-5 | Family majority (in-sample) | 126 | 81.0% (73.2% to 86.9%) | 38.1% (30.1% to 46.8%) | +42.9 pp |
| claude-sonnet-5-5 | Blind (best guess) - claude-haiku-5-5 | 192 | 94.3% (90.0% to 96.8%) | 25.0% (19.4% to 31.6%) | +69.3 pp |
| claude-sonnet-5-5 | Blind (refusals allowed) - claude-haiku-5-5 | 192 | 94.3% (90.0% to 96.8%) | 9.9% (6.4% to 14.9%) | +84.4 pp |
| claude-sonnet-5-5 | Random (offline draw) | 192 | 94.3% (90.0% to 96.8%) | 18.2% (13.4% to 24.3%) | +76.0 pp |
| claude-sonnet-5-5 | Family majority (in-sample) | 126 | 95.2% (90.0% to 97.8%) | 38.1% (30.1% to 46.8%) | +57.1 pp |
| claude-opus-5-5 | Blind (best guess) - claude-haiku-5-5 | 192 | 95.3% (91.3% to 97.5%) | 25.0% (19.4% to 31.6%) | +70.3 pp |
| claude-opus-5-5 | Blind (refusals allowed) - claude-haiku-5-5 | 192 | 95.3% (91.3% to 97.5%) | 9.9% (6.4% to 14.9%) | +85.4 pp |
| claude-opus-5-5 | Random (offline draw) | 192 | 95.3% (91.3% to 97.5%) | 18.2% (13.4% to 24.3%) | +77.1 pp |
| claude-opus-5-5 | Family majority (in-sample) | 126 | 96.8% (92.1% to 98.8%) | 38.1% (30.1% to 46.8%) | +58.7 pp |

## API calls

960 API calls recorded, including smoke checks and retries.

| Model | Mode | API calls |
| --- | --- | --- |
| claude-haiku-5-5 | vision | 192 |
| claude-sonnet-5-5 | vision | 192 |
| claude-opus-5-5 | vision | 192 |
| claude-haiku-5-5 | blind | 192 |
| claude-haiku-5-5 | blind_guess | 192 |

## Accuracy by family

| Family | Analytical chance | Majority (in-sample) | Blind (best guess) - claude-haiku-5-5 | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Blind (refusals allowed) - claude-haiku-5-5 | Oracle (offline key check) | Random (offline draw) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| label_symbol | 4.7% | Not applicable* | 0/26 (0.0%) | 19/26 (73.1%) | 26/26 (100.0%) | 25/26 (96.2%) | 0/26 (0.0%) | 26/26 (100.0%) | 0/26 (0.0%) |
| adjacency_count | 11.1% | 11/25 (44.0%) | 11/25 (44.0%) | 17/25 (68.0%) | 22/25 (88.0%) | 24/25 (96.0%) | 0/25 (0.0%) | 25/25 (100.0%) | 1/25 (4.0%) |
| area_compare | 50.0% | 12/25 (48.0%) | 13/25 (52.0%) | 22/25 (88.0%) | 25/25 (100.0%) | 25/25 (100.0%) | 6/25 (24.0%) | 25/25 (100.0%) | 11/25 (44.0%) |
| road_access | 50.0% | 13/26 (50.0%) | 13/26 (50.0%) | 19/26 (73.1%) | 26/26 (100.0%) | 25/26 (96.2%) | 7/26 (26.9%) | 26/26 (100.0%) | 10/26 (38.5%) |
| scale_length | 50.0% (middle-rank pick) | 7/25 (28.0%) | 9/25 (36.0%) | 20/25 (80.0%) | 23/25 (92.0%) | 24/25 (96.0%) | 6/25 (24.0%) | 25/25 (100.0%) | 7/25 (28.0%) |
| direction | 4.7% | Not applicable* | 0/40 (0.0%) | 21/40 (52.5%) | 35/40 (87.5%) | 36/40 (90.0%) | 0/40 (0.0%) | 40/40 (100.0%) | 3/40 (7.5%) |
| block_count | 7.7% | 5/25 (20.0%) | 2/25 (8.0%) | 24/25 (96.0%) | 24/25 (96.0%) | 24/25 (96.0%) | 0/25 (0.0%) | 25/25 (100.0%) | 3/25 (12.0%) |

## Parse-failure rates by family

| Family | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Blind (best guess) - claude-haiku-5-5 | Blind (refusals allowed) - claude-haiku-5-5 | Oracle (offline key check) | Random (offline draw) | Family majority (in-sample) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| label_symbol | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0.0% | n/a |
| adjacency_count | 0.0% | 0.0% | 0.0% | 0.0% | 76.0% | 0.0% | 0.0% | 0.0% |
| area_compare | 0.0% | 0.0% | 0.0% | 0.0% | 76.0% | 0.0% | 0.0% | 0.0% |
| road_access | 0.0% | 0.0% | 0.0% | 0.0% | 38.5% | 0.0% | 0.0% | 0.0% |
| scale_length | 0.0% | 0.0% | 0.0% | 0.0% | 28.0% | 0.0% | 0.0% | 0.0% |
| direction | 0.0% | 0.0% | 0.0% | 0.0% | 80.0% | 0.0% | 0.0% | n/a |
| block_count | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% | 0.0% | 0.0% | 0.0% |

## Matched blind comparison by family

The best-guess baseline scored 192 of 192 tasks with a 220-call budget. Overall parse failures were 0/192 (0.0%). Each chance estimate uses the scored blind questions in that family. Applicable majority predictions and vision responses use the shared scored tasks.

| Family | Blind correct / tasks | Blind accuracy (95% Wilson CI) | Analytical chance | Majority (in-sample) | Blind parse failures / tasks (rate) | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| label_symbol | 0/26 | 0.0% (0.0% to 12.9%) | 4.7% | Not applicable* | 0/26 (0.0%) | 19/26 (73.1%) | 26/26 (100.0%) | 25/26 (96.2%) |
| adjacency_count | 11/25 | 44.0% (26.7% to 62.9%) | 11.1% | 11/25 (44.0%) | 0/25 (0.0%) | 17/25 (68.0%) | 22/25 (88.0%) | 24/25 (96.0%) |
| area_compare | 13/25 | 52.0% (33.5% to 70.0%) | 50.0% | 12/25 (48.0%) | 0/25 (0.0%) | 22/25 (88.0%) | 25/25 (100.0%) | 25/25 (100.0%) |
| road_access | 13/26 | 50.0% (32.1% to 67.9%) | 50.0% | 13/26 (50.0%) | 0/26 (0.0%) | 19/26 (73.1%) | 26/26 (100.0%) | 25/26 (96.2%) |
| scale_length | 9/25 | 36.0% (20.2% to 55.5%) | 50.0% (middle-rank pick) | 7/25 (28.0%) | 0/25 (0.0%) | 20/25 (80.0%) | 23/25 (92.0%) | 24/25 (96.0%) |
| direction | 0/40 | 0.0% (0.0% to 8.8%) | 4.7% | Not applicable* | 0/40 (0.0%) | 21/40 (52.5%) | 35/40 (87.5%) | 36/40 (90.0%) |
| block_count | 2/25 | 8.0% (2.2% to 25.0%) | 7.7% | 5/25 (20.0%) | 0/25 (0.0%) | 24/25 (96.0%) | 24/25 (96.0%) | 24/25 (96.0%) |

## Answer-prior audit

| Family | Tasks | Answer counts | Majority prediction |
| --- | --- | --- | --- |
| label_symbol | 26 | 26=1, 45=1, 57=1, 84=1, 209=1, 228=1, 390=1, 430=1, 502=1, 511=1, 560=1, 605=1, 609=1, 644=1, 651=1, 666=1, 738=1, 806=1, 834=1, 856=1, 887=1, 909=1, 954=1, 970=1, 978=1, 990=1 | Not applicable* |
| adjacency_count | 25 | 1=0, 2=7, 3=11, 4=6, 5=1, 6=0, 7=0, 8=0, 9=0 | 3 |
| area_compare | 25 | 19=1, 137=1, 195=1, 218=1, 224=1, 337=1, 382=1, 440=1, 450=1, 493=1, 498=1, 562=1, 569=1, 597=1, 611=1, 646=1, 651=1, 691=1, 697=1, 718=1, 759=1, 887=1, 954=1, 971=1, 999=1 | First-listed plot |
| road_access | 26 | no=13, yes=13 | no |
| scale_length | 25 | A=6, B=6, C=7, D=6 | C |
| direction | 40 | 29=1, 63=1, 84=1, 88=1, 91=1, 96=1, 97=1, 116=1, 126=1, 158=1, 160=2, 188=1, 289=1, 337=1, 354=1, 421=1, 443=1, 529=1, 533=1, 542=1, 572=1, 573=1, 594=1, 623=1, 637=1, 639=1, 674=1, 696=1, 712=1, 741=1, 814=1, 836=1, 864=1, 866=1, 895=1, 928=1, 953=1, 957=1, 978=1 | Not applicable* |
| block_count | 25 | 3=4, 4=4, 5=4, 6=5, 7=2, 8=2, 10=2, 12=2 | 6 |

| Correct value's numerical rank | Tasks |
| --- | --- |
| 1st (smallest) | 0/25 (0.0%) |
| 2nd | 11/25 (44.0%) |
| 3rd | 14/25 (56.0%) |
| 4th (largest) | 0/25 (0.0%) |

| Vision model | Scale-length accuracy | Effective chance | Accuracy minus chance |
| --- | --- | --- | --- |
| claude-haiku-5-5 | 20/25 (80.0%) | 50.0% (middle-rank pick) | +30.0 pp |
| claude-sonnet-5-5 | 23/25 (92.0%) | 50.0% (middle-rank pick) | +42.0 pp |
| claude-opus-5-5 | 24/25 (96.0%) | 50.0% (middle-rank pick) | +46.0 pp |

The majority baseline chooses the first-listed plot for area comparison and uses the in-sample mode for families with non-plot-ID answers. * Not applicable for symbol label and direction because plot IDs are local to each map.

The correct scale length always occupies one of the two middle numerical ranks. Choosing uniformly between them gives a 50% effective guessing floor for scale length.

Blind adjacency accuracy (44.0%) exceeds uniform chance (11.1%). The accepted Voronoi adjacency questions concentrate neighbour counts around a few values, so the in-sample majority gives a better comparison for an answer prior. The blind model guessed 3 on 13 tasks, 4 on 12 tasks. The majority always answers 3 and achieves 11/25 (44.0%). The blind accuracy falls within its 95% Wilson CI (26.7% to 62.9%).

The correct scale length has a middle numerical rank in 25/25 tasks (100.0%), versus 50% under uniform ranks. This is a known answer-prior bias. The configured factor pool has fewer than three factors on each side of the correct factor, so a four-choice question forces a middle rank.

For a future version, rebalance adjacency answers during stratified sampling and draw distractor factors so the correct numerical rank is uniform across the four options.

## Accuracy across model tiers by family

| Family | Shared tasks | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Improves with separated intervals at every step |
| --- | --- | --- | --- | --- | --- |
| label_symbol | 26 | 73.1% | 100.0% | 96.2% | Overlapping CIs |
| adjacency_count | 25 | 68.0% | 88.0% | 96.0% | Overlapping CIs |
| area_compare | 25 | 88.0% | 100.0% | 100.0% | Overlapping CIs |
| road_access | 26 | 73.1% | 100.0% | 96.2% | Overlapping CIs |
| scale_length | 25 | 80.0% | 92.0% | 96.0% | Overlapping CIs |
| direction | 40 | 52.5% | 87.5% | 90.0% | Overlapping CIs |
| block_count | 25 | 96.0% | 96.0% | 96.0% | Overlapping CIs |

## Accuracy by difficulty knob

| Knob | Level | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 | Blind (best guess) - claude-haiku-5-5 | Blind (refusals allowed) - claude-haiku-5-5 | Oracle (offline key check) | Random (offline draw) | Family majority (in-sample) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| plot_count_tier | easy | 53/67 (79.1%) | 63/67 (94.0%) | 64/67 (95.5%) | 13/67 (19.4%) | 7/67 (10.4%) | 67/67 (100.0%) | 16/67 (23.9%) | 16/46 (34.8%) |
| plot_count_tier | medium | 48/63 (76.2%) | 60/63 (95.2%) | 61/63 (96.8%) | 22/63 (34.9%) | 3/63 (4.8%) | 63/63 (100.0%) | 5/63 (7.9%) | 14/41 (34.1%) |
| plot_count_tier | hard | 41/62 (66.1%) | 58/62 (93.5%) | 58/62 (93.5%) | 13/62 (21.0%) | 9/62 (14.5%) | 62/62 (100.0%) | 14/62 (22.6%) | 18/39 (46.2%) |
| label_px_tier | large | 44/59 (74.6%) | 54/59 (91.5%) | 57/59 (96.6%) | 13/59 (22.0%) | 1/59 (1.7%) | 59/59 (100.0%) | 11/59 (18.6%) | 14/37 (37.8%) |
| label_px_tier | medium | 50/68 (73.5%) | 64/68 (94.1%) | 65/68 (95.6%) | 18/68 (26.5%) | 9/68 (13.2%) | 68/68 (100.0%) | 12/68 (17.6%) | 15/46 (32.6%) |
| label_px_tier | small | 48/65 (73.8%) | 63/65 (96.9%) | 61/65 (93.8%) | 17/65 (26.2%) | 9/65 (13.8%) | 65/65 (100.0%) | 12/65 (18.5%) | 19/43 (44.2%) |
| rotation | none | 64/86 (74.4%) | 83/86 (96.5%) | 83/86 (96.5%) | 25/86 (29.1%) | 9/86 (10.5%) | 86/86 (100.0%) | 16/86 (18.6%) | 24/63 (38.1%) |
| rotation | rotated | 78/106 (73.6%) | 98/106 (92.5%) | 100/106 (94.3%) | 23/106 (21.7%) | 10/106 (9.4%) | 106/106 (100.0%) | 19/106 (17.9%) | 24/63 (38.1%) |
| degradation | 0 | 37/49 (75.5%) | 48/49 (98.0%) | 47/49 (95.9%) | 11/49 (22.4%) | 5/49 (10.2%) | 49/49 (100.0%) | 8/49 (16.3%) | 14/33 (42.4%) |
| degradation | 1 | 30/48 (62.5%) | 46/48 (95.8%) | 44/48 (91.7%) | 12/48 (25.0%) | 5/48 (10.4%) | 48/48 (100.0%) | 8/48 (16.7%) | 10/31 (32.3%) |
| degradation | 2 | 37/47 (78.7%) | 44/47 (93.6%) | 45/47 (95.7%) | 13/47 (27.7%) | 7/47 (14.9%) | 47/47 (100.0%) | 11/47 (23.4%) | 10/31 (32.3%) |
| degradation | 3 | 38/48 (79.2%) | 43/48 (89.6%) | 47/48 (97.9%) | 12/48 (25.0%) | 2/48 (4.2%) | 48/48 (100.0%) | 8/48 (16.7%) | 14/31 (45.2%) |
| script | latin | 91/97 (93.8%) | 93/97 (95.9%) | 96/97 (99.0%) | 30/97 (30.9%) | 5/97 (5.2%) | 97/97 (100.0%) | 20/97 (20.6%) | 23/64 (35.9%) |
| script | devanagari | 51/95 (53.7%) | 88/95 (92.6%) | 87/95 (91.6%) | 18/95 (18.9%) | 14/95 (14.7%) | 95/95 (100.0%) | 15/95 (15.8%) | 25/62 (40.3%) |

## Devanagari versus Latin

| Model or baseline | Devanagari | Latin | Devanagari minus Latin (95% CI) |
| --- | --- | --- | --- |
| claude-haiku-5-5 | 51/95 (53.7%) | 91/97 (93.8%) | -40.1 pp (-50.6 to -28.4 pp) |
| claude-sonnet-5-5 | 88/95 (92.6%) | 93/97 (95.9%) | -3.2 pp (-10.7 to +3.8 pp) |
| claude-opus-5-5 | 87/95 (91.6%) | 96/97 (99.0%) | -7.4 pp (-14.8 to -1.2 pp) |
| Blind (best guess) - claude-haiku-5-5 | 18/95 (18.9%) | 30/97 (30.9%) | -12.0 pp (-23.8 to +0.3 pp) |
| Blind (refusals allowed) - claude-haiku-5-5 | 14/95 (14.7%) | 5/97 (5.2%) | +9.6 pp (+1.0 to +18.6 pp) |
| Oracle (offline key check) | 95/95 (100.0%) | 97/97 (100.0%) | +0.0 pp (-3.9 to +3.8 pp) |
| Random (offline draw) | 15/95 (15.8%) | 20/97 (20.6%) | -4.8 pp (-15.7 to +6.2 pp) |
| Family majority (in-sample) | 25/62 (40.3%) | 23/64 (35.9%) | +4.4 pp (-12.3 to +20.8 pp) |

The Devanagari minus Latin 95% CIs combine the two groups' Wilson intervals using Newcombe's method. Overall accuracy intervals for claude-sonnet-5-5 and claude-opus-5-5 overlap. The Devanagari gap intervals for claude-sonnet-5-5 and claude-opus-5-5 overlap.

The 95% Devanagari minus Latin interval for claude-sonnet-5-5 includes zero. The direction of its script gap is uncertain.

The 95% Devanagari minus Latin interval for claude-opus-5-5 excludes zero. Devanagari maps accounted for 8 of its 9 scored errors.

## Scored failures by family and difficulty

| Family | claude-sonnet-5-5 | claude-opus-5-5 |
| --- | --- | --- |
| All scored failures | 11 | 9 |
| label_symbol | 0 | 1 |
| adjacency_count | 3 | 1 |
| area_compare | 0 | 0 |
| road_access | 0 | 1 |
| scale_length | 2 | 1 |
| direction | 5 | 4 |
| block_count | 1 | 1 |

Each error rate divides scored failures by all benchmark tasks at that level.

| Knob | Level | claude-sonnet-5-5 | claude-opus-5-5 |
| --- | --- | --- | --- |
| plot_count_tier | easy | 4/67 (6.0%) | 3/67 (4.5%) |
| plot_count_tier | medium | 3/63 (4.8%) | 2/63 (3.2%) |
| plot_count_tier | hard | 4/62 (6.5%) | 4/62 (6.5%) |
| label_px_tier | large | 5/59 (8.5%) | 2/59 (3.4%) |
| label_px_tier | medium | 4/68 (5.9%) | 3/68 (4.4%) |
| label_px_tier | small | 2/65 (3.1%) | 4/65 (6.2%) |
| rotation | none | 3/86 (3.5%) | 3/86 (3.5%) |
| rotation | rotated | 8/106 (7.5%) | 6/106 (5.7%) |
| degradation | 0 | 1/49 (2.0%) | 2/49 (4.1%) |
| degradation | 1 | 2/48 (4.2%) | 4/48 (8.3%) |
| degradation | 2 | 3/47 (6.4%) | 2/47 (4.3%) |
| degradation | 3 | 5/48 (10.4%) | 1/48 (2.1%) |
| script | latin | 4/97 (4.1%) | 1/97 (1.0%) |
| script | devanagari | 7/95 (7.4%) | 8/95 (8.4%) |

| Model | Task | Family | Correct | Model answer | Error category | plot_count_tier | label_px_tier | rotation | degradation | script |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| claude-sonnet-5-5 | map-002-7422958c-direction-894-east | direction | 928 | 128 | wrong_script_read | medium | large | rotated | 0 | devanagari |
| claude-sonnet-5-5 | map-007-27289965-direction-810-south | direction | 116 | 117 | neighbour_confusion | medium | large | rotated | 3 | devanagari |
| claude-sonnet-5-5 | map-009-1368e98e-adjacency_count-91 | adjacency_count | 3 | 4 | off_by_one | hard | small | none | 2 | devanagari |
| claude-sonnet-5-5 | map-010-2cb70ad1-scale_length-148-957 | scale_length | C | B | other | hard | large | rotated | 3 | latin |
| claude-sonnet-5-5 | map-014-902a95c3-block_count-B | block_count | 6 | 7 | off_by_one | easy | large | rotated | 3 | latin |
| claude-sonnet-5-5 | map-020-fccf84c6-adjacency_count-938 | adjacency_count | 3 | 2 | off_by_one | medium | medium | rotated | 3 | latin |
| claude-sonnet-5-5 | map-022-fb092cc0-scale_length-206-498 | scale_length | D | B | other | hard | medium | rotated | 2 | latin |
| claude-sonnet-5-5 | map-026-82bad089-direction-192-east | direction | 637 | 819 | ignored_north | hard | large | rotated | 3 | devanagari |
| claude-sonnet-5-5 | map-030-a236ac37-adjacency_count-637 | adjacency_count | 2 | 1 | off_by_one | easy | small | rotated | 2 | devanagari |
| claude-sonnet-5-5 | map-034-d815e4bb-direction-188-north | direction | 529 | 521 | wrong_script_read | easy | medium | none | 1 | devanagari |
| claude-sonnet-5-5 | map-034-d815e4bb-direction-626-south | direction | 953 | 153 | wrong_script_read | easy | medium | none | 1 | devanagari |
| claude-opus-5-5 | map-002-7422958c-direction-894-east | direction | 928 | 128 | wrong_script_read | medium | large | rotated | 0 | devanagari |
| claude-opus-5-5 | map-010-2cb70ad1-scale_length-148-957 | scale_length | C | D | other | hard | large | rotated | 3 | latin |
| claude-opus-5-5 | map-013-91844bfb-block_count-D | block_count | 6 | 7 | off_by_one | hard | small | none | 0 | devanagari |
| claude-opus-5-5 | map-028-281826a7-label_symbol-well | label_symbol | 209 | 201 | wrong_script_read | hard | small | rotated | 1 | devanagari |
| claude-opus-5-5 | map-028-281826a7-road_access-251 | road_access | no | yes | other | hard | small | rotated | 1 | devanagari |
| claude-opus-5-5 | map-029-cad888b2-direction-163-south | direction | 866 | 896 | other | medium | medium | rotated | 2 | devanagari |
| claude-opus-5-5 | map-030-a236ac37-adjacency_count-637 | adjacency_count | 2 | 1 | off_by_one | easy | small | rotated | 2 | devanagari |
| claude-opus-5-5 | map-034-d815e4bb-direction-188-north | direction | 529 | 521 | wrong_script_read | easy | medium | none | 1 | devanagari |
| claude-opus-5-5 | map-034-d815e4bb-direction-626-south | direction | 953 | 153 | wrong_script_read | easy | medium | none | 1 | devanagari |

## Shared vision failures

10 tasks have incorrect scored answers from at least two vision models. The table lists every vision model's answer on those tasks.

| Task | Image path (dataset-relative) | Question | Correct answer | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
| --- | --- | --- | --- | --- | --- | --- |
| map-002-7422958c-direction-894-east | images/map-002.png | Using the north arrow, which plot directly adjacent to plot 894 lies to its east? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 928 | 22 (incorrect) | 128 (incorrect) | 128 (incorrect) |
| map-007-27289965-direction-810-south | images/map-007.png | Using the north arrow, which plot directly adjacent to plot 810 lies to its south? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 116 | 290 (incorrect) | 117 (incorrect) | 116 (correct) |
| map-009-1368e98e-adjacency_count-91 | images/map-009.png | How many other plots share a boundary with plot 91? Plot numbers on the map are written in Devanagari numerals. Reply with only a whole number. | 3 | 4 (incorrect) | 4 (incorrect) | 3 (correct) |
| map-010-2cb70ad1-scale_length-148-957 | images/map-010.png | Using the scale bar, approximately how long is the straight boundary shared by plot 148 and plot 957? A) 95 m, B) 35 m, C) 45 m, D) 65 m. Reply with only the letter A, B, C, or D. | C | C (correct) | B (incorrect) | D (incorrect) |
| map-026-82bad089-direction-192-east | images/map-026.png | Using the north arrow, which plot directly adjacent to plot 192 lies to its east? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 637 | 899 (incorrect) | 819 (incorrect) | 637 (correct) |
| map-028-281826a7-road_access-251 | images/map-028.png | Does plot 251 touch a road? Plot numbers on the map are written in Devanagari numerals. Reply with only yes or no. | no | yes (incorrect) | no (correct) | yes (incorrect) |
| map-029-cad888b2-direction-163-south | images/map-029.png | Using the north arrow, which plot directly adjacent to plot 163 lies to its south? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 866 | 489 (incorrect) | 866 (correct) | 896 (incorrect) |
| map-030-a236ac37-adjacency_count-637 | images/map-030.png | How many other plots share a boundary with plot 637? Plot numbers on the map are written in Devanagari numerals. Reply with only a whole number. | 2 | 1 (incorrect) | 1 (incorrect) | 1 (incorrect) |
| map-034-d815e4bb-direction-188-north | images/map-034.png | Using the north arrow, which plot directly adjacent to plot 188 lies to its north? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 529 | 429 (incorrect) | 521 (incorrect) | 521 (incorrect) |
| map-034-d815e4bb-direction-626-south | images/map-034.png | Using the north arrow, which plot directly adjacent to plot 626 lies to its south? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 953 | 943 (incorrect) | 153 (incorrect) | 153 (incorrect) |

## Block-count failure check

Each block-count miss was made by a single vision model.

| Vision model | Block-count accuracy | Missed tasks |
| --- | --- | --- |
| claude-haiku-5-5 | 24/25 (96.0%) | map-015-21385095-block_count-E |
| claude-sonnet-5-5 | 24/25 (96.0%) | map-014-902a95c3-block_count-B |
| claude-opus-5-5 | 24/25 (96.0%) | map-013-91844bfb-block_count-D |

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
| SHA-256 repeat check | pass |
| Perceptual deduplication | pass |
| Minimum image hash distance | 10 |
| Road access yes rate | 50.0% |
| Area comparison first-option rate | 48.0% |
| Scale choice answers | A 6, B 6, C 7, D 6 |
| Plot label vs. area Pearson r | 0.0182 |
| Direction tasks on rotated maps | 75.0% |
| Linux repeat generation | Byte-identical (SHA-256) |
| Windows cross-platform comparison | Identical answers and decoded pixels across 192 tasks and 36 maps. Metadata matched at 6 decimals. |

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

## Mutation testing

| Part | Type | Mutants | Detected | Survived | Equivalent excluded | Detection rate |
| --- | --- | --- | --- | --- | --- | --- |
| code | overall | 6 | 6 | 0 | 0 | 100.0% |
| code | adjacency_corner_touch | 1 | 1 | 0 | 0 | 100.0% |
| code | area_compare_reversed | 1 | 1 | 0 | 0 | 100.0% |
| code | block_count_off_by_one | 1 | 1 | 0 | 0 | 100.0% |
| code | direction_ignores_rotation | 1 | 1 | 0 | 0 | 100.0% |
| code | label_inside_plot_skipped | 1 | 1 | 0 | 0 | 100.0% |
| code | shared_edge_wrong_tolerance | 1 | 1 | 0 | 0 | 100.0% |
| data | overall | 10 | 10 | 0 | 0 | 100.0% |
| data | area_vertex | 1 | 1 | 0 | 0 | 100.0% |
| data | label_box_outside | 1 | 1 | 0 | 0 | 100.0% |
| data | north_rotation | 1 | 1 | 0 | 0 | 100.0% |
| data | off_by_one_integer | 2 | 2 | 0 | 0 | 100.0% |
| data | plot_reassigned_block | 1 | 1 | 0 | 0 | 100.0% |
| data | scale_bar_length | 1 | 1 | 0 | 0 | 100.0% |
| data | swapped_plot_labels | 1 | 1 | 0 | 0 | 100.0% |
| data | symbol_moved | 1 | 1 | 0 | 0 | 100.0% |
| data | wrong_answer_key | 1 | 1 | 0 | 0 | 100.0% |

No controlled corruption was equivalent.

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
