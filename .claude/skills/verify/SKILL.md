---
name: verify
description: Try this project's app the way a visitor does, in a real browser with made-up customers, and keep the proof. Use before the review of any change to what the app does, to reproduce a bug in the running app, or to check that a feature still works.
---

# Verify

Three programs and a site: the quality gateway (8330), the chatbot (8310), the order agent (8320) and the demo site (5183). `harness/app` runs them, `harness/try` drives them. Run every command from the root of the worktree that has the change.

## Launch
```bash
harness/app start                # all four, in about 5 seconds
harness/app start gateway agent  # only some; the chatbot and the agent need the gateway
harness/app start --set 'agent.AGENT_FAULTS={"track_parcel": -1}'   # with a setting changed
```
The site needs `cd site && npm ci` once in each worktree. The programs load the model keys themselves, from the main checkout. Their data is new at every start.

To see a code change, `stop` and `start` again. Only the site reloads by itself.

## Doctor
```bash
harness/app doctor
```
Every line must say `ok`. `FAIL … belongs to a program this folder didn't start` means another worktree is running the app: find out whose it is and wait, or ask. `FAIL … the code has changed` covers edits you haven't committed too.

## Drive
Find the feature in [features/README.md](features/README.md), open its page, and run the journeys it names:
```bash
harness/try --list
harness/heavy harness/try chat-answer agent-cancel
```
`harness/heavy` waits for the Mac's turn. A changed feature with no journey gets one in `harness/try`, in the same merge.

A journey is done when each of its checks passed **and** you opened its pictures. A check can't see that something looks wrong.

## Evidence
Each run leaves `.cache/verify/evidence/<time>/<journey>/`: numbered pictures, and `found.json` with every check and what was seen. Git ignores it. The merge's page says after "Tried:" which journeys ran, what you saw, and the date.

## Cleanup
```bash
harness/app stop
```
It ends only what this folder started, and deletes its data and logs (`.cache/verify/run`). Copy a log you need first. The evidence stays until the worktree goes.

## Helpers
| Command | What it does |
|---|---|
| `harness/app start [part ...] [--set part.NAME=value]` | Starts the parts and waits until each can be used |
| `harness/app doctor` | Says whether the app is worth driving. Changes nothing |
| `harness/app stop` | Ends what it started and deletes what that wrote |
| `harness/try <journey ...> [--site <address>]` | Plays journeys, three at a time, and saves the proof |

When these pages and the app disagree, `/maintain-verification-skill` puts them right.
