from pathlib import Path

ROOT_WEBULL_SCRIPT = (Path(__file__).resolve().parent.parent / "test_webull_connection.py").resolve()


def pytest_ignore_collect(collection_path, config):
    return Path(collection_path).resolve() == ROOT_WEBULL_SCRIPT
