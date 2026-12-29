"""Check that the installed simulation package is available."""


def test_package_import():
    import battle_world

    assert battle_world.__name__ == "battle_world"
