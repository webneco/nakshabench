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

A balanced map plan varies the five knobs. A constrained sample holds family sizes and answer-position counts near uniform and covers every family at every knob level. The difficulty score averages five equally weighted values in [0, 1]. Plot count and numeral size use ordered tier ranks, rotation and script use binary indicators, and degradation uses its level divided by the maximum.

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

A separate NumPy implementation reads scene JSON and recomputes area, centroid, edge overlap, containment, and bearings. The accepted key always agrees with that computation. Pixel QA inspects pre-scan text and checks label margins, font sizes, overlaps, and symbol containment. The validation ledger records every proposed task, its rejection reason or acceptance, knob coverage, answer balance, label-area correlation, perceptual hashes, and a clean regeneration comparison.

The common prompt requests a final `ANSWER: value` line. Provider adapters keep raw responses, parsed answers, elapsed time, usage, and errors. The offline oracle checks the full path from the key through grading. Uniform chance, family-majority priors, a live question-only run, and a 30-question human audit supply reference points. A direction answer equal to the distinct page-up alternative is labelled `ignored_north`; see the denominator in the report.

## Findings and limitations

See [the measured results](../reports/summary.md) and [the validation evidence](VALIDATION.md). Live vision, blind, and human estimates are pending in the offline submission snapshot. The maps use synthetic geometry and selected scan artefacts rather than actual land records. Integer supports and choice construction give some families substantial chance accuracy. Wilson intervals treat task outcomes as independent even though tasks can share a map. The audit sample has limited precision.
