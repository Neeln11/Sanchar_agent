# Adaptive Dispatcher Live Validation

- **Workflow:** [.github/workflows/periodic_dispatcher.yml](file:///d:/GTA%206/.github/workflows/periodic_dispatcher.yml)
- **Live Run on `main`:** [48449470343](https://github.com/Neeln11/Sanchar_agent/actions/runs/48449470343) (`conclusion=success`, `5s`)
- **Verified Behavior:** Read `publication_schedule.json` (`v2.3.4.1-exp-1`), checked `slot_execution_state.json`, evaluated `07:04 IST` < `08:00 IST` first trigger, returned `due_count=0`, exposed zero tokens.
