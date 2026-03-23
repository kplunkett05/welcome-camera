import random
from datetime import datetime


def _format_time() -> str:
    """Format current time for speech, e.g. '3:45 pm' or '12:10 pm'."""
    now = datetime.now()
    return now.strftime("%-I:%M %p").lower()


def _time_greeting() -> str:
    hour = datetime.now().hour
    if 5 <= hour < 12:
        return random.choice([
            "Good morning",
            "Morning",
            "Hey, good morning",
        ])
    elif 12 <= hour < 17:
        return random.choice([
            "Good afternoon",
            "Hey, good afternoon",
            "Afternoon",
        ])
    elif 17 <= hour < 21:
        return random.choice([
            "Good evening",
            "Hey, good evening",
            "Evening",
        ])
    else:
        return random.choice([
            "Hey",
            "Hi there",
        ])


def _quick_return_greeting(name: str) -> str:
    """Gone less than 15 minutes."""
    return random.choice([
        f"Oh hey {name}, that was quick!",
        f"Back already, {name}?",
        f"That was fast, {name}!",
        f"Forgot something, {name}?",
        f"Oh, {name}! That didn't take long.",
    ])


def _late_return_greeting(name: str) -> str:
    """Back after 7/8 PM, been gone a while."""
    return random.choice([
        f"Hey {name}, you're back late! Long day?",
        f"There you are, {name}. Late night?",
        f"Hey {name}, welcome back. Cutting it close tonight!",
        f"{name}! Wasn't sure you were coming back tonight.",
        f"Hey {name}, burning the midnight oil?",
    ])


def _welcome_back_greeting(name: str) -> str:
    """Gone for a while (30+ minutes), normal hours."""
    return random.choice([
        f"Welcome back, {name}!",
        f"Hey {name}, welcome home!",
        f"There you are, {name}. Welcome back!",
        f"{name}! Good to see you.",
        f"Hey {name}! Welcome home.",
    ])


def _first_greeting(name: str) -> str:
    """First time seen today or no prior record."""
    time_greet = _time_greeting()
    return random.choice([
        f"{time_greet}, {name}!",
        f"{time_greet}, {name}. Welcome home!",
        f"Hey {name}! {time_greet}.",
    ])


def build_greeting(
    name: str,
    info: dict[str, str | None],
    minutes_gone: float | None = None,
) -> str:
    """Build a personable greeting based on context.

    Args:
        name: Display name of the person.
        info: Dict with optional keys: weather, calendar.
        minutes_gone: Minutes since last seen, or None if first time today.
    """
    hour = datetime.now().hour
    parts = []

    # Pick the right greeting based on how long they've been gone
    if minutes_gone is None:
        parts.append(_first_greeting(name))
    elif minutes_gone < 15:
        parts.append(_quick_return_greeting(name))
    elif minutes_gone > 120 and hour >= 20:
        parts.append(_late_return_greeting(name))
    elif minutes_gone > 60 and hour >= 19:
        parts.append(_late_return_greeting(name))
    elif minutes_gone > 30:
        parts.append(_welcome_back_greeting(name))
    else:
        parts.append(_first_greeting(name))

    # Time
    parts.append(f"It's {_format_time()}.")

    # Weather — keep it brief
    weather = info.get("weather")
    if weather:
        parts.append(weather)

    # Calendar — only if there are events
    calendar = info.get("calendar")
    if calendar and "no events" not in calendar:
        parts.append(f"Quick heads up, {calendar}.")

    return " ".join(parts)


def build_unknown_greeting() -> str:
    return random.choice([
        f"{_time_greeting()}! Welcome.",
        f"Hi there! Welcome.",
        f"Hello! Come on in.",
    ])


if __name__ == "__main__":
    # Test different scenarios
    info = {
        "weather": "It's 65 degrees and partly cloudy.",
        "calendar": "you have 2 events today: dentist at 3:00 pm, and dinner at 7:00 pm",
    }
    print("--- First time today ---")
    print(build_greeting("Kevin", info, minutes_gone=None))
    print()
    print("--- Quick return (<15 min) ---")
    print(build_greeting("Kevin", info, minutes_gone=8))
    print()
    print("--- Welcome back (30+ min) ---")
    print(build_greeting("Kevin", info, minutes_gone=90))
    print()
    print("--- Late return (past 8pm, test manually) ---")
    print(build_greeting("Kevin", info, minutes_gone=180))
    print()
    print("--- Unknown person ---")
    print(build_unknown_greeting())
