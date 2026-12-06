# Validation evidence

The master seed is 20261206. The frozen benchmark contains **192 tasks across 36 maps**.

| Check | Observed result |
| --- | --- |
| Proposal ledger | 10562 total, 192 accepted. |
| Quality rejections | 4692. |
| Passed all checks but not sampled | 260. |
| Candidates never sampled | 5418. |
| Oversampled verifier and QA pool | 576 proposals. |
| Independent verifier | 575/576 in the checked pool and 192/192 accepted. |
| Pixel QA | 452/576 in the checked pool and 192/192 accepted. |
| Rendered labels | 1079/1266 plots have labels. |
| Linux SHA-256 repeat comparison | pass, 113 matching files. |
| Image deduplication | pass, 630 pairs, minimum 10 Hamming bits. |
| Accepted duplicate tasks | 0. |
| Road-access yes rate | 50.0%, with equal yes/no counts in each six-map batch. |
| Area comparison first-listed rate | 48.0%. |
| Scale choice counts | A=6, B=6, C=7, D=6. |
| Pearson correlation of label with area | 0.0182. |
| Rotated direction questions | 75.0%, with 30 distinct page-up alternatives. |

Each accepted answer has two independent geometric computations. The second reads the saved JSON and uses shoelace moments, collinear segment overlap, and point-in-polygon tests with no GEOS, SciPy, or generator import. A disagreement on the answer or its eligibility rejects the proposal.

The render check uses supersampled label boxes, polygon margins, visible numeral height, non-empty pre-scan text, and symbol containment. Questions with unreadable plot numbers are rejected. Render metadata is saved for inspection.

The manifest covers rendered PNGs, scene JSON, render metadata, accepted tasks, and the validation ledger. The comparison covers deterministic artifacts and excludes the environment and timestamp file and the manifest itself. Byte stability was tested in repeat runs on the same Linux environment.

## Quality rejections by reason

| Reason | Count |
| --- | ---: |
| `adjacency_ambiguous` | 112 |
| `adjacency_out_of_range` | 9 |
| `area_ratio_below_minimum` | 311 |
| `block_count_out_of_range` | 40 |
| `block_marker_missing` | 12 |
| `direction_adjacency_ambiguous` | 448 |
| `direction_no_unique_neighbour` | 3272 |
| `road_contact_ambiguous` | 9 |
| `scale_edge_too_short` | 355 |
| `unlabelable_plot` | 123 |
| `verifier_mismatch` | 1 |

Quality rejections include failures of the generator filters, independent verification, and render checks. Approved candidates excluded by the final stratified draw and candidates outside the verifier and QA pool each have a separate ledger. The [full validation record](../validation/validation_summary.json) includes coverage tables, integer histograms, and per-map perceptual hashes.

## Fresh checkout

On Linux with Python 3.12, repeat generation in a clean checkout reproduced the frozen dataset byte-identically, as checked by SHA-256.

The pinned requirements also resolved to binary wheels for 64-bit Windows on Python 3.12 and 3.13 using pip's target-platform download check.

A clone with Git's Windows-style CRLF conversion enabled preserved the committed 192-task manifest. The repository fixes hashed text artifacts to LF across checkouts.

The supplied PowerShell 5.1 transcript records a successful native Windows offline run with Python 3.12.10. It generated 36 maps and 180 tasks, passed determinism, and scored the oracle 180/180 and random baseline 36/180. The transcript predates the expanded direction sample. The 192-task benchmark passed all 28 tests on native Windows with Python 3.12 and in the connected Linux checkout.

Windows reproduced all 192 task IDs and answers and all 36 decoded map images from the frozen Linux dataset. It also matched all 36 metadata records after rounding floating-point values to six decimals. PNG encoding and floating-point serialization can vary across platforms. The live evaluation used the frozen dataset, whose 113 file hashes matched its manifest.

## Worked verifier example

The only disputed proposal in the recorded sample is `map-034-d815e4bb-road_access-919`, which asks whether plot 919 touches a road. Literal polygon-boundary intersection gives 0 m of shared frontage and the generator answers `no`. The independent verifier answers `yes` after projecting 36.315 m of nearly coincident frontage within its 0.01 m tolerance.

