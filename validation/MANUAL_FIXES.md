# Manual review of shared failures

The released dataset and its answer key were retained. Four tasks were missed by all three vision models. The review used the frozen PNGs, scene geometry, and the independent verifier.

## Pipeline finding on short rendered edges

For [map-030](../data/images/map-030.png), all three models answered 1 to `map-030-a236ac37-adjacency_count-637`. The independent verifier confirms that plot 637 shares 201.71 m with plot 308 and 10.00 m with plot 910. The record's answer of 2 follows the geometry. On the final image, the 910 edge spans about 17 pixels beside a road junction. The models read the junction as a point contact or missed the short edge.

The current ambiguity check uses geometric metres. This edge exceeds its 8 m upper limit, so the task passed even though the rendered junction was difficult to read. A future gate should measure each counted boundary in the final image, check that the shared segment stays distinguishable from its endpoints and nearby road strokes after degradation, and send marginal segments to manual review. A proposed 20-pixel screening threshold would flag this case. Calibrate the threshold on reviewed images before enforcing it.

## Other unanimous misses

| Task | Frozen image | Verified key | Image check |
| --- | --- | --- | --- |
| `map-002-7422958c-direction-894-east` | [map-002](../data/images/map-002.png) | 928 | The arrow points down-right. The adjacent parcel down-left of 894 reads `९२८`. |
| `map-034-d815e4bb-direction-188-north` | [map-034](../data/images/map-034.png) | 529 | North points up and the adjacent plot above 188 reads `५२९`. |
| `map-034-d815e4bb-direction-626-south` | [map-034](../data/images/map-034.png) | 953 | The adjacent plot below 626 reads `९५३`. |

## Block-count check

Haiku, Sonnet, and Opus each scored 24/25. Their misses were on `map-015-21385095-block_count-E`, `map-014-902a95c3-block_count-B`, and `map-013-91844bfb-block_count-D`, respectively. The other two models answered each of those tasks correctly.
