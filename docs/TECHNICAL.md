# NakshaBench technical brief

## 1. Problem and practical impact

A scanned village map is often the picture that ties an Indian land record to a plot. A reader has to find a plot number, see whether that plot meets a road, compare areas, follow a north arrow, and read a scale. Those sheets are often rotated, faded, or numbered in Devanagari. A wrong read sends a digitisation system to the wrong parcel.

NakshaBench builds fictional cadastral sheets with known geometry and asks seven visual questions. It does not use real scans and it carries no ownership or legal claim. The point is to measure map reading under controlled density, label size, rotation, scan damage, and numeral script, with an answer that does not come from a model.

## 2. Architecture

```mermaid
flowchart LR
  G[Generate] --> R[Render]
  G --> F[Task families]
  F --> V[Verifier]
  R --> Q[Render QA]
  V --> Q
  Q --> M[Mutation testing]
  Q --> E[Evaluation]
  E --> P[Report]
  M --> P
```

Generate builds a snapped metric scene from the master seed. Render draws a 1024-pixel sheet with the bundled fonts, upright labels, symbols, a north arrow, and a scale bar. Task families propose questions from that scene. The verifier recomputes each answer from the saved JSON. Render QA checks pixels and the scale and north guarantees. Accepted tasks go to evaluation. Mutation testing corrupts accepted tasks and the checker code. The report reads recorded results and does not call a model.

## 3. Design decisions

- Two geometry stacks compute every answer. The generator uses Shapely. The verifier uses NumPy only and does not import the generator. A disagreement rejects the proposal.
- Near-threshold contacts are rejected instead of adjudicated. Adjacency and road access need 5 m. Shorter contacts inside the ambiguous bands are dropped.
- A constrained sample hits the family totals, balances yes/no and choice letters, and covers every family at every knob level. Direction is reserved at 40 of 192 tasks so ignored-north has support.
- Scale-length keys use one straight shared edge. The drawn bar is a separate guarantee, because editing `scale_m` does not change that edge.
- True-north keys use centroid bearings. The page-up alternative adds scene rotation. The drawn arrow must match the negative of that rotation.
- Fonts ship in `fonts/`. The renderer never asks the operating system for a font.
- The judge command is `nakshabench selftest`. It regenerates the benchmark, checks Linux SHA-256 hashes, replays the verifier and QA, runs mutation testing, scores the oracle and random adapters, rebuilds the report from recorded results, and runs pytest. It makes no network call.
- Live calls store the attempt before dispatch, disable SDK retries, and share a 400-call cap per model for vision and the refusals-allowed blind run. Best-guess uses a separate 220-call cap.

## 4. Core assumptions

- Scene metres are the ground truth. No model writes or adjusts an answer key.
- A corner touch is not a shared edge. Overlap must be longer than the 0.01 m grid.
- Block membership is the set of plot interiors inside the block polygon. A stored member list that disagrees is not a count.
- A label that fails the pixel check, or a symbol that leaves its host plot, makes the proposal ineligible.
- Linux SHA-256 byte identity is the release contract for the frozen files. Windows is checked on task IDs, answers, decoded pixels, and metadata rounded to six decimals. PNG bytes and float text can differ across platforms.
- Each scored item is one image plus one question. Wilson intervals treat items as independent even when they share a map.
- The three evaluated model IDs are the ones in `temperature_zero_exceptions`. The client omits temperature for them. Effort is `low` and the output limit is 2048 tokens.

## 5. Reused components

Direct pins in `requirements.txt`. Licenses are the installed package metadata. `constraints-docker.txt` locks the Linux amd64 closure used in the image.

| Package | Version | License metadata |
| --- | --- | --- |
| numpy | 2.2.6 | BSD License classifier |
| scipy | 1.15.3 | BSD License classifier |
| shapely | 2.1.1 | BSD-3-Clause |
| pillow | 11.2.1 | MIT-CMU |
| typer | 0.16.0 | MIT |
| pydantic | 2.11.7 | MIT |
| PyYAML | 6.0.2 | MIT |
| matplotlib | 3.10.3 | Matplotlib license agreement, PSF classifier |
| ImageHash | 4.3.2 | 2-clause BSD |
| tqdm | 4.67.1 | MPL-2.0 AND MIT |
| python-dotenv | 1.1.0 | BSD-3-Clause |
| pytest | 8.4.1 | MIT |
| google-genai | 1.25.0 | Apache-2.0 |
| openai | 1.93.0 | Apache-2.0 |
| anthropic | 0.57.1 | MIT |

