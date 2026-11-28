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

## Task 1 source rule checks

The accepted profiler run is recorded above. The extra rule checks ran separately on both real inputs. The commands below include the parent commit and the SHA-256 of the staged validator and Dockerfile, which identify the exact uncommitted program tested. The final version also checks delivered invalid dates before selection and searches for eligible higher versions. The runtime uses a temporary memory mount for DuckDB scratch space.

```text
+ date -u +%FT%TZ
2026-11-28T19:47:12Z
+ git rev-parse HEAD
c85393c5f51e210d1d18763b9665fe8af75e5987
+ sha256sum validation/data_quality.py validation/Dockerfile.linkage data/development_F/delivery_manifests.csv data/development_F/gateway_requests.csv data/development_F/merchant_campaigns.csv data/development_F/processor_events.csv data/development_F/reference_mappings.csv data/development_F/refund_events.csv data/development_F/settlement_lines.csv data/development_F/terminal_assignments.csv data/development_F/terminal_service_tickets.csv data/full_F/delivery_manifests.csv data/full_F/gateway_requests.csv data/full_F/merchant_campaigns.csv data/full_F/processor_events.csv data/full_F/reference_mappings.csv data/full_F/refund_events.csv data/full_F/settlement_lines.csv data/full_F/terminal_assignments.csv data/full_F/terminal_service_tickets.csv
9b788784aed921148c89bb4a706028f8c2368c4583fcf9fadfdefde629949c74  validation/data_quality.py
8fec2afafce0b982ebd8e8f96a1771b5686d8e2d27f28c874f6473f161c40ad9  validation/Dockerfile.linkage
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
+ docker build --secret id=pip_ca,src=/usr/local/share/ca-certificates/environment-proxy-ca.crt -f validation/Dockerfile.linkage -t bdcc-q1-linkage validation
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile.linkage
#1 transferring dockerfile: 435B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/python:3.12-slim
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [stage-0 1/6] FROM docker.io/library/python:3.12-slim
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 16.18kB done
#5 DONE 0.0s

#6 [stage-0 2/6] RUN --mount=type=secret,id=pip_ca     if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi &&     pip install --no-cache-dir duckdb==1.4.4
#6 CACHED

#7 [stage-0 3/6] WORKDIR /app
#7 CACHED

#8 [stage-0 4/6] RUN chmod 755 /app
#8 CACHED

#9 [stage-0 5/6] COPY --chmod=644 cutoff_linkage.py delivery_quality.py data_quality.py /app/
#9 DONE 4.3s

#10 [stage-0 6/6] WORKDIR /tmp
#10 DONE 3.0s

#11 exporting to image
#11 exporting layers
#11 exporting layers 0.3s done
#11 writing image sha256:deb3536a7b1b839734e9f14cfdbb5305fbb310bb2d3ca07eae85299fc51cc6eb done
#11 naming to docker.io/library/bdcc-q1-linkage 0.0s done
#11 DONE 0.3s
+ rc=0
+ echo 'Build exit: 0'
Build exit: 0
+ '[' 0 -eq 0 ']'
+ for dataset in development_F full_F
++ id -u
++ id -g
+ docker run --rm --user 1000:1000 --tmpfs /tmp:rw,size=4g,mode=1777 --mount type=bind,source=/workspace/work/bdcc/data/development_F,target=/input,readonly --mount type=bind,source=/workspace/work/bdcc/q1-output/dq-development_F,target=/output --entrypoint python bdcc-q1-linkage /app/data_quality.py --day 2026-01-31 --c1 2026-02-01T08:00:00Z --c2 2026-02-02T08:00:00Z
+ rc=0
+ echo 'development_F exit: 0'
development_F exit: 0
+ '[' 0 -eq 0 ']'
+ sha256sum q1-output/dq-development_F/data_quality_checks.csv
35d7a6482d95a832a6d2353e1e17f3b4b8bf11a2b0cbad500b08d187919bd3e9  q1-output/dq-development_F/data_quality_checks.csv
+ cat q1-output/dq-development_F/data_quality_checks.csv
scope,source,check,count
full_release,delivery_manifests,rows_checked,828
full_release,delivery_manifests,invalid_utc_delivered_at,0
full_release,gateway_requests,rows_checked,10104
full_release,gateway_requests,invalid_utc_request_timestamp,0
full_release,gateway_requests,invalid_integer_amount,0
full_release,gateway_requests,nonpositive_integer_amount,0
full_release,gateway_requests,invalid_currency,0
full_release,processor_events,rows_checked,20955
full_release,processor_events,invalid_utc_effective_at,48
full_release,processor_events,invalid_utc_settlement_due_at,0
full_release,processor_events,invalid_integer_amount,27
full_release,processor_events,nonpositive_integer_amount,0
full_release,processor_events,invalid_currency,0
full_release,processor_events,invalid_positive_version,0
full_release,processor_events,not_recorded_capture_rows,27
full_release,processor_events,effective_after_delivery_rows,0
full_release,processor_events,orphan_reversal_rows,0
full_release,refund_events,rows_checked,2006
full_release,refund_events,invalid_utc_effective_at,0
full_release,refund_events,invalid_integer_amount,0
full_release,refund_events,nonpositive_integer_amount,0
full_release,refund_events,invalid_currency,0
full_release,refund_events,invalid_positive_version,0
full_release,refund_events,orphan_refund_rows,0
full_release,settlement_lines,rows_checked,11600
full_release,settlement_lines,invalid_utc_effective_at,0
full_release,settlement_lines,invalid_date_booking_date,0
full_release,settlement_lines,invalid_integer_amount,0
full_release,settlement_lines,invalid_currency,0
full_release,settlement_lines,invalid_positive_version,0
full_release,settlement_lines,blank_bank_id,10
full_release,reference_mappings,rows_checked,20012
full_release,reference_mappings,invalid_utc_effective_at,0
full_release,reference_mappings,invalid_positive_version,0
full_release,terminal_assignments,rows_checked,10000
full_release,terminal_assignments,invalid_utc_valid_from,0
full_release,terminal_assignments,invalid_utc_valid_to,0
full_release,terminal_service_tickets,rows_checked,30000
full_release,terminal_service_tickets,invalid_utc_opened_at,0
full_release,terminal_service_tickets,invalid_utc_closed_at,0
full_release,merchant_campaigns,rows_checked,3750
full_release,merchant_campaigns,invalid_date_campaign_start,0
full_release,merchant_campaigns,invalid_date_campaign_end,0
full_release,processor_events,not_recorded_capture_events,25
full_release,processor_events,not_recorded_events_with_higher_version,0
full_release,processor_events,conflict_keys,42
full_release,processor_events,capture_only_conflict_keys,42
full_release,processor_events,capture_amount_only_delta_75_keys,42
D_C1,gateway_requests,rows_checked,1220
D_C1,gateway_requests,invalid_utc_request_timestamp,0
D_C1,gateway_requests,invalid_integer_amount,0
D_C1,gateway_requests,nonpositive_integer_amount,0
D_C1,gateway_requests,invalid_currency,0
D_C1,terminal_assignments,rows_checked,1092
D_C1,terminal_assignments,invalid_utc_valid_from,0
D_C1,terminal_assignments,invalid_utc_valid_to,0
D_C1,reference_mappings,rows_checked,2421
D_C1,reference_mappings,invalid_utc_effective_at,0
D_C1,reference_mappings,invalid_positive_version,0
D_C1,processor_events,delivered_invalid_effective_rows,4
D_C1,processor_events,eligible_time_invalid_version_rows,0
D_C1,processor_events,rows_checked,2537
D_C1,processor_events,invalid_utc_effective_at,0
D_C1,processor_events,invalid_utc_settlement_due_at,0
D_C1,processor_events,invalid_integer_amount,4
D_C1,processor_events,nonpositive_integer_amount,0
D_C1,processor_events,invalid_currency,0
D_C1,processor_events,invalid_positive_version,0
D_C1,processor_events,not_recorded_capture_rows,4
D_C1,processor_events,effective_after_delivery_rows,0
D_C1,processor_events,orphan_reversal_rows,0
D_C1,processor_events,not_recorded_capture_events,4
D_C1,processor_events,conflict_keys,6
D_C1,processor_events,capture_only_conflict_keys,6
D_C1,processor_events,capture_amount_only_delta_75_keys,6
D_C1,processor_events,not_recorded_events_with_higher_version,0
D_C1,refund_events,delivered_invalid_effective_rows,0
D_C1,refund_events,eligible_time_invalid_version_rows,0
D_C1,refund_events,rows_checked,124
D_C1,refund_events,invalid_utc_effective_at,0
D_C1,refund_events,invalid_integer_amount,0
D_C1,refund_events,nonpositive_integer_amount,0
D_C1,refund_events,invalid_currency,0
D_C1,refund_events,invalid_positive_version,0
D_C1,refund_events,orphan_refund_rows,0
D_C1,settlement_lines,delivered_invalid_effective_rows,0
D_C1,settlement_lines,eligible_time_invalid_version_rows,0
D_C1,settlement_lines,rows_checked,1267
D_C1,settlement_lines,invalid_utc_effective_at,0
D_C1,settlement_lines,invalid_date_booking_date,0
D_C1,settlement_lines,invalid_integer_amount,0
D_C1,settlement_lines,invalid_currency,0
D_C1,settlement_lines,invalid_positive_version,0
D_C1,settlement_lines,blank_bank_id,0
D_C1,settlement_lines,blank_bank_id_unlinked,0
D_C2,gateway_requests,rows_checked,1220
D_C2,gateway_requests,invalid_utc_request_timestamp,0
D_C2,gateway_requests,invalid_integer_amount,0
D_C2,gateway_requests,nonpositive_integer_amount,0
D_C2,gateway_requests,invalid_currency,0
D_C2,terminal_assignments,rows_checked,1092
D_C2,terminal_assignments,invalid_utc_valid_from,0
D_C2,terminal_assignments,invalid_utc_valid_to,0
D_C2,reference_mappings,rows_checked,2430
D_C2,reference_mappings,invalid_utc_effective_at,0
D_C2,reference_mappings,invalid_positive_version,0
D_C2,processor_events,delivered_invalid_effective_rows,4
D_C2,processor_events,eligible_time_invalid_version_rows,0
D_C2,processor_events,rows_checked,2537
D_C2,processor_events,invalid_utc_effective_at,0
D_C2,processor_events,invalid_utc_settlement_due_at,0
D_C2,processor_events,invalid_integer_amount,4
D_C2,processor_events,nonpositive_integer_amount,0
D_C2,processor_events,invalid_currency,0
D_C2,processor_events,invalid_positive_version,0
D_C2,processor_events,not_recorded_capture_rows,4
D_C2,processor_events,effective_after_delivery_rows,0
D_C2,processor_events,orphan_reversal_rows,0
D_C2,processor_events,not_recorded_capture_events,4
D_C2,processor_events,conflict_keys,6
D_C2,processor_events,capture_only_conflict_keys,6
D_C2,processor_events,capture_amount_only_delta_75_keys,6
D_C2,processor_events,not_recorded_events_with_higher_version,0
D_C2,refund_events,delivered_invalid_effective_rows,0
D_C2,refund_events,eligible_time_invalid_version_rows,0
D_C2,refund_events,rows_checked,124
D_C2,refund_events,invalid_utc_effective_at,0
D_C2,refund_events,invalid_integer_amount,0
D_C2,refund_events,nonpositive_integer_amount,0
D_C2,refund_events,invalid_currency,0
D_C2,refund_events,invalid_positive_version,0
D_C2,refund_events,orphan_refund_rows,0
D_C2,settlement_lines,delivered_invalid_effective_rows,0
D_C2,settlement_lines,eligible_time_invalid_version_rows,0
D_C2,settlement_lines,rows_checked,1364
D_C2,settlement_lines,invalid_utc_effective_at,0
D_C2,settlement_lines,invalid_date_booking_date,0
D_C2,settlement_lines,invalid_integer_amount,0
D_C2,settlement_lines,invalid_currency,0
D_C2,settlement_lines,invalid_positive_version,0
D_C2,settlement_lines,blank_bank_id,0
D_C2,settlement_lines,blank_bank_id_unlinked,0
+ for dataset in development_F full_F
++ id -u
++ id -g
+ docker run --rm --user 1000:1000 --tmpfs /tmp:rw,size=4g,mode=1777 --mount type=bind,source=/workspace/work/bdcc/data/full_F,target=/input,readonly --mount type=bind,source=/workspace/work/bdcc/q1-output/dq-full_F,target=/output --entrypoint python bdcc-q1-linkage /app/data_quality.py --day 2026-01-31 --c1 2026-02-01T08:00:00Z --c2 2026-02-02T08:00:00Z
+ rc=0
+ echo 'full_F exit: 0'
full_F exit: 0
+ '[' 0 -eq 0 ']'
+ sha256sum q1-output/dq-full_F/data_quality_checks.csv
01f4144f4b9d4a9141c538b70102feac74b2862557000d3b59791802802e622c  q1-output/dq-full_F/data_quality_checks.csv
+ cat q1-output/dq-full_F/data_quality_checks.csv
scope,source,check,count
full_release,delivery_manifests,rows_checked,830
full_release,delivery_manifests,invalid_utc_delivered_at,0
full_release,gateway_requests,rows_checked,2524750
full_release,gateway_requests,invalid_utc_request_timestamp,0
full_release,gateway_requests,invalid_integer_amount,0
full_release,gateway_requests,nonpositive_integer_amount,0
full_release,gateway_requests,invalid_currency,0
full_release,processor_events,rows_checked,5232927
full_release,processor_events,invalid_utc_effective_at,9777
full_release,processor_events,invalid_utc_settlement_due_at,0
full_release,processor_events,invalid_integer_amount,9633
full_release,processor_events,nonpositive_integer_amount,0
full_release,processor_events,invalid_currency,0
full_release,processor_events,invalid_positive_version,0
full_release,processor_events,not_recorded_capture_rows,9633
full_release,processor_events,effective_after_delivery_rows,0
full_release,processor_events,orphan_reversal_rows,0
full_release,refund_events,rows_checked,506594
full_release,refund_events,invalid_utc_effective_at,0
full_release,refund_events,invalid_integer_amount,0
full_release,refund_events,nonpositive_integer_amount,0
full_release,refund_events,invalid_currency,0
full_release,refund_events,invalid_positive_version,0
full_release,refund_events,orphan_refund_rows,0
full_release,settlement_lines,rows_checked,2892240
full_release,settlement_lines,invalid_utc_effective_at,0
full_release,settlement_lines,invalid_date_booking_date,0
full_release,settlement_lines,invalid_integer_amount,0
full_release,settlement_lines,invalid_currency,0
full_release,settlement_lines,invalid_positive_version,0
full_release,settlement_lines,blank_bank_id,715
full_release,reference_mappings,rows_checked,5011123
full_release,reference_mappings,invalid_utc_effective_at,0
full_release,reference_mappings,invalid_positive_version,0
full_release,terminal_assignments,rows_checked,10000
full_release,terminal_assignments,invalid_utc_valid_from,0
full_release,terminal_assignments,invalid_utc_valid_to,0
full_release,terminal_service_tickets,rows_checked,30000
full_release,terminal_service_tickets,invalid_utc_opened_at,0
full_release,terminal_service_tickets,invalid_utc_closed_at,0
full_release,merchant_campaigns,rows_checked,3750
full_release,merchant_campaigns,invalid_date_campaign_start,0
full_release,merchant_campaigns,invalid_date_campaign_end,0
full_release,processor_events,not_recorded_capture_events,9514
full_release,processor_events,not_recorded_events_with_higher_version,0
full_release,processor_events,conflict_keys,9649
full_release,processor_events,capture_only_conflict_keys,9649
full_release,processor_events,capture_amount_only_delta_75_keys,9649
D_C1,gateway_requests,rows_checked,306075
D_C1,gateway_requests,invalid_utc_request_timestamp,0
D_C1,gateway_requests,invalid_integer_amount,0
D_C1,gateway_requests,nonpositive_integer_amount,0
D_C1,gateway_requests,invalid_currency,0
D_C1,terminal_assignments,rows_checked,5000
D_C1,terminal_assignments,invalid_utc_valid_from,0
D_C1,terminal_assignments,invalid_utc_valid_to,0
D_C1,reference_mappings,rows_checked,607035
D_C1,reference_mappings,invalid_utc_effective_at,0
D_C1,reference_mappings,invalid_positive_version,0
D_C1,processor_events,delivered_invalid_effective_rows,1238
D_C1,processor_events,eligible_time_invalid_version_rows,0
D_C1,processor_events,rows_checked,635560
D_C1,processor_events,invalid_utc_effective_at,0
D_C1,processor_events,invalid_utc_settlement_due_at,0
D_C1,processor_events,invalid_integer_amount,1145
D_C1,processor_events,nonpositive_integer_amount,0
D_C1,processor_events,invalid_currency,0
D_C1,processor_events,invalid_positive_version,0
D_C1,processor_events,not_recorded_capture_rows,1145
D_C1,processor_events,effective_after_delivery_rows,0
D_C1,processor_events,orphan_reversal_rows,0
D_C1,processor_events,not_recorded_capture_events,1145
D_C1,processor_events,conflict_keys,1179
D_C1,processor_events,capture_only_conflict_keys,1179
D_C1,processor_events,capture_amount_only_delta_75_keys,1179
D_C1,processor_events,not_recorded_events_with_higher_version,0
D_C1,refund_events,delivered_invalid_effective_rows,0
D_C1,refund_events,eligible_time_invalid_version_rows,0
D_C1,refund_events,rows_checked,35263
D_C1,refund_events,invalid_utc_effective_at,0
D_C1,refund_events,invalid_integer_amount,0
D_C1,refund_events,nonpositive_integer_amount,0
D_C1,refund_events,invalid_currency,0
D_C1,refund_events,invalid_positive_version,0
D_C1,refund_events,orphan_refund_rows,0
D_C1,settlement_lines,delivered_invalid_effective_rows,0
D_C1,settlement_lines,eligible_time_invalid_version_rows,0
D_C1,settlement_lines,rows_checked,320905
D_C1,settlement_lines,invalid_utc_effective_at,0
D_C1,settlement_lines,invalid_date_booking_date,0
D_C1,settlement_lines,invalid_integer_amount,0
D_C1,settlement_lines,invalid_currency,0
D_C1,settlement_lines,invalid_positive_version,0
D_C1,settlement_lines,blank_bank_id,0
D_C1,settlement_lines,blank_bank_id_unlinked,0
D_C2,gateway_requests,rows_checked,306075
D_C2,gateway_requests,invalid_utc_request_timestamp,0
D_C2,gateway_requests,invalid_integer_amount,0
D_C2,gateway_requests,nonpositive_integer_amount,0
D_C2,gateway_requests,invalid_currency,0
D_C2,terminal_assignments,rows_checked,5000
D_C2,terminal_assignments,invalid_utc_valid_from,0
D_C2,terminal_assignments,invalid_utc_valid_to,0
D_C2,reference_mappings,rows_checked,609887
D_C2,reference_mappings,invalid_utc_effective_at,0
D_C2,reference_mappings,invalid_positive_version,0
D_C2,processor_events,delivered_invalid_effective_rows,1238
D_C2,processor_events,eligible_time_invalid_version_rows,0
D_C2,processor_events,rows_checked,635560
D_C2,processor_events,invalid_utc_effective_at,0
D_C2,processor_events,invalid_utc_settlement_due_at,0
D_C2,processor_events,invalid_integer_amount,1145
D_C2,processor_events,nonpositive_integer_amount,0
D_C2,processor_events,invalid_currency,0
D_C2,processor_events,invalid_positive_version,0
D_C2,processor_events,not_recorded_capture_rows,1145
D_C2,processor_events,effective_after_delivery_rows,0
D_C2,processor_events,orphan_reversal_rows,0
D_C2,processor_events,not_recorded_capture_events,1145
D_C2,processor_events,conflict_keys,1179
D_C2,processor_events,capture_only_conflict_keys,1179
D_C2,processor_events,capture_amount_only_delta_75_keys,1179
D_C2,processor_events,not_recorded_events_with_higher_version,0
D_C2,refund_events,delivered_invalid_effective_rows,0
D_C2,refund_events,eligible_time_invalid_version_rows,0
D_C2,refund_events,rows_checked,35263
D_C2,refund_events,invalid_utc_effective_at,0
D_C2,refund_events,invalid_integer_amount,0
D_C2,refund_events,nonpositive_integer_amount,0
D_C2,refund_events,invalid_currency,0
D_C2,refund_events,invalid_positive_version,0
D_C2,refund_events,orphan_refund_rows,0
D_C2,settlement_lines,delivered_invalid_effective_rows,0
D_C2,settlement_lines,eligible_time_invalid_version_rows,0
D_C2,settlement_lines,rows_checked,346350
D_C2,settlement_lines,invalid_utc_effective_at,0
D_C2,settlement_lines,invalid_date_booking_date,0
D_C2,settlement_lines,invalid_integer_amount,0
D_C2,settlement_lines,invalid_currency,0
D_C2,settlement_lines,invalid_positive_version,0
D_C2,settlement_lines,blank_bank_id,0
D_C2,settlement_lines,blank_bank_id_unlinked,0
+ date -u +%FT%TZ
2026-11-28T19:50:56Z

```