The plot segment runs from `(-47.86, 202.42)` to `(-55.08, 166.82)` and the matching road segment runs from `(-47.86, 202.43)` to `(-55.08, 166.83)`. Their perpendicular separation is about 0.002 m. The edges have no common line, and their separation is below a rendered pixel. This is a near-contact ambiguity at the scene precision. The proposal stays rejected, and both answers appear under `verifier_agreement.disagreement_cases` in the validation summary.

## Answer-prior audit

<!-- answer-priors:start -->
The majority baseline chooses the first-listed plot for area comparison and uses the in-sample mode for families with non-plot-ID answers. * Not applicable for symbol label and direction because plot IDs are local to each map.

| Family | Analytical chance | Majority (in-sample) | Best-guess blind |
| --- | --- | --- | --- |
| label_symbol | 4.7% | Not applicable* | 0/26 (0.0%) |
| adjacency_count | 11.1% | 11/25 (44.0%) | 11/25 (44.0%) |
| area_compare | 50.0% | 12/25 (48.0%) | 13/25 (52.0%) |
| road_access | 50.0% | 13/26 (50.0%) | 13/26 (50.0%) |
| scale_length | 50.0% (middle-rank pick) | 7/25 (28.0%) | 9/25 (36.0%) |
| direction | 4.7% | Not applicable* | 0/40 (0.0%) |
| block_count | 7.7% | 5/25 (20.0%) | 2/25 (8.0%) |

The correct scale length always occupies one of the two middle numerical ranks. Choosing uniformly between them gives a 50% effective guessing floor for scale length.

| Family | Tasks | Answer counts | Majority prediction |
| --- | --- | --- | --- |
| label_symbol | 26 | 26=1, 45=1, 57=1, 84=1, 209=1, 228=1, 390=1, 430=1, 502=1, 511=1, 560=1, 605=1, 609=1, 644=1, 651=1, 666=1, 738=1, 806=1, 834=1, 856=1, 887=1, 909=1, 954=1, 970=1, 978=1, 990=1 | Not applicable* |
| adjacency_count | 25 | 1=0, 2=7, 3=11, 4=6, 5=1, 6=0, 7=0, 8=0, 9=0 | 3 |
| area_compare | 25 | 19=1, 137=1, 195=1, 218=1, 224=1, 337=1, 382=1, 440=1, 450=1, 493=1, 498=1, 562=1, 569=1, 597=1, 611=1, 646=1, 651=1, 691=1, 697=1, 718=1, 759=1, 887=1, 954=1, 971=1, 999=1 | First-listed plot |
| road_access | 26 | no=13, yes=13 | no |
| scale_length | 25 | A=6, B=6, C=7, D=6 | C |
| direction | 40 | 29=1, 63=1, 84=1, 88=1, 91=1, 96=1, 97=1, 116=1, 126=1, 158=1, 160=2, 188=1, 289=1, 337=1, 354=1, 421=1, 443=1, 529=1, 533=1, 542=1, 572=1, 573=1, 594=1, 623=1, 637=1, 639=1, 674=1, 696=1, 712=1, 741=1, 814=1, 836=1, 864=1, 866=1, 895=1, 928=1, 953=1, 957=1, 978=1 | Not applicable* |
| block_count | 25 | 3=4, 4=4, 5=4, 6=5, 7=2, 8=2, 10=2, 12=2 | 6 |

Blind adjacency accuracy (44.0%) exceeds uniform chance (11.1%). The accepted Voronoi adjacency questions concentrate neighbour counts around a few values, so the in-sample majority gives a better comparison for an answer prior. The blind model guessed 3 on 13 tasks, 4 on 12 tasks. The majority always answers 3 and achieves 11/25 (44.0%). The blind accuracy falls within its 95% Wilson CI (26.7% to 62.9%).

| Correct value's numerical rank | Tasks |
| --- | --- |
| 1st (smallest) | 0/25 (0.0%) |
| 2nd | 11/25 (44.0%) |
| 3rd | 14/25 (56.0%) |
| 4th (largest) | 0/25 (0.0%) |

The correct scale length has a middle numerical rank in 25/25 tasks (100.0%), versus 50% under uniform ranks. This is a known answer-prior bias. The configured factor pool has fewer than three factors on each side of the correct factor, so a four-choice question forces a middle rank.

