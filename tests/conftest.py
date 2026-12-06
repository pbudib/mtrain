"""Shared fixtures: a copy of the synthetic bank, an isolated database, a
controllable clock and scripted keyboard input."""
import io
import shutil
from pathlib import Path

import pytest

from mtrain import config as configmod
from mtrain.cli import App
from mtrain.ui import Scripted

SYNTHETIC = Path(__file__).parent / "bank"


class FakeClock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t

    def advance(self, seconds):
        """A scripted 'key' that lets time pass instead of pressing anything."""
        def step():
            self.t += seconds
        return step


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Never touch the real configuration, bank, records or cache."""
    monkeypatch.setenv("MTRAIN_CONFIG", str(tmp_path / "no-config.toml"))
    monkeypatch.setenv("MTRAIN_DB", str(tmp_path / "records.sqlite"))
    monkeypatch.setenv("MTRAIN_BANK", str(tmp_path / "bank"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "cache"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("EDITOR", "true")
    monkeypatch.delenv("VISUAL", raising=False)
    shutil.copytree(SYNTHETIC, tmp_path / "bank")
    return tmp_path


@pytest.fixture
def bank_dir(isolated):
    return isolated / "bank"


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def make_app(clock):
    apps = []

    def make(inputs=()):
        app = App(cfg=configmod.load(), keys=Scripted(inputs), clock=clock, out=io.StringIO())
        apps.append(app)
        return app

    yield make
    for app in apps:
        app.close()


def output(app) -> str:
    return app.out.getvalue()
