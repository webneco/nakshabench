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
| Byte-for-byte regeneration | pass, 113 matching files. |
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

On Linux with Python 3.12, a clean checkout in a path containing spaces installed the pinned requirements and ran the complete offline pipeline into empty directories. The regenerated dataset manifest and Markdown report matched the committed copies byte for byte. All 25 tests passed. Live provider accuracy remains unverified.

The pinned requirements also resolved to binary wheels for 64-bit Windows on Python 3.12 and 3.13 using pip's target-platform download check.

A clone with Git's Windows-style CRLF conversion enabled preserved the committed 192-task manifest. The repository fixes hashed text artifacts to LF across checkouts.

The supplied PowerShell 5.1 transcript records a successful native Windows offline run with Python 3.12.10. It generated 36 maps and 180 tasks, passed determinism, and scored the oracle 180/180 and random baseline 36/180. The transcript predates the expanded direction sample. The 192-task benchmark passed all 28 tests on native Windows with Python 3.12 and in the connected Linux checkout.

An independent repeat of the 192-task generation on Windows produced an identical Windows manifest. Compared with the frozen Linux dataset, it reproduced all 192 task IDs and answers and all 36 decoded map images. The encoded PNG bytes differed for all 36 maps, and the `transform` field differed in one metadata file. The live evaluation used the frozen dataset, whose 113 file hashes matched its manifest.

## Worked verifier example

The only disputed proposal in the recorded sample is `map-034-d815e4bb-road_access-919`, which asks whether plot 919 touches a road. Literal polygon-boundary intersection gives 0 m of shared frontage and the generator answers `no`. The independent verifier answers `yes` after projecting 36.315 m of nearly coincident frontage within its 0.01 m tolerance.

The plot segment runs from `(-47.86, 202.42)` to `(-55.08, 166.82)` and the matching road segment runs from `(-47.86, 202.43)` to `(-55.08, 166.83)`. Their perpendicular separation is about 0.002 m. The edges have no common line, and their separation is below a rendered pixel. This is a near-contact ambiguity at the scene precision. The proposal stays rejected, and both answers appear under `verifier_agreement.disagreement_cases` in the validation summary.
