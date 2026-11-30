```yaml
registry:
  brief:
  requirements:
  plan:
  status:
  risks:
  decisions:
  aliases:
```

# Status

_Written by `status` mode at session end, before `handoff` or `close-session`. Stays under 60 lines when filled. Every computed value comes from files read in the same turn; keys, order and value formats follow `references/status-contract.md`. The registry block above names the canonical file for each concept so audits find existing files first._

## Status block

_Why: one machine-readable block that the Project Dashboard and `close-session` read; prose stays out of it._

```yaml
updated:
position:
health:
  schedule:
  risk:
  decisions:
  outcome:
  overall:
next_milestone:
  id:
  baseline_date:
  current_target_date:
  forecast_date:
variance_working_days:
estimation_ratio:
  per_done_milestone:
  running_median:
decisions_pending:
oldest_needed_by:
changed_since_last:
risks_open:
blockers:
last_change_record:
unbased_estimates:
```

## Notes

_Why: holds what a field cannot (blocker detail, the reasoning behind a level, a measured outcome result); optional._
