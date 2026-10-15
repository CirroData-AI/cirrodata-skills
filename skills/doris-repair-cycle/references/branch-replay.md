# Branch qualification and replay

Select the explicit repository, base ref, branch and caller-owned workspace from the operator's task.
Use `branch inspect` to show selected mappings and path changes. Inspection does not grant test or repair
qualification. 4.1 uses reviewed FE/BE/LOAD mappings; actual support is derived from bound runtime evidence.

For a bound run, use the same RUN_ID:

```bash
cirrodata-skills replay status --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
cirrodata-skills replay explain --workspace "$CIRRODATA_WORKSPACE" --run-id "$RUN_ID"
```

Save reviewed runtime paths and connection options once with `replay configure --make-option KEY=VALUE`.
It stores a profile in the run, executes nothing, and rejects repository, scope and approval overrides.
Additional options on `advance` override the saved runtime options for that step. Do not store credentials
in arguments; use the existing password environment variable. Runtime options are bound to the run baseline.

`replay advance` previews the authoritative next Make command; `--execute` executes one permitted step.
It stops at Candidate generation, repair/finalize and human Executor/commit gates, preserving the existing
Agent entry and tokens. It never loops through stages or executes arbitrary scenario text. The run's event
log records stage, time, command count and explicit runtime-option count for recovery measurement.

For runtime/test stages, advance enables topology checking, expected baseline matching and deployment
provenance. Configure the correct FE query port, BE health URL, artifact paths, versions and start times.
The preflight also checks standard suitePath UDF JAR references; explicitly add other dependencies with
`--udf-jar` in TEST_RUNTIME_ARGS. Inactive registrations, mismatched live node commits, missing artifacts
and incomplete Git ancestry require environment correction before the selected suites run.

Use `branch summary --workspace ... --run-id ... --run-id ...` to compare explicitly selected runs.
It derives levels from strict gates, reports missing qualification, and preserves baseline/platform scope.
4.1 tests_executed additionally requires observed topology matching the run baseline. Portable exported
evidence remains an audit copy; retain original bound reports for future assessment.