### Invalid timestamp cross-check

```python
import duckdb

db = duckdb.connect(config={"memory_limit": "512MB", "threads": "1"})
query = """
SELECT p.effective_at, count(*) AS invalid_rows,
       count(*) FILTER (WHERE p.effective_at > m.delivered_at) AS later_as_text
FROM read_csv('/input/processor_events.csv', all_varchar=true) p
JOIN read_csv('/input/delivery_manifests.csv', all_varchar=true) m
  ON m.source_table = 'processor_events' AND m.delivery_id = p.delivery_id
WHERE try_cast(p.effective_at AS TIMESTAMPTZ) IS NULL
GROUP BY p.effective_at ORDER BY p.effective_at
"""
print(query)
print(db.execute(query).description)
print(db.execute(query).fetchall())
```

```text
2026-11-28T19:47:27Z
COMMAND: docker run -i --rm --user "$(id -u):$(id -g)" --mount "type=bind,source=$PWD/data/full_F,target=/input,readonly" --entrypoint python bdcc-q1-linkage - < ../q1-audit/timestamp-check.py

SELECT p.effective_at, count(*) AS invalid_rows,
       count(*) FILTER (WHERE p.effective_at > m.delivered_at) AS later_as_text
FROM read_csv('/input/processor_events.csv', all_varchar=true) p
JOIN read_csv('/input/delivery_manifests.csv', all_varchar=true) m
  ON m.source_table = 'processor_events' AND m.delivery_id = p.delivery_id
WHERE try_cast(p.effective_at AS TIMESTAMPTZ) IS NULL
GROUP BY p.effective_at ORDER BY p.effective_at

[('effective_at', VARCHAR, None, None, None, None, None), ('invalid_rows', BIGINT, None, None, None, None, None), ('later_as_text', BIGINT, None, None, None, None, None)]
[('2026-99-99T12:00:00Z', 9777, 9777)]
Timestamp cross-check exit: 0

```

