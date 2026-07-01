# Prompt for Google Antigravity

Paste this into Antigravity once you've opened this project folder, to have an
agent extend it further (tournament-wide dashboard, deployment, etc).

---

This is a Flask app called "Match Sentiment" that analyzes fan reaction to a
football match by pulling YouTube comments and news coverage, running them
through a Hugging Face sentiment model, and showing an overall verdict plus
a per-review breakdown. The entry point is `app.py`, frontend is in
`templates/index.html` + `static/`.

Please extend it to support tracking sentiment across an entire tournament
instead of one match at a time:

1. Add a `matches.json` file listing tournament fixtures (team_a, team_b, date)
2. Add a route that loops `/api/analyze` logic across every fixture and caches
   results to a local SQLite database (one row per match: query, summary JSON,
   timestamp) so repeated requests don't re-fetch from YouTube/News every time
3. Add a tournament dashboard page (`/dashboard`) showing every analyzed match
   as a card with its verdict score and label, sorted by date, linking through
   to the existing single-match results view
4. Add a "Refresh" button per match that re-runs the analysis and updates the
   cached row (in case more comments/articles have appeared since)
5. Keep the existing visual language (pitch-night theme, possession bar,
   Rajdhani/Inter typography) consistent across the new dashboard page

Test the new dashboard in the browser as you build it — submit a couple of
fixtures, confirm the dashboard renders correctly, and check that re-running
an existing match updates rather than duplicates its row.
