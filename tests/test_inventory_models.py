"""Basic smoke tests for the inventory models package."""


def test_package_imports() -> None:
    import inventory_models  # noqa: F401

    assert inventory_models is not None
