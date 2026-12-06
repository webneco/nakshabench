# NakshaBench technical brief

NakshaBench tests map literacy with synthetic cadastral sheets and known geometry. It varies plot density, label size, north rotation, scan damage, and numeral script. The same scene provides the image and a source for two independent answer computations.

```mermaid
flowchart LR
  S[Seed and map plan] --> G[Snapped metric scene]
  G --> R[Pillow map and render evidence]
  G --> T[Geometry questions]
  G --> V[Independent numeric verifier]
  T --> V
  V --> Q[Agreement and pixel QA]
  R --> Q
  Q --> B[Balanced accepted set]
  B --> E[Model and baseline evaluation]
  B --> H[Offline human audit]
  E --> P[Report]
  H --> P
```

## Generation and variation

The generator samples a village hull and Poisson-spaced sites, then clips Lloyd-relaxed Voronoi cells to the village. It cuts seeded road bands through the plots, drops thin or tiny remnants, and snaps the partition to centimetres. Road-separated components form blocks. The renderer places upright plot numbers, inset symbols, a rotated north arrow, and a metric scale on a deterministic 1024-pixel image. Seeded blur, noise, colour, JPEG artefacts, and fold lines simulate scanning.

A balanced map plan varies the five knobs. A constrained sample reserves extra direction questions for the north diagnostic, balances answer positions, and covers every family at every knob level. The difficulty score averages five equally weighted values in [0, 1]. Plot count and numeral size use ordered tier ranks, rotation and script use binary indicators, and degradation uses its level divided by the maximum.

## Questions and ambiguity

| Family | Geometry label and eligibility |
| --- | --- |
| Symbol label | A well, temple, or school is strictly inside a single numbered plot. |
| Adjacency count | A neighbour shares at least 5 m of boundary. Edges from 2 to 8 m trigger rejection. |
| Area comparison | The area ratio must be at least 1.25. Presentation order is balanced. |
| Road access | Shared frontage must reach 5 m. Frontage from 0.5 to 8 m is rejected and yes/no is balanced. |
| Scale length | One straight shared edge reaches 40 m. Four rounded options have at least 20% spacing relative to the smaller choice. |
| True direction | A single neighbour lies within 30 degrees of the requested bearing. All others lie outside 50 degrees. |
| Block count | A marked block contains 3 to 15 numbered plots. Tasks with unlabelled members are rejected. |

## Verification and evaluation

A separate NumPy implementation reads scene JSON and recomputes area, centroid, edge overlap, containment, and bearings. The accepted key always agrees with that computation. Pixel QA inspects pre-scan text and checks label margins, font sizes, overlaps, and symbol containment. The validation ledger records every proposed task, its quality outcome, knob coverage, answer balance, label-area correlation, and perceptual hashes. Linux repeat generation was byte-identical. Windows reproduced the answers and decoded pixels and matched metadata rounded to six decimals.

The prompts request a final `ANSWER: value` line. The Anthropic runs use low effort and a 2,048-token output limit. The evaluator keeps raw responses, parsed answers, elapsed time, usage, and errors. The offline oracle checks the full path from the key through grading. The question-only comparisons include a refusals-allowed run and a prompt that requires a best guess without an image. The best-guess run has its own 220-call cap. Its analysis compares responses, analytical chance, and vision accuracy on the same questions. The repository also includes a 30-question human audit. A direction answer equal to the distinct page-up alternative is labelled `ignored_north`.

## Findings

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

The human audit is pending.
<!-- findings:end -->

[Measured results](../reports/summary.md) · [Validation evidence](VALIDATION.md)

## Limitations

The maps use synthetic geometry and selected scan artefacts. All evaluated live models are from one provider. Integer supports and choice construction give some families substantial chance accuracy. Wilson intervals treat task outcomes as independent even though tasks can share a map. The script gaps combine the two groups' Wilson intervals using [Newcombe's method](https://pubmed.ncbi.nlm.nih.gov/9595617/). The audit sample has limited precision.

### Answer-prior audit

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
