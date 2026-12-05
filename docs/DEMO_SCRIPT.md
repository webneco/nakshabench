# Two-minute demo

| Time | Screen | Narration |
| --- | --- | --- |
| 0:00-0:15 | Open a rotated Devanagari map from the sample index. | A scanned cadastral map is often an index to a land record. Reading it means finding plot labels, following boundaries, and knowing which way north points. |
| 0:15-0:35 | Run `nakshabench generate --maps 4 --tasks 14 --out "runs/demo"`. Open one generated image. | This small seeded run builds road-separated plots, then renders the map with the selected scan and numeral settings. |
| 0:35-0:52 | Open one task and its image. Trace the asked plot and edge or road. | The answer comes from metre-space geometry. This task is accepted only if it also survives the ambiguity filters and the image check. |
| 0:52-1:15 | Open the report's Validation section and show the two agreement counts, replay check, and rejection ledger. | The verifier reads scene JSON and uses an independent numerical implementation. Every accepted answer agrees, and a repeat run matches the manifest. |
| 1:15-1:43 | Show the headline table, chance marks, and an eligible rotated-direction task. | Explain the oracle and random references. If live data are available, give the matched blind gap and ignored-north count. Otherwise show how the distinct page-up answer makes that error measurable and say the live rates are pending. |
| 1:43-2:00 | Show the offline human audit and return to the map. | This is a repeatable way to test visual skills involved in land-record digitisation without exposing real villages or ownership data. |
