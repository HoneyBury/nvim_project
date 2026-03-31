from demo import greet


def test_greet() -> None:
    assert greet("nvim") == "hello, nvim"
