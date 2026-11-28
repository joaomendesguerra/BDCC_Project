# Q1 validator run log

This audit reran the existing Docker profiler on both Group F extracts. The run used nine input CSVs per extract. The first full-release container was stopped when the workspace lacked space for the SQLite scratch database. Its exit code records the interruption. The repeat used a temporary Docker filesystem in memory and the same validator code. Exit code 0 here indicates execution succeeded. Rule findings are reported inside the JSON.

## Input integrity and first execution

The first log lines came from `date -u +%FT%TZ`, `git rev-parse HEAD` and `sha256sum data/{development_F,full_F}/*.csv`.

```text
2026-11-28T19:34:24Z
8df907e005d5e0cbd7772dea8b35c6eed7f86a8e
145af3dea306dd481394885c81710b9892634dbdd7a3316b39df6da2638f876c  data/development_F/delivery_manifests.csv
6a7e2885712dea2bcab089cfaeaffc780d21c2b376bf5a1e7b43d2e466035af0  data/development_F/gateway_requests.csv
186c484e7fe9588e98cbdf5b18cc3d018e5faea855aa8e23909c3df4f675529a  data/development_F/merchant_campaigns.csv
558595f0d85e394c600e0d3acafc15420230b13955e7b4267aff2043d4f6f861  data/development_F/processor_events.csv
9f45cff9cdab8570acb4cfe3e2441ae63e21bdb0bab1f94caf2f909deae057c2  data/development_F/reference_mappings.csv
251bb91655b3e4e244f51cd5ea5af6e621ce8704d6b48cb611e7b525b35a5cbc  data/development_F/refund_events.csv
22f0536a138e13bb5b905b34c30924f3468a8b6662648e745e5f6fc2389e2478  data/development_F/settlement_lines.csv
d05549c1ac1b63d794198e3b94798b46303ac1580bd1eee71d10d46de717b1e9  data/development_F/terminal_assignments.csv
e348b331fc6482ab26cf5ee6c80746942f58d227b5b832151b88e6577d7d49de  data/development_F/terminal_service_tickets.csv
5a369917668175f57ce61f8fdd408a81a0a7c240553be66a1c6b535f568d044e  data/full_F/delivery_manifests.csv
760484d4478c79959944e953e14b4681a0b2221402f44e320a233b2cc2038554  data/full_F/gateway_requests.csv
186c484e7fe9588e98cbdf5b18cc3d018e5faea855aa8e23909c3df4f675529a  data/full_F/merchant_campaigns.csv
530c7414f11c144b3442dc80a4a59edb3830722ae497ed3e580034e88b531f2b  data/full_F/processor_events.csv
e1a0e83dacb7799c813e32d1cbe3cc9e20ff698ecd11ba2a8374d96e6daa8cef  data/full_F/reference_mappings.csv
8175a55f94b7278697034b3fae0453bf0b136740df09aecafa6c34130c6caf94  data/full_F/refund_events.csv
5de241ec4b7f12eef852233616fa73a845678c29e1815bb72727dcd83bc2100f  data/full_F/settlement_lines.csv
d05549c1ac1b63d794198e3b94798b46303ac1580bd1eee71d10d46de717b1e9  data/full_F/terminal_assignments.csv
e348b331fc6482ab26cf5ee6c80746942f58d227b5b832151b88e6577d7d49de  data/full_F/terminal_service_tickets.csv
COMMAND: bash validation/run_validation.sh data/development_F q1-output/development_F
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 164B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/python:3.12-slim
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [1/3] FROM docker.io/library/python:3.12-slim
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 6.05kB done
#5 DONE 0.0s

#6 [2/3] WORKDIR /app
#6 CACHED

#7 [3/3] COPY --chmod=644 profile.py .
#7 CACHED

#8 exporting to image
#8 exporting layers done
#8 writing image sha256:b6d0a2a0fac91606b2028743842a8d3cec2fa0afbd0df7ba3137b49a314cdc51 done
#8 naming to docker.io/library/bdcc-q1-validator done
#8 DONE 0.0s
EXIT: 0
right_source,stage,rows,distinct_join_keys
reference_mappings,left_before,10104,10000
reference_mappings,right_before,20012,10000
reference_mappings,inner_join,20220,10000
reference_mappings,left_join,20220,10000
terminal_service_tickets,left_before,10104,4312
terminal_service_tickets,right_before,30000,5000
terminal_service_tickets,inner_join,60624,4312
terminal_service_tickets,left_join,60624,4312
COMMAND: bash validation/run_validation.sh data/full_F q1-output/full_F
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 164B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/python:3.12-slim
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [1/3] FROM docker.io/library/python:3.12-slim
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 32B done
#5 DONE 0.0s

#6 [2/3] WORKDIR /app
#6 CACHED

#7 [3/3] COPY --chmod=644 profile.py .
#7 CACHED

#8 exporting to image
#8 exporting layers done
#8 writing image sha256:b6d0a2a0fac91606b2028743842a8d3cec2fa0afbd0df7ba3137b49a314cdc51 done
#8 naming to docker.io/library/bdcc-q1-validator done
#8 DONE 0.0s
EXIT: 137

```