Noto Sans and Noto Sans Devanagari, files `fonts/NotoSans-Regular.ttf` and `fonts/NotoSansDevanagari-Regular.ttf`, are used for Latin and Devanagari numerals. Copyright 2022 The Noto Project Authors. Both are under the SIL Open Font License 1.1 in `fonts/LICENSES/`.

The image base is the official `python:3.11-slim-bookworm`. The pinned index digest is `sha256:ef56ae98435cc40d8a27020b0b32a9941515acd5840f0fba34858bb34dd362d1`. The linux/amd64 manifest is `sha256:0f6686ddd2ccdb042d2b5b15f1cc6f015b2fdf5dc159fcccd9d4ad9d70904898`.

## 6. Model choices and why

The scored live models are `claude-haiku-5-5`, `claude-sonnet-5-5`, and `claude-opus-5-5`, listed in `config/default.yaml`. One provider and one effort setting keep the comparison on the map task rather than on a mix of vendors and reasoning budgets. Effort is `low`. Max output tokens are 2048. Temperature is omitted for these three IDs because they are listed in `temperature_zero_exceptions`. The client does not send temperature 0 for them. It sends `extra_body.output_config.effort = low`.

Vision uses prompt file `config/prompts/v1.txt` (`prompt_version: v1`). The blind baseline uses `config/prompts/blind-guess-v1.txt` and the same haiku model, with no image. Two blind modes are recorded: refusals allowed, which shares the 400-call cap with vision, and best-guess, which has its own 220-call cap. Offline oracle and random adapters check the grader without a network call. The random adapter draws from the task's valid answers with a seed-derived RNG.

Recorded usage from `results/`, via the same summary the selftest writes:

| Model | API calls | Cached calls | Input tokens | Output tokens | Estimated cost |
| --- | ---: | ---: | ---: | ---: | --- |
| claude-haiku-5-5 | 576 | 21 | 328896 | 144692 | null |
| claude-opus-5-5 | 192 | 5 | 283904 | 43945 | null |
| claude-sonnet-5-5 | 192 | 5 | 283904 | 44134 | null |

The total is 960 API calls and 31 cached calls. Cost is null because `token_prices` is unset. Tokens count each saved provider response once. Haiku is both a vision model and `blind_model`, so its attempt count includes the question-only runs. The offline image selftest, recorded in `validation/run_metrics.json`, took 16.748 s to generate, 0.074 s to hash, 0.873 s to verify, 10.281 s to mutate, 1.976 s for the mock adapters, 3.228 s to rebuild the report, and 63.650 s for pytest. It made 0 API calls.

## 7. Task variation strategy

Seven families: label_symbol (26), adjacency_count (25), area_compare (25), road_access (26), scale_length (25), direction (40), block_count (25). Five knobs: plot-count tier (easy, medium, hard), label-size tier (large, medium, small), rotation (none or rotated), degradation (0, 1, 2, 3), and script (latin or devanagari). The sampler is stratified. The full cross-tab is `balance.family_by_knob` in `validation/validation_summary.json`. Every family appears at every knob level.

| Family | Tasks | Latin | Devanagari | Unrotated | Rotated |
| --- | ---: | ---: | ---: | ---: | ---: |
| label_symbol | 26 | 13 | 13 | 13 | 13 |
| adjacency_count | 25 | 13 | 12 | 13 | 12 |
| area_compare | 25 | 13 | 12 | 13 | 12 |
| road_access | 26 | 13 | 13 | 13 | 13 |
| scale_length | 25 | 12 | 13 | 12 | 13 |
| direction | 40 | 20 | 20 | 10 | 30 |
| block_count | 25 | 13 | 12 | 12 | 13 |

