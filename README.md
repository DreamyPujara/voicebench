# voicebench

`voicebench` is a tiny offline Python standard-library tool for people prototyping voice-agent turn timing with synthetic event logs.

## User problem

A voice-agent builder needs a quick local check for: how long the agent waits after the user stops, whether users interrupt agent speech, and which turns are missing required events. This project does **not** do ASR, audio processing, phone calls, or network access.

## Demo

```bash
python tool.py examples/demo.json
python tool.py --format md examples/demo.json
```

Input is a JSON list of events with `session`, `turn`, `type`, and `t_ms`. Important event types are `user_start`, `user_end`, `agent_start`, and `agent_end`. JSON output is deterministic and remains the default; Markdown output is a deterministic human-readable report for quick reviews. Markdown table cells escape pipes and newlines from synthetic labels so unusual demo names do not break the table layout.

## Metrics reported

- `latency_ms.p50`, `p90`, `p95`, `max`: milliseconds from `user_end` to `agent_start` per complete turn.
- `interruptions`: `user_start` events that happen while an agent turn is active.
- `missing_events`: turns missing `user_end` or `agent_start`.
- `diagnostics`: malformed events and impossible negative latency.

## Tradeoffs and non-goals

The analyzer assumes small local JSON files and simple timestamp ordering. Percentiles use linear interpolation over complete turns only. It does not infer speaker identity, repair clocks, stream data, call services, or store personal data. Use synthetic data only.

## AI assistance and limitations

This version was produced with AI assistance. Review before relying on results; percentile math and interruption detection are intentionally simple and documented for small offline benchmarks.
