## Q1. Which sources and keys can Finance trust for this close?

For the 31 January 2026 close, the payment grain is one gateway attempt, identified by `(gateway_system, gateway_reference)`. Reference mappings connect processor and provider references to that key through `(from_system, from_reference)`. Processor events, refunds and settlement postings use their issuing system and business identifier, with versions tracked separately. Delivery manifests establish when each source record became available, and effective-dated terminal assignments identify the acquiring bank at the request time.

**Table 1. Source grain and scoped keys**

| Source | Row grain | Scoped key used in validation  |
| --- | --- | ---  |
| Gateway requests | One delivered payment-attempt record | gateway_system, gateway_reference  |
| Processor events | One delivered version of a processor event | processor_system, event_id, version  |
| Refund events | One delivered version of a refund fact | processor_system, refund_id, version  |
| Settlement lines | One delivered version of a provider posting | provider_system, posting_id, version  |
| Reference mappings | One delivered version of a cross-system mapping | mapping_system, mapping_id, version  |
| Terminal assignments | One effective-dated terminal assignment | terminal_system, assignment_id  |
| Delivery manifests | One source delivery declaration | source_table, delivery_id  |
| Merchant campaigns | One merchant campaign | merchant_system, campaign_id  |
| Terminal service tickets | One maintenance ticket | terminal_system, ticket_id  |

**Table 2. Raw gateway-to-reference-mapping join on system and reference, Group F full release**

| Stage | Rows | Distinct gateway keys |
| --- | ---: | ---: |
| Gateway requests before join | 2,524,750 | 2,500,000 |
| Reference mappings before join | 5,011,123 | 2,500,000 |
| Gateway left join to reference mappings | 5,060,727 | 2,500,000 |

Every gateway key matched in the raw full-release join. The output doubled the gateway row count because multiple mappings can target the same payment and the inputs contain repeated keys. Before attributing amounts, resolve eligible mappings for each source reference and check that they point to a unique gateway key at the reporting cutoff.

The cutoff check applied delivery time, effective time and highest-version selection. All eligible processor and refund references linked uniquely at C1 and C2. Settlement references without a mapping fell from 45,293 of 2,214,214 at C1 to 23,997 of 2,312,389 at C2. No eligible reference pointed to multiple gateway keys. These counts cover the full eligible history at each cutoff. Carry unmapped settlement records forward as source-only cases. [Cutoff linkage evidence](evidence/full_F/cutoff_linkage.csv)

Terminal service tickets were excluded from financial reconciliation. Joining them on scoped terminal increased 2,524,750 gateway rows to 15,148,500 rows while retaining the same 5,000 distinct terminal keys. Ticket records describe maintenance activity and carry neither a payment key nor a financial amount.

The Docker validation of all nine full-release files found no blank key components, invalid versions or missing source-manifest links. There were 24,750 repeated gateway keys with identical business payloads. Of 31,711 repeated processor event-version keys, 9,649 had conflicting payloads. For each cutoff, count identical replays once and flag eligible conflicts before using processor amounts.

All 830 full-release deliveries matched their declared row counts, including replay rows. A traceable example of a payload conflict is capture `(PR06, E000002968C1, 1)` for gateway payment `(GW06, 000002968)`. Both rows were available before C1 and report EUR 304.88 and EUR 305.63 respectively. Choosing either amount would change gross expected captures by EUR 0.75 relative to the other. Quarantine the event and retain both source row IDs. [Delivery evidence](evidence/full_F/delivery_counts.csv) · [Capture conflict evidence](evidence/full_F/capture_conflict.csv)

For D at each cutoff, 1,145 capture events retained a `not_recorded` amount, and 1,179 capture event-version keys had conflicting amounts. The invalid effective timestamp affected 9,777 CAPTURE rows in the full release, including 1,238 delivered rows attributable to D at each cutoff. These rows cannot be effective at C1 or C2. The amount and date defects had zero event overlap and affected 2,367 distinct D events at each cutoff. Keep these cases visible for investigation and hold affected closes with unresolved capture amount or version issues. [Source rule checks](evidence/full_F/data_quality_checks.csv)

Evidence is available in the [full-release validation report](evidence/full_F/validation_report.json) and [join cardinality table](evidence/full_F/join_cardinality.csv).
