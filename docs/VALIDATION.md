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

See the [shared-failure review](../validation/MANUAL_FIXES.md) for the geometry checks and proposed raster edge gate.
