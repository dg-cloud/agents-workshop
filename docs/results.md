# Example run results

Status: current. Dated 2026-12-16.

Every example was run with `uv run workshop run <id>` on OpenAI, once on `gpt-4.1` and once on
`gpt-4.1-mini` (`WORKSHOP_MODEL=gpt-4.1-mini`). Azure OpenAI was not tested.

How the runs were made:

- Every run had no terminal attached, so 1.3, 2 and 5.2 took their one-question path and h1 approved the
  freeze on its own. The interactive paths (chat, page, approve prompt) are not covered by these logs.
- The `gpt-4.1-mini` runs used `main` on 2026-12-16. The `gpt-4.1` logs do not record a commit, and two of
  them (5.2 run 1, 6 run 2) fail in ways the code on `main` handles, so they were probably made on earlier code.
- Run times for `gpt-4.1` come from the runner's summary, in whole seconds. The `gpt-4.1-mini` logs record no
  run time.
- No `gpt-4.1` log exists for 4.2. Its README shows the `gpt-4.1-mini` output instead.
- On 2026-12-17, 1.4 was split into 1.4 (memory) and 1.5 (knowledge). The SDK example moved from 1.5 to 1.6. The table below uses the ids from the 2026-12-16 runs, so its 1.5 row is today's 1.6.

Model output changes from run to run. The outcome column says what one run did, so a different wording on
your machine is expected; a different outcome (a wrong total, a skipped step) is what the column helps you spot.

## Results

