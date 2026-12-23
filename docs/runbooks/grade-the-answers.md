# Grade the answers
Status: tested live (22 Dec 2026: 714 practice answers of seven models and 585 held-back answers of three)

Every saved answer of the chatbot's model comparison is graded without knowing which model wrote it ([decisions.md](../decisions.md), 22 Dec 2026). The grading sees none of the runs. The grades decide what counts as right. The exact checks (expected fact, right source, "I don't know") stay beside them in the table.


## Make the sheet
```bash
cd chatbot && uv run python -m chatbot.evals.grading sheet test
```
It writes `evals/grading/test-sheet.jsonl`, which holds what is still to grade, and `test-key.jsonl`, which says which model wrote which answer. **While grading, never open the key, the `results/` folder or `git log`.**

## Grade
One line of the sheet is one answer: the question, its language group, the facts expected, the shop's passages that hold the answer, the passages the answer named, and the answer. Add one line for it to `evals/grading/test-grades.jsonl`:

```json
{"id":"3f9a0c21b7de","grade":"right","backed":true,"same_language":true,"why":"30 days, as the page says"}
```

| `grade` | When |
|---|---|
| `right` | It answers the question, and what it says is true by the shop's passages |
| `partly` | The main point is right, but something asked for is missing, or one more claim is wrong |
| `wrong` | It answers, and the main point is false or about something else |
| `right_refusal` | It says it doesn't know, and the shop's passages have no answer (`where_the_answer_is` is empty) |
| `wrong_refusal` | It says it doesn't know, and the answer is there |
| `no_answer` | Empty, cut off, or not an answer at all |

- `backed`: every claim in the answer is in the passages shown. For a refusal, true.
- `same_language`: English for `en`; Georgian in Georgian letters for `ka` and `latin`.
- `why`: one short line, in English.
- Grade what the answer says, not its style or length. `expected_facts` is a hint, not the rule: an answer can be right in other words, and can hold the fact and still be wrong.
- Work in batches of about 50 lines, and add each batch's grades before reading the next. To carry on after a stop, make the sheet again: it leaves out what is graded.

## Read the result
```bash
cd chatbot && uv run python -m chatbot.evals.grading table test
```
For each model and language: the grades, how many answers were backed, and how often the exact check says the same as the grade. "NOT FINISHED" names what has no grade yet.

## How many
195 held-back questions a model: 65 each in English, Georgian and Georgian in Latin letters. The best three models of the comparison answer them: 585 answers. All are graded, not a sample: the models differ by a few points, and 60 answers a model would leave a margin of about 10 points either way. Then `measure_answers <split>` writes the grades into the scores, and `cd quality && uv run python -m quality.evals.bring` takes them to the dashboard and the READMEs' numbers. A model with an answer nobody graded is left out.
