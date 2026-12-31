# Log

- 2026-12-31 — The session agent maintains the decision summary and log. The README and handoff explain the kp 5 workflow and preserve the earlier results. (ADR-020)
- 2026-12-31 — The menu of a project begins with what fits it now, and Enter starts the agent with that request. The installer and `kp create` end with: type kp.
- 2026-12-31 — Guidance points to “set up this repo” when the summary is missing.
- 2026-12-31 — The pre-push hook refuses a summary that leaves out a decision, names a source that does not exist, tells a proposal as settled or is older than the decisions. Existing projects can update it with `kp guidance --restore`.