For a future version, rebalance adjacency answers during stratified sampling and draw distractor factors so the correct numerical rank is uniform across the four options.
<!-- answer-priors:end -->

## Manual review

See [MANUAL_FIXES.md](../validation/MANUAL_FIXES.md). No generated map, task, answer key, or model output was edited by hand. That file separates those review notes from pipeline fixes, including the map-034 plot 919 verifier mismatch and the 2026-12-06 scale-bar and north-arrow guarantees.

## Mutation testing

`nakshabench mutate` wrote [mutation_report.json](../validation/mutation_report.json). Status: pass. No mutant was equivalent, so none was excluded from the rate. A mutant counts as detected only when the verifier answer, the page-up answer, the recorded key, or a render guarantee actually changes and the check fails. A code mutant counts as detected only when its intended guard test fails.

| Part | Type | Mutants | Detected | Survived | Equivalent excluded | Detection rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| data | overall | 10 | 10 | 0 | 0 | 100% |
| data | wrong_answer_key | 1 | 1 | 0 | 0 | 100% |
| data | off_by_one_integer | 2 | 2 | 0 | 0 | 100% |
| data | swapped_plot_labels | 1 | 1 | 0 | 0 | 100% |
| data | label_box_outside | 1 | 1 | 0 | 0 | 100% |
| data | symbol_moved | 1 | 1 | 0 | 0 | 100% |
| data | plot_reassigned_block | 1 | 1 | 0 | 0 | 100% |
| data | scale_bar_length | 1 | 1 | 0 | 0 | 100% |
| data | north_rotation | 1 | 1 | 0 | 0 | 100% |
| data | area_vertex | 1 | 1 | 0 | 0 | 100% |
| code | overall | 6 | 6 | 0 | 0 | 100% |
| code | area_compare_reversed | 1 | 1 | 0 | 0 | 100% |
| code | adjacency_corner_touch | 1 | 1 | 0 | 0 | 100% |
| code | direction_ignores_rotation | 1 | 1 | 0 | 0 | 100% |
| code | block_count_off_by_one | 1 | 1 | 0 | 0 | 100% |
| code | label_inside_plot_skipped | 1 | 1 | 0 | 0 | 100% |
| code | shared_edge_wrong_tolerance | 1 | 1 | 0 | 0 | 100% |

The two integer mutants add one to an adjacency count and one to a block count. The area mutant moves one outer-ring vertex of the smaller plot until the verified larger plot changes. The scale and north mutants change the scene and are caught by the render guarantees, not by rewriting the key. The same table is rendered in [report.html](../reports/report.html).

## Recorded model failures

The report gallery holds 12 live vision failures from `reports/metrics.json` field `failure_examples`. Image paths below are relative to the repository. The correct answer is the frozen key. The model answer and error type are the recorded parse.

