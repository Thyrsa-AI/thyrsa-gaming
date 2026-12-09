# Costs

What the game's backend really costs, from what is really measured.

## Data model

No new tables for storage and API calls: bytes come from the storage folders, calls from the API call log ([monitoring](monitoring.md)). AI use needs one row per call:

| Table | Fields |
|---|---|
| `ai_calls` | `feature` (what asked: concept art, code review), `model`, `tokens_in`, `tokens_out`, `cost` (as recorded at call time), `failed`, `at` |

## Rules

- **Only what is metered.** A source with no rows is shown as **"not metered"**, never as zero. A zero that means "we did not measure" is the most expensive number on the page.
- **Record the cost when the call is made,** at the price that applied then. Recomputing last month's calls at today's prices rewrites history.
- **Never round a real amount to nothing.** A tiny amount is shown with more decimals rather than as 0.00.
- **Group two ways:** by feature (what is it for?) and by model (what is it on?). The top few lines of each are the page.
- **Failed calls are counted and shown.** They usually still cost something.
- Nothing here is an estimate or a forecast. If you add one, label it as one.

## How we proved it

A pattern from our own backend (a pure totals function with unit tests). **Not** in this repo's reference code yet.