## Full-release repeat

```text
2026-11-28T19:34:56Z
docker ()
{
    if [ "$1" = run ]; then
        shift;
        command docker run --tmpfs /tmp:rw,size=5g,mode=1777 "$@";
    else
        command docker "$@";
    fi
}
COMMAND: bash validation/run_validation.sh data/full_F q1-output/full_F
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile
#1 transferring dockerfile: 164B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/python:3.12-slim
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [1/3] FROM docker.io/library/python:3.12-slim
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 32B done
#5 DONE 0.0s

#6 [2/3] WORKDIR /app
#6 CACHED

#7 [3/3] COPY --chmod=644 profile.py .
#7 CACHED

#8 exporting to image
#8 exporting layers done
#8 writing image sha256:b6d0a2a0fac91606b2028743842a8d3cec2fa0afbd0df7ba3137b49a314cdc51 done
#8 naming to docker.io/library/bdcc-q1-validator done
#8 DONE 0.0s
EXIT: 0
2026-11-28T19:39:22Z

```

## Comparison with published evidence

```text
COMMAND: cmp q1-output/development_F/validation_report.json docs/evidence/development_F/validation_report.json
EXIT: 0
COMMAND: sha256sum q1-output/development_F/validation_report.json docs/evidence/development_F/validation_report.json
20713c9d73dc13973d41495829aeb1103bce2c8213cfb4235a5a235f3d0ac2c1  q1-output/development_F/validation_report.json
20713c9d73dc13973d41495829aeb1103bce2c8213cfb4235a5a235f3d0ac2c1  docs/evidence/development_F/validation_report.json
EXIT: 0
COMMAND: cat q1-output/development_F/validation_report.json
{
  "gateway_requests": {
    "key": [
      "gateway_system",
      "gateway_reference"
    ],
    "rows": 10104,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 10000,
    "repeated_complete_keys": 104,
    "extra_rows_per_complete_key": 104,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  },
  "processor_events": {
    "key": [
      "processor_system",
      "event_id",
      "version"
    ],
    "rows": 20955,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 20813,
    "repeated_complete_keys": 142,
    "extra_rows_per_complete_key": 142,
    "conflicting_payload_keys": 42,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "refund_events": {
    "key": [
      "processor_system",
      "refund_id",
      "version"
    ],
    "rows": 2006,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 1998,
    "repeated_complete_keys": 8,
    "extra_rows_per_complete_key": 8,
    "conflicting_payload_keys": 0,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "settlement_lines": {
    "key": [
      "provider_system",
      "posting_id",
      "version"
    ],
    "rows": 11600,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 11494,
    "repeated_complete_keys": 106,
    "extra_rows_per_complete_key": 106,
    "conflicting_payload_keys": 0,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "reference_mappings": {
    "key": [
      "mapping_system",
      "mapping_id",
      "version"
    ],
    "rows": 20012,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 19915,
    "repeated_complete_keys": 97,
    "extra_rows_per_complete_key": 97,
    "conflicting_payload_keys": 0,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "terminal_assignments": {
    "key": [
      "terminal_system",
      "assignment_id"
    ],
    "rows": 10000,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 10000,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  },
  "delivery_manifests": {
    "key": [
      "source_table",
      "delivery_id"
    ],
    "rows": 828,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 828,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0
  },
  "merchant_campaigns": {
    "key": [
      "merchant_system",
      "campaign_id"
    ],
    "rows": 3750,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 3750,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  },
  "terminal_service_tickets": {
    "key": [
      "terminal_system",
      "ticket_id"
    ],
    "rows": 30000,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 30000,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  }
}
EXIT: 0
COMMAND: cmp q1-output/development_F/join_cardinality.csv docs/evidence/development_F/join_cardinality.csv
EXIT: 0
COMMAND: sha256sum q1-output/development_F/join_cardinality.csv docs/evidence/development_F/join_cardinality.csv
d2ab2e689bc2a88dfc84f297da21e35abd13e1f031de78ec10d682b9c0bf0ac9  q1-output/development_F/join_cardinality.csv
d2ab2e689bc2a88dfc84f297da21e35abd13e1f031de78ec10d682b9c0bf0ac9  docs/evidence/development_F/join_cardinality.csv
EXIT: 0
COMMAND: cat q1-output/development_F/join_cardinality.csv
right_source,stage,rows,distinct_join_keys
reference_mappings,left_before,10104,10000
reference_mappings,right_before,20012,10000
reference_mappings,inner_join,20220,10000
reference_mappings,left_join,20220,10000
terminal_service_tickets,left_before,10104,4312
terminal_service_tickets,right_before,30000,5000
terminal_service_tickets,inner_join,60624,4312
terminal_service_tickets,left_join,60624,4312
EXIT: 0
COMMAND: cmp q1-output/full_F/validation_report.json docs/evidence/full_F/validation_report.json
EXIT: 0
COMMAND: sha256sum q1-output/full_F/validation_report.json docs/evidence/full_F/validation_report.json
6e42db5caa9cd224faa49129532db1df0d5b7266ebbd471c2703686c2dd691b4  q1-output/full_F/validation_report.json
6e42db5caa9cd224faa49129532db1df0d5b7266ebbd471c2703686c2dd691b4  docs/evidence/full_F/validation_report.json
EXIT: 0
COMMAND: cat q1-output/full_F/validation_report.json
{
  "gateway_requests": {
    "key": [
      "gateway_system",
      "gateway_reference"
    ],
    "rows": 2524750,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 2500000,
    "repeated_complete_keys": 24750,
    "extra_rows_per_complete_key": 24750,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  },
  "processor_events": {
    "key": [
      "processor_system",
      "event_id",
      "version"
    ],
    "rows": 5232927,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 5201123,
    "repeated_complete_keys": 31711,
    "extra_rows_per_complete_key": 31804,
    "conflicting_payload_keys": 9649,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "refund_events": {
    "key": [
      "processor_system",
      "refund_id",
      "version"
    ],
    "rows": 506594,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 504170,
    "repeated_complete_keys": 2424,
    "extra_rows_per_complete_key": 2424,
    "conflicting_payload_keys": 0,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "settlement_lines": {
    "key": [
      "provider_system",
      "posting_id",
      "version"
    ],
    "rows": 2892240,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 2864519,
    "repeated_complete_keys": 27721,
    "extra_rows_per_complete_key": 27721,
    "conflicting_payload_keys": 0,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "reference_mappings": {
    "key": [
      "mapping_system",
      "mapping_id",
      "version"
    ],
    "rows": 5011123,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 4981003,
    "repeated_complete_keys": 30120,
    "extra_rows_per_complete_key": 30120,
    "conflicting_payload_keys": 0,
    "invalid_versions": 0,
    "rows_without_source_manifest": 0
  },
  "terminal_assignments": {
    "key": [
      "terminal_system",
      "assignment_id"
    ],
    "rows": 10000,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 10000,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  },
  "delivery_manifests": {
    "key": [
      "source_table",
      "delivery_id"
    ],
    "rows": 830,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 830,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0
  },
  "merchant_campaigns": {
    "key": [
      "merchant_system",
      "campaign_id"
    ],
    "rows": 3750,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 3750,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  },
  "terminal_service_tickets": {
    "key": [
      "terminal_system",
      "ticket_id"
    ],
    "rows": 30000,
    "rows_with_blank_key": 0,
    "distinct_complete_keys": 30000,
    "repeated_complete_keys": 0,
    "extra_rows_per_complete_key": 0,
    "conflicting_payload_keys": 0,
    "rows_without_source_manifest": 0
  }
}
EXIT: 0
COMMAND: cmp q1-output/full_F/join_cardinality.csv docs/evidence/full_F/join_cardinality.csv
EXIT: 0
COMMAND: sha256sum q1-output/full_F/join_cardinality.csv docs/evidence/full_F/join_cardinality.csv
8b651d2b525c1c296e5e9ce565b048abfe7250087689d5ebd399bfdbd1fc7214  q1-output/full_F/join_cardinality.csv
8b651d2b525c1c296e5e9ce565b048abfe7250087689d5ebd399bfdbd1fc7214  docs/evidence/full_F/join_cardinality.csv
EXIT: 0
COMMAND: cat q1-output/full_F/join_cardinality.csv
right_source,stage,rows,distinct_join_keys
reference_mappings,left_before,2524750,2500000
reference_mappings,right_before,5011123,2500000
reference_mappings,inner_join,5060727,2500000
reference_mappings,left_join,5060727,2500000
terminal_service_tickets,left_before,2524750,5000
terminal_service_tickets,right_before,30000,5000
terminal_service_tickets,inner_join,15148500,5000
terminal_service_tickets,left_join,15148500,5000
EXIT: 0

```

## Verification

| Claim | Reference value | Fresh Docker run | Match |
| --- | ---: | ---: | --- |
| Full-release gateway rows before the reference-mapping join | 2,524,750 | 2,524,750 | Yes |
| Full-release rows after the reference-mapping left join | 5,060,727 | 5,060,727 | Yes |
| Full-release gateway keys before and after the reference-mapping join | 2,500,000 | 2,500,000 | Yes |
| Full-release rows after the terminal-ticket join | 15,148,500 | 15,148,500 | Yes |
| Full-release processor event-version keys with conflicting payloads | 9,649 | 9,649 | Yes |

## NOT VERIFIED

- The attached hypotheses about invalid capture amounts, future-effective rows, blank settlement bank IDs, conflict types and amount differences, and the proposed additional joins were outside these profiler runs.
- The separate cutoff-linkage, delivery-count and capture-example outputs were not regenerated in this audit.
