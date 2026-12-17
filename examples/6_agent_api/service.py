"""The bank agent as an HTTP service, with routes that grow out of the questions people ask.

    POST /ask  {"question": "..."}   answered by the agent, or by a reviewed route when one fits
    GET  /log                        every question the model answered, with the tool calls it made
    GET  /<route>?<params>           added at runtime once a kind of question has been hardened

Each model answer is logged with its tool calls. Questions answered with the same set of tools count as
one kind; the argument names are left out, because the model fills optional ones (an end date) on some
calls and not others. The fourth time a kind comes up, the Hardener writes code for it (hardening.py);
code that passes review gets its own route and /ask stops sending that kind to the model.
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
# One entry each time the Hardener was asked: the kind of question and whether a route came out of it.
HARDENING: list[dict] = []


def _shape(calls: list[tuple[str, dict]]) -> tuple:
    # The values change from question to question (dining, groceries), and so do the optional arguments
    # the model chooses to fill; the set of tools stays the same.
    return tuple(sorted({name for name, _ in calls}))


async def _maybe_harden(shape: tuple) -> None:
    same_kind = [r for r in LOG if _shape(r.calls) == shape]
    if len(same_kind) != REPEATS_BEFORE_HARDENING or not shape:
        return
    show("service", f"{len(same_kind)} questions answered with the same tools {shape}: asking the Hardener", BLUE)
    skill = await harden(same_kind, taken={r.path for r in app.routes})
    HARDENING.append({"tools": shape, "route": skill.route if skill else None})
    if skill:
        SKILLS.append(skill)
        # Routes can be added to a running Starlette app; the next request sees the new route.
        app.router.routes.append(Route(skill.route, _route_for(skill), methods=["GET"]))


def _route_for(skill: Skill):
    async def endpoint(request: Request) -> JSONResponse:
        missing = [p for p in skill.params if not request.query_params.get(p)]
        if missing:
            return JSONResponse({"error": f"missing query parameters: {', '.join(missing)}"}, status_code=400)
        params = {p: request.query_params[p] for p in skill.params}
        try:
            return JSONResponse({**skill.answer(**params), "source": f"GET {skill.route}"})
        except Exception as error:  # reviewed code can still fail on input the review never tried
            return JSONResponse({"error": f"{type(error).__name__}: {error}"}, status_code=500)

    return endpoint


async def ask(request: Request) -> JSONResponse:
    question = (await request.json())["question"]

    # A reviewed route answers its kind of question in code: same answer, no model call, no tokens.
    for skill in SKILLS:
        if (params := skill.match(question)) is not None:
            try:
                return JSONResponse({**skill.answer(**params), "source": f"GET {skill.route}", "params": params})
            except Exception as error:  # the code failed on this question, so the model answers it instead
                show("service", f"GET {skill.route} raised {error!r}; asking the model", BLUE)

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
