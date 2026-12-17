"""What if the agent was the API? One /ask endpoint, and questions asked often become reviewed code.

An API usually starts as a list of endpoints someone designed up front. Here it starts as one endpoint,
POST /ask, answered by 4.1's agent. Every answer is logged with the tool calls behind it. When the same
kind of question has come in four times, a second agent writes a Python function from three of them, the
function is reviewed (allowed imports only, and it must reproduce the agent's answers, including the one
it never saw), and it gets its own route. From then on that kind of question costs no model call: it is
faster, cheaper, and gives the same answer every time.

This script drives the service in-process, so the whole story prints in order. To serve it on port 8769
and send your own questions: uv run python examples/6_agent_api/main.py --serve
"""

import sys
import time

from starlette.testclient import TestClient

from agent_workshop.trace import BLUE, GREEN, show
from service import HARDENING, PORT, SKILLS, agent, app  # noqa: F401  (agent is imported for `workshop explain 6`)

# Asked of the new route directly, through its own pattern, so the query parameters carry whatever
# names the Hardener chose.
DIRECT = "How much did I spend on shopping in November?"

REPEATED = [
    "How much did I spend on dining in November?",
    "How much did I spend on groceries in October?",
    "How much did I spend on travel in November?",
    # The current month, held back from the Hardener: date code that fits only past months fails here.
    "How much did I spend on dining in December?",
]


def timed(call):
    started = time.perf_counter()
    response = call()
    return response.json(), time.perf_counter() - started


def main() -> None:
    # The `with` block keeps one event loop for every request. Without it each request gets a fresh loop,
    # and the model client's open connections, made on the first loop, fail on the second.
    with TestClient(app) as client:
        drive(client)


def drive(client: TestClient) -> None:
    print("--- the same kind of question, four times: the model answers and the service logs each one ---")
    model_times = []
    for question in REPEATED:
        show("POST /ask", question, BLUE)
        body, _ = timed(lambda: client.post("/ask", json={"question": question}))
        model_times.append(body["model_seconds"])
        show("tools", str(body["tool_calls"]))
        show("answer", f"{body['answer']}  [{body['source']}, {body['model_seconds']:.2f}s]", GREEN, limit=None)

    print(f"\n--- routes now: {', '.join(r.path for r in app.routes)} ---")
    if not HARDENING:
        print("the Hardener never ran: the four questions were not answered with the same tools, so no kind "
              "of question reached four")
        return
    if not SKILLS:
        print("the Hardener ran, but its code failed review on every attempt, so every question still goes "
              "to the model")
        return
    skill = SKILLS[0]

    print("\n--- the new route, called directly ---")
    params = skill.match(DIRECT)
    if params is None:
        print(f"the route's pattern does not match {DIRECT!r}, so it is not called directly")
    else:
        query = "&".join(f"{k}={v}" for k, v in params.items())
        body, seconds = timed(lambda: client.get(skill.route, params=params))
        show(f"GET {skill.route}", query, BLUE)
        if "error" in body:
            show("error", body["error"], BLUE, limit=None)
        else:
            show("answer", f"{body['answer']}  [{body['source']}, {seconds * 1000:.1f}ms, no model call]", GREEN, limit=None)

    print("\n--- /ask again: a matching question goes to the route, anything else to the model ---")
    for question in ["How much did I spend on groceries in December?", "Can I still dispute the duplicate Lisbon hotel charge?"]:
        body, seconds = timed(lambda: client.post("/ask", json={"question": question}))
        show("POST /ask", question, BLUE)
        cost = f"{seconds:.2f}s" if body["source"] == "model" else f"{seconds * 1000:.1f}ms, no model call"
        show("answer", f"{body['answer']}  [{body['source']}, {cost}]", GREEN, limit=None)

    print(f"\nmodel answers took {min(model_times):.2f}-{max(model_times):.2f}s each; the reviewed route answers in milliseconds.")


if __name__ == "__main__":
    if "--serve" in sys.argv:
        import uvicorn

        uvicorn.run(app, host="127.0.0.1", port=PORT)
    else:
        main()