| Id | gpt-4.1 outcome | Exit, time | gpt-4.1-mini outcome | Exit | Excerpt in |
|---|---|---|---|---|---|
| 1.1 | Says it cannot see the account | 0, 3s | Same | 0 | [1_ask](../examples/1_ask/README.md#what-youll-see) (log `1.1`) |
| 1.2 | One tool call, travel $997.40 | 0, 4s | Same total | 0 | [1_ask](../examples/1_ask/README.md#what-youll-see) (log `1.2`) |
| 1.3 | One step, travel $997.40 | 0, 3s | Same total | 0 | [1_ask](../examples/1_ask/README.md#what-youll-see) (log `1.3`) |
| 1.4 | Saves the goal, recalls it, gives the 120-day rule; its category filter `Hotels` finds nothing | 0, 6s | Saves and recalls the goal, then tells the customer there is no Lisbon hotel charge (filter `hotel` found nothing) | 0 | [1_ask](../examples/1_ask/README.md#what-youll-see) (log `1.4`) |
| 1.5 | No log | none | Two lookups, October $684.00 against November $997.40 | 0 | [1_ask](../examples/1_ask/README.md#what-youll-see) (log `1.5`, mini) |
| 2 | Builds and edits the report; the report states $2,498.43 spent and dining $215.00 (correct: $2,493.73 and $216.00) | 0, 17s | Builds and edits the report; used remove and rewrite for the summary | 0 | [2_documents](../examples/2_documents/README.md#what-youll-see) (log `2`) |
| 3 | Lists 4 tools, `show_spending` carries its `ui://` page, total $2,493.73 | 0, 6s | Same | 0 | [3_mcp_apps](../examples/3_mcp_apps/README.md#what-youll-see) (log `3`) |
| 4.1 | Finds both charges, cites Card Terms v4, deadline March 3, 2027 | 0, 4s | Cites v4 but never looks up the charges and gives no date | 0 | [4_knows_you](../examples/4_knows_you/README.md#what-youll-see) (log `4.1`) |
| 4.2 | No log | none | Goal saved to SQLite and used in conversation 2; its travel figure $1,074.47 is wrong ($997.40 travel plus $27.07 fees is $1,024.47) | 0 | [4_knows_you](../examples/4_knows_you/README.md#what-youll-see) (log `4.2`, mini) |
| 4.3 | Disputes both copies, saves the corrected skill, follows it on the Streamly charge | 0, 11s | Disputes only the extra copy at first, saves the skill, follows it | 0 | [4_knows_you](../examples/4_knows_you/README.md#what-youll-see) (log `4.3`) |
| 5.1 | Duplicate to Disputes (D-7001 on T-5013), Gearloft to Fraud (card frozen) | 0, 11s | Same routing and result | 0 | [5_team/1_handoffs](../examples/5_team/1_handoffs/README.md#what-youll-see) (log `5.1`) |
| 5.2 run 1 | Check flags the correct combined figure $128.74 for subscriptions and bills, and the Editor changes it to $112.75, which makes the report wrong | 0, 13s | | | log `5.2` |
| 5.2 run 2 | Check catches $2,495.73 twice, the Editor corrects both to $2,493.73 | 0, 10s | | | [5_team/2_parallel_writers](../examples/5_team/2_parallel_writers/README.md#what-youll-see) (log `5.2-run2`) |
| 5.2 run 3 | No mismatches, 30 amounts checked | 0, 10s | | | log `5.2-run3` |
| 5.2 (mini) | | | Check catches dining $215.99 and the Editor fixes it; a sentence stating total spending as $3,022.53 is listed as unverified and stays wrong (fix in PR #4) | 0 | log `5.2` (mini) |
| 5.2 (mini, PR #4 code) | | | The Editor wrote every section itself and never called `draft_sections`; check finds no mismatches | 0 | log `5.2-after` (mini) |
| 5.3 | Merchant bank reports refund RF-88213, no dispute opened | 0, 9s | Same; its policy search returned v3 and v4 together and it still used v4 | 0 | [5_team/3_a2a](../examples/5_team/3_a2a/README.md#what-youll-see) (log `5.3`) |
| 6 run 1 | Attempt 1 fails review (wrong totals), attempt 2 passes, `/spending` answers in 2.5ms | 0, 14s | Attempt 1 fails the same way, attempt 2 passes, route answers in 2.4ms | 0 | [6_agent_api](../examples/6_agent_api/README.md#what-youll-see) (log `6`) |
| 6 run 2 | Rejected 3 times (`getattr`, then `time` imports refused); every question stays with the model. `main` now allows the lazy `time` import | 0, 15s | | | log `6-run2` |
| 6 runs 3 to 5 | Passes review on the first attempt; route answers in 1.7 to 2.4ms | 0, 11 to 13s | | | logs `6-run3` to `6-run5` |
| h1 | Pauses for approval, auto-approves (no terminal), card frozen | 0, 5s | Same | 0 | [homework/1_fraud_alert](../homework/1_fraud_alert/README.md#what-youll-see) (log `h1`) |
| h2 | 2 pass, 2 refused, the prompt change is blocked (197.70 against 216.00) | 0, 10s | 2 pass, 2 refused; the prompt change was ignored (total 216.00), so the output check passed | 0 | [homework/2_guardrails](../homework/2_guardrails/README.md#what-youll-see) (log `h2`) |

Log names refer to the run captures made on 2026-12-16. They are not kept in this repository; the excerpts
in each README are copied from them unchanged.

## Known problems seen in these runs

| Problem | Where | Status |
|---|---|---|
| A sentence stating a total that matches no single category is listed as unverified and left wrong | 5.2 on mini | Fix in PR #4, not merged |
| The agent writes a wrong total when nothing checks it | 2 on gpt-4.1, 4.2 on mini | Stop 2 and 4.2 have no check; 5.2 adds one in code |
| A small model ignores a prompt change, so the output guardrail has nothing to catch | h2 on mini | The guardrail compares the answer with code and passes a correct answer, whatever the prompt said |
| A category the bank does not use (`Hotels`, `hotel`) returns no transactions | old combined 1.4, 2026-12-16 | Gone with the split: 1.4 now lists the categories, and 1.5 ranks passages instead of a raw keyword search |
