## Q1. Which sources and keys can Finance trust for this close?

Finance identifies each payment attempt by its scoped gateway key. Reference mappings link source movements to that key, delivery manifests establish availability, and terminal assignments identify the acquiring bank at the request time.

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

**Table 2. Raw settlement-to-mapping inner joins, Group F full release**

| Stage | Rows | Distinct posting keys | Distinct gateway keys |
| --- | ---: | ---: | ---: |
| Settlement input | 2,892,240 | 2,864,519 | — |
| Mapping input | 5,011,123 | — | 2,500,000 |
| Join on system and reference | 2,868,045 | 2,840,522 | 2,312,420 |
| Join on reference only | 28,939,724 | 2,859,519 | 2,499,995 |

Dropping the namespace produces 26,071,679 cross-system pairs. This represents 90.09% of the reference-only result and can attribute a posting to the wrong payment. Use the scoped source key and resolve eligible mapping versions before assigning amounts. These raw counts include replays and versions. [Namespace join evidence](evidence/full_F/namespace_join.csv)

**Source exclusions.** Exclude merchant campaigns and maintenance tickets because they carry neither a payment key nor a financial amount. Joining active campaigns on scoped merchant increased 2,500,000 payment rows to 7,500,000. Using merchant ID alone produced 37,500,000 rows (15×). The scoped-terminal ticket join produced 15,148,500 rows from 2,524,750 raw gateway rows. [Campaign evidence](evidence/full_F/campaign_join.csv) · [Ticket evidence](evidence/full_F/join_cardinality.csv)

**Data quality and close policy.** For D at each cutoff, 1,145 capture events had an unresolved `not_recorded` amount and 1,238 delivered capture rows had an invalid effective timestamp. The latter cannot be effective at either cutoff. Count identical replays once and preserve unresolved records for investigation and HOLD. For example, capture `(PR06, E000002968C1, 1)` for payment `(GW06, 000002968)` reports EUR 304.88 and EUR 305.63 at the same version. Quarantine the event and retain both source row IDs. [Rule checks](evidence/full_F/data_quality_checks.csv) · [Capture trace](evidence/full_F/capture_conflict.csv)
