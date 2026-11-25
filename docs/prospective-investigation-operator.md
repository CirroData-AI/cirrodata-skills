# Paired read-only investigation preflight

Use the exact installed wheel and an existing, sealed engineering example or a small synthetic fixture. Locate this guide under the path printed by `cirrodata-skills root`. The engineering helper prints a spec. The journal runs the two explicitly supplied wheels offline. Both prepare steps use the ordinary installed bootstrap command. The published receipt stays in the evidence directory, separate from Git and labels.

## Create the case spec

The example assumes a clean local Git checkout with a relation-enabled index built for that exact checkout. Give each arm its original wheel, release manifest, and 40-character **control-plane tree** from that wheel's frozen build. The repo and index refer to the **investigated** source, whose commit and tree are obtained from the index and Git. The wheel files, dependency environment and original input must stay available throughout the test. The input must keep its original `.yaml`, `.yml` or `.json` suffix. The CLI recognizes `cirrodata.localization-input/v1` with a description, explicit behavior or illustrative SQL, and the two source policy flags set to false. It reads the SQL snippet as text.

```yaml
schema_version: cirrodata.localization-input/v1
case_id: synthetic-total
task_type: bugfix
description: The synthetic total_value calculation returns one extra unit.
reproduction:
  sql: SELECT total_value(2)
  expected: The result equals the supplied value.
source_policy:
  labels_available: false
  historical_patch_available: false
```

Replace the paths and tree IDs below with the locations and values from your sealed pair. Create the parent output directory first. `INPUT` is the input example above or the original structured issue file. Keep `QUERY` equal to the approved description. The helper calculates input and index hashes, reads both package manifests and prints the versioned `doris-prospective-12/v1` spec. Use `--scope engineering` for a previously excluded historical engineering fixture or `--scope synthetic` for the example above.

```sh
mkdir -p "$EXPORT"
cirrodata-skills evaluation prospective-spec \
  --batch-id engineering-fixtures --case-id synthetic-total --scope synthetic \
  --repo "$DORIS_CHECKOUT" --index-dir "$BOUND_INDEX" --input "$INPUT" --query "$QUERY" \
  --baseline "$OLD_WHEEL" "$OLD_MANIFEST" "$OLD_CONTROL_TREE" \
  --candidate "$NEW_WHEEL" "$NEW_MANIFEST" "$NEW_CONTROL_TREE" > "$EXPORT/spec.json"
```

## Run the paired journal

```sh
journal() {
  cirrodata-skills evaluation prospective-journal \
    --evidence-root "$EXPORT" --journal "$EXPORT/synthetic-total" "$@"
}
journal register --spec "$EXPORT/spec.json"
journal prepare --arm baseline
journal prepare --arm candidate
journal release
journal run --arm baseline
journal run --arm candidate
journal publish
```

`release` records a blocker until both arms have a durable original contract and matching hashes. A failed or interrupted command leaves the first receipt and any partial output in place. Run `journal recover --arm baseline` or `journal recover --arm candidate` to reconcile it. Unknown physical costs block that attempt. If the case must end before both arms are ready, call `journal publish` after the blocked release. It seals the preparation originals, the two arm states and the blocking receipt, and exits 1. Before-start arms record zero first-pass source bytes. The failed first pair remains available to the scorer. A controlled retry uses a distinct ID and reason, for example `journal prepare --arm baseline --attempt retry-001 --reason "diagnose interrupted process"` followed by `journal run --arm baseline --attempt retry-001`. Published results continue to refer to the original attempt.

Keep the export tree intact when moving it. The command receipts preserve old absolute path strings. Their evidence references are relative to the common export root. Engineering and synthetic outputs are for preflight. A prospective batch uses separately authorized locks, blinded labels and independent adjudication.
