"""Keep every test's database and copied evidence outside the live demo."""
import pytest

from backend.database import init_db


@pytest.fixture(scope="session", autouse=True)
def isolated_runtime(tmp_path_factory):
    directory = tmp_path_factory.mktemp("runtime")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("SEMPATHIPPU_DB_PATH", str(directory / "tests.db"))
        patch.setenv("SEMPATHIPPU_ASSETS_PATH", str(directory / "assets"))
        init_db()
        yield


@pytest.fixture(autouse=True)
def restore_database_environment():
    # Older tests select their own database directly through os.environ.
    import os
    original = os.environ["SEMPATHIPPU_DB_PATH"]
    yield
    os.environ["SEMPATHIPPU_DB_PATH"] = original
