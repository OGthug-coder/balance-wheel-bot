import pytest
from bot.services.survey import (
    get_sphere_by_index,
    get_next_state_key,
    get_survey_steps,
)
from bot.config import DEFAULT_SPHERES


def test_get_sphere_by_index():
    s = get_sphere_by_index(0)
    assert s.key == "health"

    s = get_sphere_by_index(7)
    assert s.key == "mindfulness"

    assert get_sphere_by_index(100) is None


def test_get_next_state_key():
    assert get_next_state_key("health") == "career"
    assert get_next_state_key("fun") == "mindfulness"
    assert get_next_state_key("mindfulness") is None
    assert get_next_state_key("nonexistent") is None


@pytest.mark.asyncio
async def test_survey_steps_default():
    steps = await get_survey_steps([])
    assert len(steps) == 8
    assert steps[0]["key"] == "health"
    assert steps[0]["is_custom"] is False


@pytest.mark.asyncio
async def test_survey_steps_with_custom():
    custom = [
        {"id": 1, "emoji": "🎨", "name": "Art", "question": "Q?"},
        {"id": 2, "emoji": "🎵", "name": "Music", "question": "Q?"},
    ]
    steps = await get_survey_steps(custom)
    assert len(steps) == 10
    assert steps[8]["is_custom"] is True
    assert steps[8]["key"] == "custom_1"
