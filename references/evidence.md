# Evidence and measurement
Define the research window before discovery. Collect publications from relevant creators, not random accounts. Prefer direct sources. Record only visible counts, accurate to the displayed precision; note if a count is rounded. A screenshot may be old; use its observation date if known. A link alone is not evidence of metrics.

## Comparative signals
- Use views for short video when visible; otherwise a comparable engagement metric such as likes or comments. Never add incomparable counts or use views as unique reach.
- Compare only when the baseline describes the same creator, platform, format, metric and similar elapsed publication age (e.g. 24–48h), with at least 3 comparable observations. A median can reduce the influence of extreme posts.
- A ratio of 2 or above is an editorial signal worth exploring, not proof of virality. Below that may still be relevant. No baseline: label performance unbenchmarked rather than claiming a viral hit.
- Separate unknown dates, out-of-window items, duplicate posts, and missing metrics. Relevance must be evaluated qualitatively by the agent, independently of the script.

## Script usage
Run Python 3.10+ with no extra libraries, from any working directory. Use an explicit private working path outside the skill for inputs and history.

```sh
python3 scripts/radar.py observations.json --history /private/project/seen.json --days 7
# After delivering selected results (use exact source_id values printed in the result):
python3 scripts/radar.py observations.json --history /private/project/seen.json --remember 'https://www.instagram.com/reel/Example/'
```

Example input shape (illustrative only, not real data):
```json
[
  {
    "source_url": "https://www.instagram.com/reel/Example/",
    "platform": "instagram",
    "author": "illustrative-account",
    "format": "reel",
    "published_at": "2026-01-09T10:00:00Z",
    "observed_at": "2026-01-10T10:00:00Z",
    "metrics": {"views": 12000},
    "baseline": {"metric": "views", "median": 4000, "sample_size": 5, "comparable": true}
  }
]
```
Use source_id instead of source_url for screenshots without links (prefix screenshot:). Dates must be ISO date or timezone-aware datetime. Unknown dates and metrics can be omitted. Set comparable to true only after manually verifying comparability; the script cannot verify it. Use --as-of ISO date/time for reproducible retrospective analyses. De-dup Instagram URL variants by shortcode, and other links by normalized URL excluding query and fragments (keep meaningful YouTube v query IDs). Review ambiguous IDs manually. The script does not fetch, publish, authenticate, or send data over any network.