### Task 1 hypothesis verification

All full-release source row counts reconcile to the baseline for both inputs.
| Check | Hypothesis, full release | Full release | D at C1 | D at C2 | Match |
| --- | ---: | ---: | ---: | ---: | --- |
| Capture rows with not_recorded | 9,633 | 9,633 | 1,145 | 1,145 | Yes |
| Distinct affected capture events | about 9,514 | 9,514 | 1,145 | 1,145 | Yes |
| Affected events with a higher positive version | 0 | 0 | 0 | 0 | Yes |
| Rows with a valid effective timestamp later than delivery | about 9,777 | 0 | 0 | 0 | No |
| Rows with an invalid effective timestamp | — | 9,777 | 0 | 0 | — |
| Delivered rows attributable to D with an invalid effective timestamp | — | — | 1,238 | 1,238 | — |
| Settlement rows with a blank bank ID | 715 | 715 | 0 | 0 | Yes |
| Unlinked settlement rows with a blank bank ID | — | — | 0 | 0 | — |
| Same-version processor conflict keys | 9,649 | 9,649 | 1,179 | 1,179 | Yes |
| Conflict keys with only CAPTURE variants | all conflict keys | 9,649 | 1,179 | 1,179 | Yes |
| CAPTURE conflict keys differing only by 75 minor units | all conflict keys | 9,649 | 1,179 | 1,179 | Yes |

