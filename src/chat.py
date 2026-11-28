"""Talk to the agent by typing (no voice). Useful for trying things out.

Run:  python -m src.chat            (uses data/bellas.db)
Type 'quit' to end. Tool calls are shown in grey so you can see what the agent did.
"""
from src import tools as T
from src.agent import Agent

GREY, END = "\033[90m", "\033[0m"


def main():
    con = T.connect()
    agent = Agent(con)
    print("Bella's phone assistant (type 'quit' to hang up)\n")
    print("Agent: Hello, Bella's, how can I help?")
    shown = 0
    while True:
        try:
            text = input("You:   ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit", "bye"}:
            break
        if not text:
            continue
        reply = agent.reply(text)
        for t in agent.trace[shown:]:
            print(f"{GREY}  [{t['tool']}({t['args']}) -> {str(t['result'])[:160]}]{END}")
        shown = len(agent.trace)
        print(f"Agent: {reply}\n")


if __name__ == "__main__":
    main()
