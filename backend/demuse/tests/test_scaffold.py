import demuse


def test_backend_package_imports() -> None:
    assert demuse.__name__ == "demuse"