Direction is the knob that is not split near half: 30 of 40 are rotated, and 30 of 40 have a distinct page-up answer. Degradation is 10 tasks at each level for direction and 5 to 7 elsewhere. The smallest family-by-knob cells are 5: block_count on hard plots, block_count at degradation 1, and block_count with large labels.

## 8. Validation design

The verifier reads saved JSON and uses shoelace area, collinear overlap, and point-in-polygon. In the oversampled pool it agreed on 575/576 proposals. The one disagreement, map-034 plot 919, stays rejected. All 192 accepted tasks agree.

Render QA checks label boxes, font size, dark pixels, overlaps, and symbol containment. It passed 452/576 pool proposals and 192/192 accepted tasks. Ambiguity filters reject short or borderline edges, weak area ratios, missing labels, and direction ties. The ledger counts are in [VALIDATION.md](VALIDATION.md). Road access is 50.0% yes with equal counts in each six-map batch. Area comparison lists the first plot 48.0% of the time. Scale letters are A=6, B=6, C=7, D=6. Label-area Pearson r is 0.0182. Image hashes have a minimum of 10 Hamming bits over 630 pairs. Accepted duplicate tasks are 0.

Linux repeat generation matched 113 SHA-256 files. Windows matched task IDs, answers, decoded pixels, and metadata rounded to six decimals. PNG bytes are not part of the Windows contract.

Mutation testing on the accepted set detected 10/10 data mutants and 6/6 code mutants. Survived: 0. Equivalent excluded: 0. Detection rate: 1.0 on both parts. Details and the 12 recorded failures are in [VALIDATION.md](VALIDATION.md).

## 9. Findings on model strengths and weaknesses

The paragraphs in this section are regenerated from `reports/metrics.json`. A gap is stated only when the recorded interval excludes zero. Models whose recorded intervals overlap are not ranked against each other.

<!-- findings:start -->
The frozen set contains 192 tasks across 36 maps. 30 of 40 direction tasks have a visible, distinct page-up answer across 13 maps.

claude-haiku-5-5 scored 142/192 (74.0%). It selected the page-up answer on 6/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was -40.1 percentage points (95% CI -50.6 to -28.4). Its accuracy gap versus the refusals-allowed blind baseline was +64.1 percentage points on 192 shared tasks. Its accuracy gap versus the best-guess blind baseline was +49.0 percentage points on 192 shared tasks.

claude-sonnet-5-5 scored 181/192 (94.3%). It selected the page-up answer on 1/30 diagnostic questions. Its Devanagari minus Latin 95% CI was -10.7 to +3.8 percentage points. Its accuracy gap versus the refusals-allowed blind baseline was +84.4 percentage points on 192 shared tasks. Its accuracy gap versus the best-guess blind baseline was +69.3 percentage points on 192 shared tasks.

claude-opus-5-5 scored 183/192 (95.3%). It selected the page-up answer on 0/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was -7.4 percentage points (95% CI -14.8 to -1.2). Its accuracy gap versus the refusals-allowed blind baseline was +85.4 percentage points on 192 shared tasks. Its accuracy gap versus the best-guess blind baseline was +70.3 percentage points on 192 shared tasks.

Blind (best guess) - claude-haiku-5-5 scored 48/192 (25.0%). It selected the page-up answer on 1/30 diagnostic questions. Its Devanagari minus Latin 95% CI was -23.8 to +0.3 percentage points.

Blind (refusals allowed) - claude-haiku-5-5 scored 19/192 (9.9%). It selected the page-up answer on 0/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was +9.6 percentage points (95% CI +1.0 to +18.6).

Oracle (offline key check) scored 192/192 (100.0%). It selected the page-up answer on 0/30 diagnostic questions. Its Devanagari minus Latin 95% CI was -3.9 to +3.8 percentage points.

Random (offline draw) scored 35/192 (18.2%). It selected the page-up answer on 2/30 diagnostic questions. Its Devanagari minus Latin 95% CI was -15.7 to +6.2 percentage points.

Family majority (in-sample) scored 48/126 (38.1%). Its Devanagari minus Latin 95% CI was -12.3 to +20.8 percentage points.

Overall accuracy intervals for claude-sonnet-5-5 and claude-opus-5-5 overlap. The Devanagari gap intervals for claude-sonnet-5-5 and claude-opus-5-5 overlap.

