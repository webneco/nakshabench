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

The common prompt requests a final `ANSWER: value` line. The Anthropic runs use low effort and a 2,048-token output limit. The evaluator keeps raw responses, parsed answers, elapsed time, usage, and errors. The offline oracle checks the full path from the key through grading. Uniform chance, family-majority priors, and the live question-only run supply comparison scores. The repository also includes a 30-question human audit. A direction answer equal to the distinct page-up alternative is labelled `ignored_north`. The report gives the number of eligible direction questions.

## Findings and limitations

<!-- findings:start -->
The frozen set contains 192 tasks across 36 maps. 30 of 40 direction tasks have a visible, distinct page-up answer across 13 maps.

claude-haiku-5-5 scored 142/192 (74.0%). It selected the page-up answer on 6/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was -40.1 percentage points. Its accuracy gap versus the question-only baseline was +64.1 percentage points on 192 shared tasks.

claude-sonnet-5-5 scored 181/192 (94.3%). It selected the page-up answer on 1/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was -3.2 percentage points. Its accuracy gap versus the question-only baseline was +84.4 percentage points on 192 shared tasks.

claude-opus-5-5 scored 183/192 (95.3%). It selected the page-up answer on 0/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was -7.4 percentage points. Its accuracy gap versus the question-only baseline was +85.4 percentage points on 192 shared tasks.

blind:claude-haiku-5-5 scored 19/192 (9.9%). It selected the page-up answer on 0/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was +9.6 percentage points.

Oracle (offline key check) scored 192/192 (100.0%). It selected the page-up answer on 0/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was +0.0 percentage points.

Random (offline draw) scored 35/192 (18.2%). It selected the page-up answer on 2/30 diagnostic questions. Its Devanagari minus Latin accuracy gap was -4.8 percentage points.

Family majority (in-sample) scored 40/192 (20.8%). Its Devanagari minus Latin accuracy gap was +6.7 percentage points.

Accuracy improved at both tier transitions in 3 of 7 comparable families. Those families were adjacency count, direction, scale length.

The human audit is pending.
<!-- findings:end -->

[Measured results](../reports/summary.md) · [Validation evidence](VALIDATION.md)

The maps use synthetic geometry and selected scan artefacts. All evaluated live models are from one provider. Integer supports and choice construction give some families substantial chance accuracy. Wilson intervals treat task outcomes as independent even though tasks can share a map. The audit sample has limited precision.