D columns use the highest eligible versions and collapse exact replays, apart from the delivered-invalid row count, which is a pre-selection raw count. The comparison column evaluates the full-release hypotheses. A dash denotes a measure that does not apply at that scope or a missing hypothesis.

### NOT VERIFIED for Task 1

No Task 1 run was blocked. The proposals for subsequent tasks remain outside this run.

## Task 1 timestamp correction and overlap

The earlier hypothesis table is retained as an execution record. The invalid effective timestamp and the valid effective timestamp after delivery are separate checks. Count an affected event once per scoped processor event key. D-date violations use delivered CAPTURE rows assigned to the day before the effective-time filter. D-amount violations use the eligible highest versions with identical payloads collapsed.

| Metric | Full release | D at C1 | D at C2 |
| --- | ---: | ---: | ---: |
| CAPTURE rows with invalid effective timestamp | 9,777 | 1,238 | 1,238 |
| Distinct events with invalid effective timestamp | 9,672 | 1,222 | 1,222 |
| Distinct events with not_recorded amount | 9,514 | 1,145 | 1,145 |
| Distinct events with both defects | 0 | 0 | 0 |
| Distinct events with either defect | 19,186 | 2,367 | 2,367 |
| Valid effective timestamp after delivery | 0 | 0 | 0 |

