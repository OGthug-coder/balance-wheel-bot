from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from bot.config import DEFAULT_SPHERES, SPHERE_KEYS


class SurveyStates(StatesGroup):
    asking_health = State()
    asking_career = State()
    asking_finance = State()
    asking_relationships = State()
    asking_friends = State()
    asking_growth = State()
    asking_fun = State()
    asking_mindfulness = State()
    asking_custom = State()  # dynamic: uses data["custom_index"]
    completed = State()


STATE_BY_KEY = {
    "health": SurveyStates.asking_health,
    "career": SurveyStates.asking_career,
    "finance": SurveyStates.asking_finance,
    "relationships": SurveyStates.asking_relationships,
    "friends": SurveyStates.asking_friends,
    "growth": SurveyStates.asking_growth,
    "fun": SurveyStates.asking_fun,
    "mindfulness": SurveyStates.asking_mindfulness,
}


def get_sphere_by_index(index: int):
    """Get sphere info by its index in the default list."""
    if 0 <= index < len(DEFAULT_SPHERES):
        return DEFAULT_SPHERES[index]
    return None


def get_next_state_key(current_key: str) -> str | None:
    """Return the next sphere key after current, or None if last."""
    try:
        idx = SPHERE_KEYS.index(current_key)
        if idx + 1 < len(SPHERE_KEYS):
            return SPHERE_KEYS[idx + 1]
    except ValueError:
        pass
    return None


async def get_survey_steps(custom_categories: list[dict]) -> list[dict]:
    """Build the full list of survey steps (default + custom)."""
    steps = []
    for s in DEFAULT_SPHERES:
        steps.append({
            "key": s.key,
            "emoji": s.emoji,
            "name": s.name,
            "question": s.question,
            "is_custom": False,
        })
    for cat in custom_categories:
        steps.append({
            "key": f"custom_{cat['id']}",
            "emoji": cat["emoji"],
            "name": cat["name"],
            "question": cat["question"],
            "is_custom": True,
            "category_id": cat["id"],
        })
    return steps
