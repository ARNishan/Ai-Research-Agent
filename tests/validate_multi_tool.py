# tests/validate_multi_tool.py
"""
Phase 1 validation: multi-tool execution.

Checks:
1. Both tools ran (their real output appears in step observations)
2. Final answer matches ground truth
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from agent.factory import create_agent
from smolagents.memory import ActionStep

TASK = """Calculate 15% of 84,000 using the engineering_calculator.
Then find the current date and time in Asia/Dhaka using the get_current_time tool.
Finally, present both results in a structured response."""


def main():
    # Ground truth, computed independently of the agent
    expected_calc = "12600"
    dhaka_now = datetime.now(ZoneInfo("Asia/Dhaka"))
    expected_date = dhaka_now.strftime("%Y-%m-%d")

    agent = create_agent()
    final = agent.run(TASK, reset=True)

    print("\n" + "=" * 60)
    print("FINAL ANSWER:\n", final)
    print("=" * 60)

    all_observations = ""
    action_steps = [s for s in agent.memory.steps if isinstance(s, ActionStep)]

    for step in action_steps:
        obs = step.observations or ""
        all_observations += obs + "\n"
        print(f"\n--- Step {step.step_number} ---")
        print("Error      :", step.error)
        print("Observation:", obs[:500])

    final_text = str(final)

    checks = {
        "Calculator output in observations": expected_calc in all_observations,
        "Date in observations": expected_date in all_observations,
        "Calculator result in final answer": expected_calc in final_text.replace(",", ""),
        "Date in final answer": expected_date in final_text,
        "No step ended with error": all(s.error is None for s in action_steps),
    }

    print("\n" + "=" * 60)
    print(f"Steps used: {len(action_steps)}")
    for name, ok in checks.items():
        print(("PASS" if ok else "FAIL"), "-", name)


if __name__ == "__main__":
    main()