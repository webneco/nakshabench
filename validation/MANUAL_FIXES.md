# Manual corrections to generated outputs

No generated map, task, answer key, or model output was edited by hand.

The frozen PNGs, scene JSON, render metadata, and `data/tasks.jsonl` are pipeline output. Answer keys come from the geometry. Rows in `results/` are the replies the adapters stored. None of those files was corrected after generation to make a score, a hash, or a figure look better.

## Review notes that are not output edits

### Short rendered edge on map-030

For [map-030](../data/images/map-030.png), all three models answered 1 to `map-030-a236ac37-adjacency_count-637`. The independent verifier confirms that plot 637 shares 201.71 m with plot 308 and 10.00 m with plot 910. The record's answer of 2 follows the geometry. On the final image, the 910 edge spans about 17 pixels beside a road junction. The models read the junction as a point contact or missed the short edge.

The current ambiguity check uses geometric metres. This edge exceeds its 8 m upper limit, so the task passed even though the rendered junction was difficult to read. A future gate should measure each counted boundary in the final image, check that the shared segment stays distinguishable from its endpoints and nearby road strokes after degradation, and send marginal segments to manual review. A proposed 20-pixel screening threshold would flag this case. Calibrate the threshold on reviewed images before enforcing it. The task and its key were left as generated.

### Other unanimous misses

| Task | Frozen image | Verified key | Image check |
| --- | --- | --- | --- |
| `map-002-7422958c-direction-894-east` | [map-002](../data/images/map-002.png) | 928 | The arrow points down-right. The adjacent parcel down-left of 894 reads `९२८`. |
| `map-034-d815e4bb-direction-188-north` | [map-034](../data/images/map-034.png) | 529 | North points up and the adjacent plot above 188 reads `५२९`. |
| `map-034-d815e4bb-direction-626-south` | [map-034](../data/images/map-034.png) | 953 | The adjacent plot below 626 reads `९५३`. |

These keys were checked and kept. They were not rewritten.

### Block-count check

Haiku, Sonnet, and Opus each scored 24/25 on block count. Their misses were on `map-015-21385095-block_count-E`, `map-014-902a95c3-block_count-B`, and `map-013-91844bfb-block_count-D`, respectively. The other two models answered each of those tasks correctly. No block-count key was changed.

## Pipeline fixes found during validation

These are code changes. They are not edits to generated outputs.

### Verifier mismatch on map-034, plot 919

Date: recorded with the frozen validation summary.

File: proposal `map-034-d815e4bb-road_access-919` in the rejection ledger. It is not an accepted task.

Reason: literal polygon-boundary intersection gives 0 m of shared frontage, so the generator answers `no`. The independent verifier answers `yes` after projecting 36.315 m of nearly coincident frontage within its 0.01 m grid tolerance. The plot segment runs from `(-47.86, 202.42)` to `(-55.08, 166.82)` and the matching road segment runs from `(-47.86, 202.43)` to `(-55.08, 166.83)`. The perpendicular separation is about 0.002 m, below one rendered pixel.

The proposal stays rejected. The answer key was not edited, and the tolerance was not loosened to force agreement. The pipeline already records the disagreement and drops the proposal.

### Scale-bar and north-arrow replay guarantees

Date: 2026-12-06.

Files: `nakshabench/qa/guarantees.py`, wired through `nakshabench/qa/replay.py`.

Reason: changing `scene.scale_m` or `scene.rotation` does not always change the recorded correct answer. Scale-length answers use the straight shared edge in metres. True-north answers use centroid bearings. Those edits would have been equivalent mutants unless render QA also checked the drawing.

The scale check allows a 4 px gap between the measured dark run and `scale_m / metres_per_pixel`. The north check requires `north_arrow_angle` to equal the negative of scene rotation, modulo 360. Both checks pass on the frozen 36 maps. A 25 percent scale change and a 90 degree rotation now fail render QA automatically. No frozen image or metadata file was edited to satisfy the checks.
