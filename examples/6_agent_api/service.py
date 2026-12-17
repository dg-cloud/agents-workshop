"""The bank agent as an HTTP service, with routes that grow out of the questions people ask.

    POST /ask  {"question": "..."}   answered by the agent, or by a reviewed route when one fits
    GET  /log                        every question the model answered, with the tool calls it made
    GET  /<route>?<params>           added at runtime once a kind of question has been hardened

Each model answer is logged with its tool calls. Questions whose calls have the same shape (the same tools
with the same argument names) count as one kind. The fourth time a kind comes up, the Hardener writes code
for it (hardening.py); code that passes review gets its own route and /ask stops sending that kind to the
model.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from agents import Runner
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

from agent_workshop.chapters import load
from agent_workshop.trace import BLUE, show
from hardening import Skill, harden

PORT = 8769
# Three questions to show the Hardener, and one more it never sees, to test its code on.
REPEATS_BEFORE_HARDENING = 4

base = load("4.1").agent
agent = base.clone(
    name="Bank API",
    instructions=base.instructions
    + " Your answers are returned by an API, so keep them to one or two sentences. When a question names a "
    "spending category, use get_transactions with that category. State totals to the cent.",
)


@dataclass
class Record:
    question: str
    calls: list[tuple[str, dict]]
    answer: str


LOG: list[Record] = []
SKILLS: list[Skill] = []


def _shape(calls: list[tuple[str, dict]]) -> tuple:
    # The values change from question to question (dining, groceries); the tools and argument names do not.
    return tuple(sorted({(name, tuple(sorted(k for k, v in args.items() if v))) for name, args in calls}))


async def _maybe_harden(shape: tuple) -> None:
    same_kind = [r for r in LOG if _shape(r.calls) == shape]
    if len(same_kind) != REPEATS_BEFORE_HARDENING or not shape:
        return
    show("service", f"{len(same_kind)} questions with the same tool calls {shape}: asking the Hardener", BLUE)
    skill = await harden(same_kind)
    if skill:
        SKILLS.append(skill)
        # Routes can be added to a running Starlette app; the next request sees the new route.
        app.router.routes.append(Route(skill.route, _route_for(skill), methods=["GET"]))


def _route_for(skill: Skill):
    async def endpoint(request: Request) -> JSONResponse:
        params = {p: request.query_params.get(p, "") for p in skill.params}
        return JSONResponse({**skill.answer(**params), "source": f"GET {skill.route}"})

    return endpoint


async def ask(request: Request) -> JSONResponse:
    question = (await request.json())["question"]

    # A reviewed route answers its kind of question in code: same answer, no model call, no tokens.
    for skill in SKILLS:
        if (params := skill.match(question)) is not None:
            return JSONResponse({**skill.answer(**params), "source": f"GET {skill.route}", "params": params})

    started = time.perf_counter()
    result = await Runner.run(agent, question)
    # Timed here, before any hardening, so the number is the cost of one model answer.
    seconds = round(time.perf_counter() - started, 2)
    calls = [
        (item.raw_item.name, json.loads(item.raw_item.arguments or "{}"))
        for item in result.new_items
        if item.type == "tool_call_item"
    ]
    LOG.append(Record(question, calls, str(result.final_output)))
    await _maybe_harden(_shape(calls))
    return JSONResponse(
        {"answer": str(result.final_output), "source": "model", "tool_calls": calls, "model_seconds": seconds}
    )


async def log(request: Request) -> JSONResponse:
    return JSONResponse([r.__dict__ for r in LOG])


app = Starlette(routes=[Route("/ask", ask, methods=["POST"]), Route("/log", log, methods=["GET"])])
