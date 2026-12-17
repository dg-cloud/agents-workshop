"""What if a customer asked the model about their money? One call to the model, and it cannot see the account.

This is the whole of "using an LLM": send messages, get text back. The model knows language and the world
up to its training date. It does not know this customer, this bank, or today's transactions, so the best
it can do is say so, and the worst is make up a number. Everything after this example closes that gap.
"""

from agent_workshop import bank
from agent_workshop.model import MODEL, client

QUESTION = "What did I spend on travel last month?"


def ask(question: str) -> str:
    # A model call is a list of messages in and one message out.
    # "system" tells the model who it is; "user" is what the customer typed.
    response = client().chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": f"You are the {bank.BANK} assistant. Today is {bank.TODAY}."},
            {"role": "user", "content": question},
        ],
    )
    return response.choices[0].message.content


if __name__ == "__main__":
    print("YOU:  ", QUESTION)
    print("MODEL:", ask(QUESTION))
    print("\nThe model has no way to look at the account. Next (1.2): give it one tool.")
