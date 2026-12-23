# The overnight measurement run
Status: built. The model comparison finished on 22 Dec 2026 with the hosted models; the other steps were tried with canned answers only ([how to run it](../runbooks/run-the-measurement.md))

## What people get
One command that makes every number the three READMEs need, in English and Georgian, and can be stopped and started again without losing or repeating work.

```bash
harness/overnight            # run what is left, until everything is measured or nothing more can be tonight
harness/overnight --list     # what is done, what is left, and what each step still needs
harness/overnight --only "goes public"   # only the steps with this in their name
```

## How it works
`harness/overnight.toml` is the plan: one step for each result file. A step names its folder, its command, the one model it asks and about how much it needs. `harness/overnight` reads the plan and runs the steps one after another through `harness/heavy` ([ADR 0010](../adr/0010-one-heavy-job-at-a-time.md)), under `caffeinate`, so the Mac stays awake.

**One model for each step.** Every eval runner asks the model it was given and no other. None goes through the gateway's fallback. The red team, which attacks the running programs, starts its own gateway with `ONLY_MODEL` set, and a reply from any other model counts as "not tried".

**A step ends in one of three ways.**

| Exit | Means | What the run does |
|---|---|---|
| 0 | Everything in its result file is there | Marks it done |
| 75 | A limit stopped it. What it had is saved | Leaves that allowance alone until it starts again, and goes on with steps on other models |
| other | It broke | Shows the last lines, goes on with the rest, and ends with a failure |

Nothing is kept about progress except the result files: a step that is run again skips what is saved. So the same command after a stop, a crash or a second night carries on.

**Allowances.** Each has its own day ([gemini.md](../platforms/gemini.md), [cloudflare-workers-ai.md](../platforms/cloudflare-workers-ai.md)).

| Allowance | Day starts (Tbilisi) | How the run stays inside |
|---|---|---|
| Each Gemini model | 12:00 | It runs into Google's own "per day" answer, which costs nothing, and stops there |
| Cloudflare, the whole account | 04:00 | Its own budget of 5,000 neurons a day of the 10,000 (`--cloudflare-neurons` raises it on the paid plan). A step starts only if what it needs still fits. Runners report what they used, and it is written to `.cache/overnight/spent.json` |

A limit for a minute is waited out inside the runner. A step a limit stopped is tried again an hour later. When only such steps are left, the run waits for that hour if it comes before `--until` (default 09:00), and stops with 75 and the list of what is left if not, or at once with `--no-waiting`.

**With Cloudflare's paid plan or without.** The plan needs about 12,300 neurons on Cloudflare before stage two, and at most 17,000 more for it. DeepSeek needs the paid plan, and Qwen more than our free 5,000 a day, so the comparison waits for the plan. GLM 5.3 is put off (the owner, 22 Dec 2026): it alone was guessed at 52,000.

| | Budget a day | Cloudflare part takes | Costs |
|---|---|---|---|
| Free plan | 5,000, so the public chat keeps the other half | the agent on Gemma, Gemma and gpt-oss-120b on the practice questions, and part 3: one day | nothing |
| Workers Paid ($5 a month) | `--cloudflare-neurons 15000`, then `20000` for stage two | one day for stage one, a second for stage two | about $0.20, at most about $0.35 ([how it was guessed](../decisions.md)); the run stops itself at $3 in all (`cloudflare_neurons_in_all`) |

The paid plan has no cap of Cloudflare's own, so the run's budget is what keeps it small, with the daily stop the live chat's thread is building ([live-chat.md](live-chat.md)). The run will stop and carry on at that stop like at any other limit, once its answer is known. DeepSeek V4.1 Flash, the newer model in the chatbot's comparison, runs only on the paid plan.

**Which model goes public.** The model comparison comes first and ran alone on 22 Dec 2026. The rule that picks the demo's model was written before any measuring ([decisions.md](../decisions.md), 22 Dec 2026).

**The comparison of seven models** (22 Dec 2026): Gemma 4 26B, Qwen 3.8 27B, DeepSeek V4.1 Flash, gpt-oss-120b, GLM 5.3, Inkling 2 Small and Gemini 3.5 Flash-Lite. Same prompt, temperature 0, thinking at each model's lowest setting, and the live chat's own search (`--live-search`), so a model is measured on the passages the demo would give it. Stage one: all seven on the practice questions, in English, Georgian and Georgian in Latin letters. Stage two: the best three on the held-back questions, whose numbers the README reports, and as the order agent. Speed is measured with the models taking turns ([runbook](../runbooks/run-the-measurement.md)). Columns: right answers by language as graded, seconds (p50, p95), and cost for 1,000 answers. `quality.evals.bring` takes the tables to the dashboard and the READMEs. Every Cloudflare call carries `cf-aig-gateway-id: kazbek-dev`, so none of it counts against the demo's $0.50 a day ([ai-spend-stop.md](ai-spend-stop.md)). No model runs on the Mac.

**What it measures.** `harness/overnight --list` prints this from the plan, with today's state.