The 95% Devanagari minus Latin interval for claude-opus-5-5 excludes zero. Devanagari maps accounted for 8 of its 9 scored errors.

The 95% Devanagari minus Latin interval for claude-sonnet-5-5 includes zero. The direction of its script gap is uncertain.

Blind adjacency accuracy (44.0%) exceeds uniform chance (11.1%). The accepted Voronoi adjacency questions concentrate neighbour counts around a few values, so the in-sample majority gives a better comparison for an answer prior. The blind model guessed 3 on 13 tasks, 4 on 12 tasks. The majority always answers 3 and achieves 11/25 (44.0%). The blind accuracy falls within its 95% Wilson CI (26.7% to 62.9%).

claude-opus-5-5 had 9 scored failures across adjacency count (1), block count (1), direction (4), label symbol (1), road access (1), scale length (1).

claude-sonnet-5-5 had 11 scored failures across adjacency count (3), block count (1), direction (5), scale length (2).

The human audit scored 80.0% (62.7% to 90.5%).
<!-- findings:end -->

Haiku's weak cells in the headline table are direction at 52.5% and ignored-north at 6/30. Sonnet and Opus both clear 94% overall. Their intervals overlap, so this report does not claim one is more accurate. Direction remains the weakest family for all three vision models in that table (52.5%, 87.5%, 90.0%). Block count is 96.0% for each of them.

## 10. Limitations

All live models are from one provider. The maps are synthetic, with seeded blur, noise, colour shift, JPEG, and fold lines, not photographs of filed village maps. Sonnet and Opus both sit high enough that their overall intervals overlap, so the set has a ceiling for separating the largest models. The evaluated setting is low effort. A higher effort budget was not measured.

Integer ranges and the four-choice scale construction leave substantial chance accuracy. The correct scale length is always one of the two middle ranks (25/25). The correct scale option can be inferred from the option ratios (only the correct value has ratios of 0.5, 0.7, 1.4 or 2.0 to the others). Future fix: draw distractors at random distances from the true value. Wilson intervals ignore map-level clustering. The human audit scored 24/30, 80.0% (95% Wilson CI 62.7% to 90.5%). All four scale-length items in that sample were missed. The known hard edge case `map-030-a236ac37-adjacency_count-637` (key 2; Sonnet and Opus both answered 1) was not in the 30-question sample and was not human-audited. The only map-030 item in the sample, `map-030-a236ac37-block_count-F`, was answered correctly. The image selftest passed 39 tests and skipped 1, the git-history check, because the image does not contain `.git`.

<!-- answer-priors:start -->
Accepted adjacency answer counts are 1=0, 2=7, 3=11, 4=6, 5=1, 6=0, 7=0, 8=0, 9=0.

| Correct value's numerical rank | Tasks |
| --- | --- |
| 1st (smallest) | 0/25 (0.0%) |
| 2nd | 11/25 (44.0%) |
| 3rd | 14/25 (56.0%) |
| 4th (largest) | 0/25 (0.0%) |

The correct scale length has a middle numerical rank in 25/25 tasks (100.0%), versus 50% under uniform ranks. This is a known answer-prior bias. The configured factor pool has fewer than three factors on each side of the correct factor, so a four-choice question forces a middle rank.

The correct scale length always occupies one of the two middle numerical ranks. Choosing uniformly between them gives a 50% effective guessing floor for scale length.

For a future version, rebalance adjacency answers during stratified sampling and draw distractor factors so the correct numerical rank is uniform across the four options.
<!-- answer-priors:end -->

## 11. Tools and models declaration

The pipeline was developed with OpenAI ChatGPT Codex. The evaluated models are the Claude models in `config/default.yaml`: `claude-haiku-5-5`, `claude-sonnet-5-5`, and `claude-opus-5-5`. Recorded live results use the Anthropic adapter only. The Gemini and OpenAI-compatible adapters are in the package and were not used for the frozen scores. Oracle and random are local code. No model produced or edited an answer key.

Other tools used to build and check the submission: Python 3.11 in the Docker image, Python 3.12 and 3.13 on the development machines, pytest, Docker, and Git. The report, the mutation report, and the validation summary are generated by this repository.
