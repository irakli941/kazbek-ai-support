"""The gate in harness/checks. It plays the saved replies of the reported model through today's code
and tools, without a model, and fails when

- a case that was right is wrong now, or
- the instructions or tools changed since the replies were saved."""

import asyncio
import sys

from agent.evals.cases import load_cases, plays
from agent.evals.playing import Recording, in_memory, play_case, stamp
from agent.evals.results import Line, read
from agent.evals.scoring import judge
from agent.services.files import ShopFiles, load_shop
from agent.services.host import MODELS
from agent.services.runner import Agent
from agent.services.settings import Settings

REPORTED = MODELS[0].rsplit("/", 1)[-1]  # the live agent's model


def agent_for(line: Line, shop: ShopFiles, settings: Settings) -> Agent:
    model = Recording(line.model, line.replies)
    return Agent([model], shop, settings.store_dir, server=in_memory)


async def replay(lines: list[Line]) -> list[str]:
    """What is wrong now, one line for each. Empty is good."""
    settings = Settings()
    shop = load_shop(settings.store_dir)
    if not lines:
        return ["nothing is saved yet, run agent.evals.run"]
    if lines[-1].stamp != await stamp(agent_for(lines[-1], shop, settings)):
        return [
            (
                "The instructions or tools changed after the last measurement, so its numbers are "
                f"about another agent. Run agent.evals.run --model {MODELS[0]} --split dev."
            )
        ]
    saved = {line.outcome.play: line for line in lines if line.run == 1}
    found = {play.id: play for play in plays(load_cases())}
    must = [play.id for play in plays(load_cases(), "dev")]
    wrong = [f"{name} was never played" for name in must if name not in saved]
    for name in found.keys() & saved.keys():
        case, line = found[name].case, saved[name]
        if judge(case, line.outcome).solved:
            now = judge(case, await play_case(agent_for(line, shop, settings), found[name]))
            wrong += [f"{name}: {problem}" for problem in now.problems]
    return wrong


def main() -> None:
    wrong = asyncio.run(replay(read(REPORTED)))
    print("\n".join(wrong) or "Every saved case still ends the way it did.")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
