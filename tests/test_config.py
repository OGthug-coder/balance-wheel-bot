from bot.config import DEFAULT_SPHERES, SPHERE_KEYS, SPHERE_COLORS, config


def test_default_spheres_count():
    assert len(DEFAULT_SPHERES) == 8


def test_sphere_keys_match():
    assert SPHERE_KEYS == [s.key for s in DEFAULT_SPHERES]


def test_all_spheres_have_colors():
    for key in SPHERE_KEYS:
        assert key in SPHERE_COLORS


def test_config_defaults():
    assert config.default_timezone == "Europe/Moscow"
    assert config.default_reminder_time == "21:00"