| Part | Steps | Models |
|---|---|---|
| Chatbot | Search options. Practice questions: two prompts, the second search, and the five models. The judge of groundedness. Held-back questions for the best three | Gemma 4 26B, Qwen 3.8 27B, DeepSeek V4.1 Flash, gpt-oss-120b and Gemini 3.5 Flash-Lite. Judge: Gemini 3.8 Flash, and blind grades afterwards ([how](../runbooks/grade-the-answers.md)) |
| Order agent | Practice cases: detailed and short instructions, with and without the sub-agent. Held-back cases three times for the reported hosted model, once for the others | Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite; Gemma 4 26B on the practice cases |
| Quality | Judges against the 40 labels. Near-same questions. Reuse of kept replies. (The red team left this run on 22 Dec 2026: it now attacks the live site's models, in their order.) The dashboard's model table | Gemini 3.1 Flash-Lite and Gemini 3.8 Flash as judges |

**How long.** On the paid plan Cloudflare fits in one night. Gemini 3.5 Flash-Lite doesn't: about 1,490 requests at 500 a day are three of its days. Started in the evening and left on, the run is finished shortly after noon two days later; run only at night, it takes three nights.

## Rules it must follow
- **A result file names one model.** A runner never swaps a model for another, and a file is never reported while it is unfinished: the tables say "NOT FINISHED".
- **Cloudflare stays under its free 10,000,** because going over blocked the account for longer than a day ([decisions.md](../decisions.md)). The public chat's 300 questions a day, about 2,100 neurons, need room too.
- **One heavy job at a time** (ADR 0010).
- **No made-up numbers** (rule 8): a step that could not finish leaves no number.
- **Keys stay in `chatbot/.env`.** The tool hands the file's path to `uv run`; it never reads it.

## Edge cases
- **On battery.** The run refuses to start: `caffeinate` can't keep a Mac on battery awake with the lid shut, and the run takes days. `--on-battery` overrides.
- **The lid.** Shut, without a screen attached, the Mac sleeps whatever `caffeinate` says. Leave it open.
- **A step that keeps failing.** Tried once a run. The other steps go on.
- **A step bigger than the budget.** It fails at once and says which number to raise; smaller steps go on. A step that only doesn't fit today waits for tomorrow, and the steps after it still get their turn.
- **Cloudflare still blocked after its day started.** Seen on 22 Dec 2026. The step ends with 75 again, and the run tries once an hour.
- **Started twice.** The second waits for the first, as every heavy job does.
- **Stopped with Ctrl-C.** The step under way is charged what it reported, or what the plan says it needs if it reported nothing, so the next start the same day can't go over the budget. The programs a step started are stopped with it.
- **Near-same questions.** That one step keeps nothing when a limit stops it, and starts over. It is about 120 calls.
- **The agent's instructions.** They still say "Kazbegi Outdoor". They are changed to "Kazbek" in one pull request with the first run of the agent's practice cases, because the check `agent.evals.replay` wants the two together.

## Settled while grilling
- **Why not send every eval through the gateway, with one model pinned?** The runners already ask a model directly, and the gateway would add its kept replies: a second question answered from memory in 0.6 seconds would be counted as the model's speed. Only the red team needs the running programs, so only it gets `ONLY_MODEL`.
- **Why a budget for Cloudflare and none for Gemini?** Reaching Gemini's limit costs nothing: it says "per day" and the same call works after noon. Going over Cloudflare's cost more than the rest of that day, and the public chat shares the account ([decisions.md](../decisions.md), 22 Dec 2026).
- **Are three passes of the agent's held-back cases worth three Gemini days?** Yes: "solved every time" is the number that tells a lucky pass from a reliable one ([agent-evals.md](agent-evals.md)). The plan puts one pass of everything first, so every README has its numbers after the first Gemini day, and the two extra passes only add that one row.
- **How does `--list` know what is done without running anything?** It can't from the result files alone, which differ by part. So a step that ends with 0 is also noted in `.cache/overnight/done.json` with its command. `--fresh` forgets the notes. A note can be older than a changed prompt; the runner's own table still says "NOT FINISHED" then, and that table is what a README is written from.
- **Does this break "parts don't import each other" (ADR 0008)?** No. Exit 75 and the `USED` line are an agreement, written in [ADR 0017](../adr/0017-an-eval-step-asks-one-model.md), and each part has its own few lines for it.
- **What does Cloudflare answer when its day is used up?** Its text says "used up your daily free allocation" (seen 22 Dec 2026). The status code wasn't written down, so the runners go by the words "daily" or "per day" in any refusal.
- **A judge's own limit?** Gemini 3.8 Flash and 3.1 Flash-Lite have limits we haven't seen. A step stops at them like at any other and carries on the next day.
- **Why the live search and not the computer's?** The computer's search has a reranker and the live chat's has none, so the two hand a model different passages. The table picks the demo's model, so it must read what the demo reads. Each question's vector is made once and kept in `chatbot/.cache/`, so all models read the same passages. The passages found are part of each answer's settings, so only a question that finds other pages is asked again. The two prompts and the second search stay on the computer's search, whose reranker score they need, and are not in the table.
- **Which hard blocks does this need?** None new. It reaches only our own programs and the two model services, and pushes nothing.

## Done when
A try-out with canned answers shows a step stopping at a day's limit with what it had saved, the run going on with another model's step, and a second start asking only what was missing, from the same model. Then the full run, when the site is finished.

**The try-out, 22 Dec 2026.** The real `harness/overnight`, `harness/heavy` and `agent.evals.run`, against a small server of canned answers that gave model A nine calls a day. The agent's 38 practice plays, on two models:

| Start | Model A | Model B | The run ended with |
|---|---|---|---|
| First | stopped after 9 calls, 9 plays saved | 38 plays, done | 75 |
| Second, same day | refused at once, nothing lost | not started again | 75 |
| Third, the next day | the other 29 plays, done | not started again | 0 |

No play was saved twice, no call was made twice (38 answered for each model), and each file names one model. This is not a run against a real service.
