# Evals

Local gold JSON scored without a hosted eval platform (no RAGAS) and without a live LLM.
Slices are reported separately; there is no single accuracy headline.

## hello

| id | source | item P | item R | item F1 | connector F1 | rectangles | extras | missing | chip | spoken | desc | icon |
|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|
| hello | gold | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | — | — | 1.00 | 1.00 | 1.00 | 1.00 |

## surgical

| id | source | item P | item R | item F1 | connector F1 | rectangles | extras | missing | chip | spoken | desc | icon |
|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|
| surgical-web-api-postgres | gold | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | — | — | 1.00 | 1.00 | 1.00 | 1.00 |
| live-surgical-dump | live-dump | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | — | — | 1.00 | 1.00 | 1.00 | 1.00 |

## architecture

| id | source | item P | item R | item F1 | connector F1 | rectangles | extras | missing | chip | spoken | desc | icon |
|---|---|---:|---:|---:|---:|---:|---|---|---:|---:|---:|---:|
| architecture-missing-edges | gold | 1.00 | 1.00 | 1.00 | 0.50 | 1.00 | replace_diagram | add_item, add_rectangle, connect | 1.00 | 1.00 | 1.00 | 1.00 |

Architecture fixture `architecture-missing-edges` is a negative connector case: 11 items / 1 edge vs gold ≥3 edges must fail connector F1.

Architecture live rows are scored on constraints (placement, zones, forbidden cloud, spoken ⊆ board), not item F1 against a frozen CloudFront+RDS list.

DeepEval task/conversation metrics: `make eval-deepeval` and `docs/qa-reports/deepeval.md`. They do not replace this geometry table.

Live OpenCode scoring is `make eval-live N=20`. It exits 2 if `OPENCODE_KEY` is missing and does not stub live rows.
