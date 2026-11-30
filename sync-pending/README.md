# Outside the sync on purpose

**serpvet-ops** (server-a) runs SerpVet's one-shot jobs: benchmarks, SERP studies and checks. Its compose comes from
the SerpVet repo (`deploy/komodo/serpvet-ops.stack.yaml`), but its Environment holds the job to run and that job's
inputs (`JOB`, the question, test URLs), which change from run to run. A Resource Sync would reset them to whatever
a TOML file says on every execute, so this stack is Git-backed once in Komodo and keeps its Environment there.
Scheduled runs (0.3.0) set the job inputs through a Komodo Procedure instead.
