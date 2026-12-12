from agent.factory import create_agent
from smolagents import GradioUI


def main():

    agent = create_agent()

    print("Starting AI Research Agent UI...")

    GradioUI(
        agent,
        reset_agent_memory=False
    ).launch(
        share=False,
        server_name="127.0.0.1",
        server_port=7860
    )


if __name__ == "__main__":
    main()