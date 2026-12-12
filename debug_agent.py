import traceback

from agent.factory import create_agent


agent = create_agent()

try:
    response = agent.run(
        "Use engineering_calculator to calculate 84000 * 0.15. "
        "Return the result and explain it."
    )

    print("\nFinal response:")
    print(response)

except Exception:
    traceback.print_exc()