The invalid value was `2026-99-99T12:00:00Z`, as confirmed in the preceding cross-check. The corrected counts equal the corresponding all-event invalid timestamp totals, confirming that all these rows are CAPTURE rows. They cannot pass effective-time eligibility at either cutoff.

```text
+ date -u +%FT%TZ
2026-11-28T19:54:27Z
+ git rev-parse HEAD
b0469451469e58743c55e5d7c6e21eca55dae530
+ sha256sum validation/data_quality.py validation/Dockerfile.linkage data/development_F/delivery_manifests.csv data/development_F/gateway_requests.csv data/development_F/merchant_campaigns.csv data/development_F/processor_events.csv data/development_F/reference_mappings.csv data/development_F/refund_events.csv data/development_F/settlement_lines.csv data/development_F/terminal_assignments.csv data/development_F/terminal_service_tickets.csv data/full_F/delivery_manifests.csv data/full_F/gateway_requests.csv data/full_F/merchant_campaigns.csv data/full_F/processor_events.csv data/full_F/reference_mappings.csv data/full_F/refund_events.csv data/full_F/settlement_lines.csv data/full_F/terminal_assignments.csv data/full_F/terminal_service_tickets.csv
eb2d9531a7a2092f4428b048843e272a35ac2b6317f190ea924f58714fa18818  validation/data_quality.py
8fec2afafce0b982ebd8e8f96a1771b5686d8e2d27f28c874f6473f161c40ad9  validation/Dockerfile.linkage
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
+ docker build --secret id=pip_ca,src=/usr/local/share/ca-certificates/environment-proxy-ca.crt -f validation/Dockerfile.linkage -t bdcc-q1-linkage validation
#0 building with "default" instance using docker driver

#1 [internal] load build definition from Dockerfile.linkage
#1 transferring dockerfile: 435B done
#1 DONE 0.0s

#2 [internal] load metadata for docker.io/library/python:3.12-slim
#2 DONE 0.0s

#3 [internal] load .dockerignore
#3 transferring context: 2B done
#3 DONE 0.0s

#4 [stage-0 1/6] FROM docker.io/library/python:3.12-slim
#4 DONE 0.0s

#5 [internal] load build context
#5 transferring context: 18.22kB done
#5 DONE 0.0s

#6 [stage-0 3/6] WORKDIR /app
#6 CACHED

#7 [stage-0 2/6] RUN --mount=type=secret,id=pip_ca     if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi &&     pip install --no-cache-dir duckdb==1.4.4
#7 CACHED

#8 [stage-0 4/6] RUN chmod 755 /app
#8 CACHED

#9 [stage-0 5/6] COPY --chmod=644 cutoff_linkage.py delivery_quality.py data_quality.py /app/
#9 DONE 3.9s

#10 [stage-0 6/6] WORKDIR /tmp
#10 DONE 2.9s

#11 exporting to image
#11 exporting layers
#11 exporting layers 0.8s done
#11 writing image sha256:26eaa5b9dac14471157e8f8d81690f61bc554491a6dee94f225c2d65fa823642 done
#11 naming to docker.io/library/bdcc-q1-linkage done
#11 DONE 0.8s
+ rc=0
+ echo 'Build exit: 0'
Build exit: 0
+ '[' 0 -eq 0 ']'
+ for dataset in development_F full_F
++ id -u
++ id -g
+ docker run --rm --user 1000:1000 --tmpfs /tmp:rw,size=4g,mode=1777 --mount type=bind,source=/workspace/work/bdcc/data/development_F,target=/input,readonly --mount type=bind,source=/workspace/work/bdcc/q1-output/dq-development_F,target=/output --entrypoint python bdcc-q1-linkage /app/data_quality.py --day 2026-01-31 --c1 2026-02-01T08:00:00Z --c2 2026-02-02T08:00:00Z
+ rc=0
+ echo 'development_F exit: 0'
development_F exit: 0
+ '[' 0 -eq 0 ']'
+ sha256sum q1-output/dq-development_F/data_quality_checks.csv
782db7b6a5b570d2ffe3f6e483d06b201bebb99f6b8a5b4be2c277ae1490362a  q1-output/dq-development_F/data_quality_checks.csv
+ cat q1-output/dq-development_F/data_quality_checks.csv
scope,source,check,count
full_release,delivery_manifests,rows_checked,828
full_release,delivery_manifests,invalid_utc_delivered_at,0
full_release,gateway_requests,rows_checked,10104
full_release,gateway_requests,invalid_utc_request_timestamp,0
full_release,gateway_requests,invalid_integer_amount,0
full_release,gateway_requests,nonpositive_integer_amount,0
full_release,gateway_requests,invalid_currency,0
full_release,processor_events,rows_checked,20955
full_release,processor_events,invalid_utc_effective_at,48
full_release,processor_events,invalid_utc_settlement_due_at,0
full_release,processor_events,invalid_integer_amount,27
full_release,processor_events,nonpositive_integer_amount,0
full_release,processor_events,invalid_currency,0
full_release,processor_events,invalid_positive_version,0
full_release,processor_events,not_recorded_capture_rows,27
full_release,processor_events,valid_effective_after_delivery_rows,0
full_release,processor_events,orphan_reversal_rows,0
full_release,refund_events,rows_checked,2006
full_release,refund_events,invalid_utc_effective_at,0
full_release,refund_events,invalid_integer_amount,0
full_release,refund_events,nonpositive_integer_amount,0
full_release,refund_events,invalid_currency,0
full_release,refund_events,invalid_positive_version,0
full_release,refund_events,orphan_refund_rows,0
full_release,settlement_lines,rows_checked,11600
full_release,settlement_lines,invalid_utc_effective_at,0
full_release,settlement_lines,invalid_date_booking_date,0
full_release,settlement_lines,invalid_integer_amount,0
full_release,settlement_lines,invalid_currency,0
full_release,settlement_lines,invalid_positive_version,0
full_release,settlement_lines,blank_bank_id,10
full_release,reference_mappings,rows_checked,20012
full_release,reference_mappings,invalid_utc_effective_at,0
full_release,reference_mappings,invalid_positive_version,0
full_release,terminal_assignments,rows_checked,10000
full_release,terminal_assignments,invalid_utc_valid_from,0
full_release,terminal_assignments,invalid_utc_valid_to,0
full_release,terminal_service_tickets,rows_checked,30000
full_release,terminal_service_tickets,invalid_utc_opened_at,0
full_release,terminal_service_tickets,invalid_utc_closed_at,0
full_release,merchant_campaigns,rows_checked,3750
full_release,merchant_campaigns,invalid_date_campaign_start,0
full_release,merchant_campaigns,invalid_date_campaign_end,0
full_release,processor_events,not_recorded_capture_events,25
full_release,processor_events,not_recorded_events_with_higher_version,0
full_release,processor_events,conflict_keys,42
full_release,processor_events,capture_only_conflict_keys,42
full_release,processor_events,capture_amount_only_delta_75_keys,42
full_release,processor_events,invalid_effective_timestamp_capture_rows,48
full_release,processor_events,invalid_effective_timestamp_capture_events,47
full_release,processor_events,capture_events_with_both_issues,0
full_release,processor_events,capture_events_with_either_issue,72
D_C1,gateway_requests,rows_checked,1220
D_C1,gateway_requests,invalid_utc_request_timestamp,0
D_C1,gateway_requests,invalid_integer_amount,0
D_C1,gateway_requests,nonpositive_integer_amount,0
D_C1,gateway_requests,invalid_currency,0
D_C1,terminal_assignments,rows_checked,1092
D_C1,terminal_assignments,invalid_utc_valid_from,0
D_C1,terminal_assignments,invalid_utc_valid_to,0
D_C1,reference_mappings,rows_checked,2421
D_C1,reference_mappings,invalid_utc_effective_at,0
D_C1,reference_mappings,invalid_positive_version,0
D_C1,processor_events,delivered_invalid_effective_timestamp_rows,4
D_C1,processor_events,eligible_time_invalid_version_rows,0
D_C1,processor_events,rows_checked,2537
D_C1,processor_events,invalid_utc_effective_at,0
D_C1,processor_events,invalid_utc_settlement_due_at,0
D_C1,processor_events,invalid_integer_amount,4
D_C1,processor_events,nonpositive_integer_amount,0
D_C1,processor_events,invalid_currency,0
D_C1,processor_events,invalid_positive_version,0
D_C1,processor_events,not_recorded_capture_rows,4
D_C1,processor_events,valid_effective_after_delivery_rows,0
D_C1,processor_events,orphan_reversal_rows,0
D_C1,processor_events,not_recorded_capture_events,4
D_C1,processor_events,conflict_keys,6
D_C1,processor_events,capture_only_conflict_keys,6
D_C1,processor_events,capture_amount_only_delta_75_keys,6
D_C1,processor_events,invalid_effective_timestamp_capture_rows,4
D_C1,processor_events,invalid_effective_timestamp_capture_events,4
D_C1,processor_events,capture_events_with_both_issues,0
D_C1,processor_events,capture_events_with_either_issue,8
D_C1,processor_events,not_recorded_events_with_higher_version,0
D_C1,refund_events,delivered_invalid_effective_timestamp_rows,0
D_C1,refund_events,eligible_time_invalid_version_rows,0
D_C1,refund_events,rows_checked,124
D_C1,refund_events,invalid_utc_effective_at,0
D_C1,refund_events,invalid_integer_amount,0
D_C1,refund_events,nonpositive_integer_amount,0
D_C1,refund_events,invalid_currency,0
D_C1,refund_events,invalid_positive_version,0
D_C1,refund_events,orphan_refund_rows,0
D_C1,settlement_lines,delivered_invalid_effective_timestamp_rows,0
D_C1,settlement_lines,eligible_time_invalid_version_rows,0
D_C1,settlement_lines,rows_checked,1267
D_C1,settlement_lines,invalid_utc_effective_at,0
D_C1,settlement_lines,invalid_date_booking_date,0
D_C1,settlement_lines,invalid_integer_amount,0
D_C1,settlement_lines,invalid_currency,0
D_C1,settlement_lines,invalid_positive_version,0
D_C1,settlement_lines,blank_bank_id,0
D_C1,settlement_lines,blank_bank_id_unlinked,0
D_C2,gateway_requests,rows_checked,1220
D_C2,gateway_requests,invalid_utc_request_timestamp,0
D_C2,gateway_requests,invalid_integer_amount,0
D_C2,gateway_requests,nonpositive_integer_amount,0
D_C2,gateway_requests,invalid_currency,0
D_C2,terminal_assignments,rows_checked,1092
D_C2,terminal_assignments,invalid_utc_valid_from,0
D_C2,terminal_assignments,invalid_utc_valid_to,0
D_C2,reference_mappings,rows_checked,2430
D_C2,reference_mappings,invalid_utc_effective_at,0
D_C2,reference_mappings,invalid_positive_version,0
D_C2,processor_events,delivered_invalid_effective_timestamp_rows,4
D_C2,processor_events,eligible_time_invalid_version_rows,0
D_C2,processor_events,rows_checked,2537
D_C2,processor_events,invalid_utc_effective_at,0
D_C2,processor_events,invalid_utc_settlement_due_at,0
D_C2,processor_events,invalid_integer_amount,4
D_C2,processor_events,nonpositive_integer_amount,0
D_C2,processor_events,invalid_currency,0
D_C2,processor_events,invalid_positive_version,0
D_C2,processor_events,not_recorded_capture_rows,4
D_C2,processor_events,valid_effective_after_delivery_rows,0
D_C2,processor_events,orphan_reversal_rows,0
D_C2,processor_events,not_recorded_capture_events,4
D_C2,processor_events,conflict_keys,6
D_C2,processor_events,capture_only_conflict_keys,6
D_C2,processor_events,capture_amount_only_delta_75_keys,6
D_C2,processor_events,invalid_effective_timestamp_capture_rows,4
D_C2,processor_events,invalid_effective_timestamp_capture_events,4
D_C2,processor_events,capture_events_with_both_issues,0
D_C2,processor_events,capture_events_with_either_issue,8
D_C2,processor_events,not_recorded_events_with_higher_version,0
D_C2,refund_events,delivered_invalid_effective_timestamp_rows,0
D_C2,refund_events,eligible_time_invalid_version_rows,0
D_C2,refund_events,rows_checked,124
D_C2,refund_events,invalid_utc_effective_at,0
D_C2,refund_events,invalid_integer_amount,0
D_C2,refund_events,nonpositive_integer_amount,0
D_C2,refund_events,invalid_currency,0
D_C2,refund_events,invalid_positive_version,0
D_C2,refund_events,orphan_refund_rows,0
D_C2,settlement_lines,delivered_invalid_effective_timestamp_rows,0
D_C2,settlement_lines,eligible_time_invalid_version_rows,0
D_C2,settlement_lines,rows_checked,1364
D_C2,settlement_lines,invalid_utc_effective_at,0
D_C2,settlement_lines,invalid_date_booking_date,0
D_C2,settlement_lines,invalid_integer_amount,0
D_C2,settlement_lines,invalid_currency,0
D_C2,settlement_lines,invalid_positive_version,0
D_C2,settlement_lines,blank_bank_id,0
D_C2,settlement_lines,blank_bank_id_unlinked,0
+ for dataset in development_F full_F
++ id -u
++ id -g
+ docker run --rm --user 1000:1000 --tmpfs /tmp:rw,size=4g,mode=1777 --mount type=bind,source=/workspace/work/bdcc/data/full_F,target=/input,readonly --mount type=bind,source=/workspace/work/bdcc/q1-output/dq-full_F,target=/output --entrypoint python bdcc-q1-linkage /app/data_quality.py --day 2026-01-31 --c1 2026-02-01T08:00:00Z --c2 2026-02-02T08:00:00Z
+ rc=0
+ echo 'full_F exit: 0'
full_F exit: 0
+ '[' 0 -eq 0 ']'
+ sha256sum q1-output/dq-full_F/data_quality_checks.csv
0392e9c1e88eb8f2fe8686c291a1ec26a378ac14ba7fd371bd89c733047f94b8  q1-output/dq-full_F/data_quality_checks.csv
+ cat q1-output/dq-full_F/data_quality_checks.csv
scope,source,check,count
full_release,delivery_manifests,rows_checked,830
full_release,delivery_manifests,invalid_utc_delivered_at,0
full_release,gateway_requests,rows_checked,2524750
full_release,gateway_requests,invalid_utc_request_timestamp,0
full_release,gateway_requests,invalid_integer_amount,0
full_release,gateway_requests,nonpositive_integer_amount,0
full_release,gateway_requests,invalid_currency,0
full_release,processor_events,rows_checked,5232927
full_release,processor_events,invalid_utc_effective_at,9777
full_release,processor_events,invalid_utc_settlement_due_at,0
full_release,processor_events,invalid_integer_amount,9633
full_release,processor_events,nonpositive_integer_amount,0
full_release,processor_events,invalid_currency,0
full_release,processor_events,invalid_positive_version,0
full_release,processor_events,not_recorded_capture_rows,9633
full_release,processor_events,valid_effective_after_delivery_rows,0
full_release,processor_events,orphan_reversal_rows,0
full_release,refund_events,rows_checked,506594
full_release,refund_events,invalid_utc_effective_at,0
full_release,refund_events,invalid_integer_amount,0
full_release,refund_events,nonpositive_integer_amount,0
full_release,refund_events,invalid_currency,0
full_release,refund_events,invalid_positive_version,0
full_release,refund_events,orphan_refund_rows,0
full_release,settlement_lines,rows_checked,2892240
full_release,settlement_lines,invalid_utc_effective_at,0
full_release,settlement_lines,invalid_date_booking_date,0
full_release,settlement_lines,invalid_integer_amount,0
full_release,settlement_lines,invalid_currency,0
full_release,settlement_lines,invalid_positive_version,0
full_release,settlement_lines,blank_bank_id,715
full_release,reference_mappings,rows_checked,5011123
full_release,reference_mappings,invalid_utc_effective_at,0
full_release,reference_mappings,invalid_positive_version,0
full_release,terminal_assignments,rows_checked,10000
full_release,terminal_assignments,invalid_utc_valid_from,0
full_release,terminal_assignments,invalid_utc_valid_to,0
full_release,terminal_service_tickets,rows_checked,30000
full_release,terminal_service_tickets,invalid_utc_opened_at,0
full_release,terminal_service_tickets,invalid_utc_closed_at,0
full_release,merchant_campaigns,rows_checked,3750
full_release,merchant_campaigns,invalid_date_campaign_start,0
full_release,merchant_campaigns,invalid_date_campaign_end,0
full_release,processor_events,not_recorded_capture_events,9514
full_release,processor_events,not_recorded_events_with_higher_version,0
full_release,processor_events,conflict_keys,9649
full_release,processor_events,capture_only_conflict_keys,9649
full_release,processor_events,capture_amount_only_delta_75_keys,9649
full_release,processor_events,invalid_effective_timestamp_capture_rows,9777
full_release,processor_events,invalid_effective_timestamp_capture_events,9672
full_release,processor_events,capture_events_with_both_issues,0
full_release,processor_events,capture_events_with_either_issue,19186
D_C1,gateway_requests,rows_checked,306075
D_C1,gateway_requests,invalid_utc_request_timestamp,0
D_C1,gateway_requests,invalid_integer_amount,0
D_C1,gateway_requests,nonpositive_integer_amount,0
D_C1,gateway_requests,invalid_currency,0
D_C1,terminal_assignments,rows_checked,5000
D_C1,terminal_assignments,invalid_utc_valid_from,0
D_C1,terminal_assignments,invalid_utc_valid_to,0
D_C1,reference_mappings,rows_checked,607035
D_C1,reference_mappings,invalid_utc_effective_at,0
D_C1,reference_mappings,invalid_positive_version,0
D_C1,processor_events,delivered_invalid_effective_timestamp_rows,1238
D_C1,processor_events,eligible_time_invalid_version_rows,0
D_C1,processor_events,rows_checked,635560
D_C1,processor_events,invalid_utc_effective_at,0
D_C1,processor_events,invalid_utc_settlement_due_at,0
D_C1,processor_events,invalid_integer_amount,1145
D_C1,processor_events,nonpositive_integer_amount,0
D_C1,processor_events,invalid_currency,0
D_C1,processor_events,invalid_positive_version,0
D_C1,processor_events,not_recorded_capture_rows,1145
D_C1,processor_events,valid_effective_after_delivery_rows,0
D_C1,processor_events,orphan_reversal_rows,0
D_C1,processor_events,not_recorded_capture_events,1145
D_C1,processor_events,conflict_keys,1179
D_C1,processor_events,capture_only_conflict_keys,1179
D_C1,processor_events,capture_amount_only_delta_75_keys,1179
D_C1,processor_events,invalid_effective_timestamp_capture_rows,1238
D_C1,processor_events,invalid_effective_timestamp_capture_events,1222
D_C1,processor_events,capture_events_with_both_issues,0
D_C1,processor_events,capture_events_with_either_issue,2367
D_C1,processor_events,not_recorded_events_with_higher_version,0
D_C1,refund_events,delivered_invalid_effective_timestamp_rows,0
D_C1,refund_events,eligible_time_invalid_version_rows,0
D_C1,refund_events,rows_checked,35263
D_C1,refund_events,invalid_utc_effective_at,0
D_C1,refund_events,invalid_integer_amount,0
D_C1,refund_events,nonpositive_integer_amount,0
D_C1,refund_events,invalid_currency,0
D_C1,refund_events,invalid_positive_version,0
D_C1,refund_events,orphan_refund_rows,0
D_C1,settlement_lines,delivered_invalid_effective_timestamp_rows,0
D_C1,settlement_lines,eligible_time_invalid_version_rows,0
D_C1,settlement_lines,rows_checked,320905
D_C1,settlement_lines,invalid_utc_effective_at,0
D_C1,settlement_lines,invalid_date_booking_date,0
D_C1,settlement_lines,invalid_integer_amount,0
D_C1,settlement_lines,invalid_currency,0
D_C1,settlement_lines,invalid_positive_version,0
D_C1,settlement_lines,blank_bank_id,0
D_C1,settlement_lines,blank_bank_id_unlinked,0
D_C2,gateway_requests,rows_checked,306075
D_C2,gateway_requests,invalid_utc_request_timestamp,0
D_C2,gateway_requests,invalid_integer_amount,0
D_C2,gateway_requests,nonpositive_integer_amount,0
D_C2,gateway_requests,invalid_currency,0
D_C2,terminal_assignments,rows_checked,5000
D_C2,terminal_assignments,invalid_utc_valid_from,0
D_C2,terminal_assignments,invalid_utc_valid_to,0
D_C2,reference_mappings,rows_checked,609887
D_C2,reference_mappings,invalid_utc_effective_at,0
D_C2,reference_mappings,invalid_positive_version,0
D_C2,processor_events,delivered_invalid_effective_timestamp_rows,1238
D_C2,processor_events,eligible_time_invalid_version_rows,0
D_C2,processor_events,rows_checked,635560
D_C2,processor_events,invalid_utc_effective_at,0
D_C2,processor_events,invalid_utc_settlement_due_at,0
D_C2,processor_events,invalid_integer_amount,1145
D_C2,processor_events,nonpositive_integer_amount,0
D_C2,processor_events,invalid_currency,0
D_C2,processor_events,invalid_positive_version,0
D_C2,processor_events,not_recorded_capture_rows,1145
D_C2,processor_events,valid_effective_after_delivery_rows,0
D_C2,processor_events,orphan_reversal_rows,0
D_C2,processor_events,not_recorded_capture_events,1145
D_C2,processor_events,conflict_keys,1179
D_C2,processor_events,capture_only_conflict_keys,1179
D_C2,processor_events,capture_amount_only_delta_75_keys,1179
D_C2,processor_events,invalid_effective_timestamp_capture_rows,1238
D_C2,processor_events,invalid_effective_timestamp_capture_events,1222
D_C2,processor_events,capture_events_with_both_issues,0
D_C2,processor_events,capture_events_with_either_issue,2367
D_C2,processor_events,not_recorded_events_with_higher_version,0
D_C2,refund_events,delivered_invalid_effective_timestamp_rows,0
D_C2,refund_events,eligible_time_invalid_version_rows,0
D_C2,refund_events,rows_checked,35263
D_C2,refund_events,invalid_utc_effective_at,0
D_C2,refund_events,invalid_integer_amount,0
D_C2,refund_events,nonpositive_integer_amount,0
D_C2,refund_events,invalid_currency,0
D_C2,refund_events,invalid_positive_version,0
D_C2,refund_events,orphan_refund_rows,0
D_C2,settlement_lines,delivered_invalid_effective_timestamp_rows,0
D_C2,settlement_lines,eligible_time_invalid_version_rows,0
D_C2,settlement_lines,rows_checked,346350
D_C2,settlement_lines,invalid_utc_effective_at,0
D_C2,settlement_lines,invalid_date_booking_date,0
D_C2,settlement_lines,invalid_integer_amount,0
D_C2,settlement_lines,invalid_currency,0
D_C2,settlement_lines,invalid_positive_version,0
D_C2,settlement_lines,blank_bank_id,0
D_C2,settlement_lines,blank_bank_id_unlinked,0
+ date -u +%FT%TZ
2026-11-28T19:58:25Z

```