| Model | Image | Question | Correct | Model answer | Error type |
| --- | --- | --- | --- | --- | --- |
| claude-haiku-5-5 | [data/images/map-002.png](../data/images/map-002.png) | Using the north arrow, which plot directly adjacent to plot 693 lies to its west? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 895 | 894 | ignored_north |
| claude-opus-5-5 | [data/images/map-028.png](../data/images/map-028.png) | Does plot 251 touch a road? Plot numbers on the map are written in Devanagari numerals. Reply with only yes or no. | no | yes | other |
| claude-sonnet-5-5 | [data/images/map-010.png](../data/images/map-010.png) | Using the scale bar, approximately how long is the straight boundary shared by plot 148 and plot 957? A) 95 m, B) 35 m, C) 45 m, D) 65 m. Reply with only the letter A, B, C, or D. | C | B | other |
| claude-haiku-5-5 | [data/images/map-006.png](../data/images/map-006.png) | How many other plots share a boundary with plot 107? Reply with only a whole number. | 2 | 4 | other |
| claude-opus-5-5 | [data/images/map-028.png](../data/images/map-028.png) | What is the plot number of the plot that contains the well symbol? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 209 | 201 | wrong_script_read |
| claude-sonnet-5-5 | [data/images/map-014.png](../data/images/map-014.png) | How many plots are in block B? Reply with only a whole number. | 6 | 7 | off_by_one |
| claude-haiku-5-5 | [data/images/map-019.png](../data/images/map-019.png) | Which plot has the larger area, plot 887 or plot 864? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 887 | 864 | other |
| claude-sonnet-5-5 | [data/images/map-002.png](../data/images/map-002.png) | Using the north arrow, which plot directly adjacent to plot 894 lies to its east? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 928 | 128 | wrong_script_read |
| claude-haiku-5-5 | [data/images/map-005.png](../data/images/map-005.png) | Does plot 186 touch a road? Plot numbers on the map are written in Devanagari numerals. Reply with only yes or no. | no | yes | other |
| claude-sonnet-5-5 | [data/images/map-022.png](../data/images/map-022.png) | Using the scale bar, approximately how long is the straight boundary shared by plot 206 and plot 498? A) 40 m, B) 80 m, C) 110 m, D) 55 m. Reply with only the letter A, B, C, or D. | D | B | other |
| claude-opus-5-5 | [data/images/map-030.png](../data/images/map-030.png) | How many other plots share a boundary with plot 637? Plot numbers on the map are written in Devanagari numerals. Reply with only a whole number. | 2 | 1 | off_by_one |
| claude-haiku-5-5 | [data/images/map-007.png](../data/images/map-007.png) | What is the plot number of the plot that contains the temple symbol? Plot numbers on the map are written in Devanagari numerals. Reply with only the plot number. | 651 | 649 | other |

Task IDs, in the same order: `map-002-7422958c-direction-693-west`, `map-028-281826a7-road_access-251`, `map-010-2cb70ad1-scale_length-148-957`, `map-006-81d7977f-adjacency_count-107`, `map-028-281826a7-label_symbol-well`, `map-014-902a95c3-block_count-B`, `map-019-467ee194-area_compare-864-887`, `map-002-7422958c-direction-894-east`, `map-005-626c478c-road_access-186`, `map-022-fb092cc0-scale_length-206-498`, `map-030-a236ac37-adjacency_count-637`, `map-007-27289965-label_symbol-temple`.

## Human audit

A complete 30-question offline audit was scored against the frozen task set (`tasks_sha256` `1334e7e3ad0a9f3a85c164c68afd41f3c1216e68b54500a82e017929a7059fda`). The result is **24/30, 80.0%** (95% Wilson CI 62.7% to 90.5%). The scored record is [human_audit.json](../validation/human_audit.json).

| Family | Human score |
| --- | ---: |
| label_symbol | 4/4 |
| block_count | 4/4 |
| road_access | 4/4 |
| area_compare | 5/5 |
| adjacency_count | 3/4 |
| direction | 4/5 |
| scale_length | 0/4 |
| **Total** | **24/30** |

The six misses, grouped by family, were:

| Family | Task | Correct | Human answer |
| --- | --- | --- | --- |
| direction | `map-029-cad888b2-direction-717-east` | 741 | 569 |
| adjacency_count | `map-031-2a563938-adjacency_count-30` | 4 | 6 |
| scale_length | `map-016-7da3e686-scale_length-279-618` | C | B |
| scale_length | `map-013-91844bfb-scale_length-886-972` | C | D |
| scale_length | `map-034-d815e4bb-scale_length-188-529` | D | C |
| scale_length | `map-029-cad888b2-scale_length-856-987` | C | B |

The only map-030 item in the sample was `map-030-a236ac37-block_count-F`, which the human answered correctly (3). The known hard edge case `map-030-a236ac37-adjacency_count-637` (key 2; Sonnet and Opus both answered 1) was not in the 30-question sample and was not human-audited.

Claude Opus 5.5 (`claude-opus-5-5`) answered all 6 human-missed tasks correctly, so the misses are human error, not key errors.

On `map-029-cad888b2-direction-717-east`, the human answered 569. That equals the task's naive (page-up) answer: the same rotated-north error the models make.

On map-013 the drawn 50 m bar is 48 px, matching 50 / 1.0666 m per px = 46.9 px, so the render matches the geometry. On 3 of 4 scale-length misses the human chose about 2x the key, consistent with reading each half of the bar (the middle tick is unlabelled) as 50 m. Future fix: label the middle tick or remove it.
