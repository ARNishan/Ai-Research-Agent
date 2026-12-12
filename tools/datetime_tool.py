
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from smolagents import tool


@tool
def get_current_time(timezone_name: str) -> str:
    """
    Get the current date and time in a specified IANA timezone.

    Args:
        timezone_name: A valid IANA timezone identifier.
                       Examples: Asia/Dhaka, Europe/London, UTC.
    """

    try:
        timezone = ZoneInfo(timezone_name)

        current_time = datetime.now(timezone)

        return (
            f"Timezone: {timezone_name}\n"
            f"Current date and time: "
            f"{current_time.strftime('%Y-%m-%d %H:%M:%S %Z')}"
        )

    except ZoneInfoNotFoundError:
        return (
            f"Invalid or unavailable timezone: {timezone_name}. "
            "Use a valid IANA timezone such as Asia/Dhaka."
        )
