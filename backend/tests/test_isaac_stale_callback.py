"""The Isaac Sim scripts never deregister a callback id kept from another stage.

Opening a file clears SimulationManager's callbacks and starts their ids again, so an id one
script kept may belong to another script once a new file is open (worklog 2026-11-30; the video
plan, Phase 3's "Why the runner sometimes does not start"). Isaac Sim is not in the backend's
environment, so its modules are replaced by small fakes here.
"""

from __future__ import annotations

import builtins
import sys
import types

import pytest

from moonwalkers.control import isaac_controls, isaac_runner
from moonwalkers.usd import isaac_recorder

SCRIPTS = [isaac_runner, isaac_controls, isaac_recorder]


class FakeSimulationManager:
    removed: list[int]

    @classmethod
    def deregister_callback(cls, uid: int) -> bool:
        cls.removed.append(uid)
        return True


@pytest.fixture
def isaac(monkeypatch: pytest.MonkeyPatch) -> types.SimpleNamespace:
    """Fake ``omni.usd`` (a stage id that can change) and SimulationManager (records removals)."""
    world = types.SimpleNamespace(stage_id=7)
    FakeSimulationManager.removed = []
    usd = types.ModuleType("omni.usd")
    usd.get_context = lambda: types.SimpleNamespace(get_stage_id=lambda: world.stage_id)  # type: ignore[attr-defined]
    omni = types.ModuleType("omni")
    omni.usd = usd  # type: ignore[attr-defined]
    manager = types.ModuleType("isaacsim.core.simulation_manager")
    manager.SimulationManager = FakeSimulationManager  # type: ignore[attr-defined]
    for name, module in {
        "omni": omni,
        "omni.usd": usd,
        "isaacsim": types.ModuleType("isaacsim"),
        "isaacsim.core": types.ModuleType("isaacsim.core"),
        "isaacsim.core.simulation_manager": manager,
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    world.removed = FakeSimulationManager.removed
    return world


def _keep(script: types.ModuleType, monkeypatch: pytest.MonkeyPatch, uid: int, stage: int) -> None:
    handle = ("simulation_manager", uid, stage)
    if script is isaac_recorder:
        handle = ("simulation_manager", uid, {}, stage)
    monkeypatch.setattr(builtins, script.HANDLE, handle, raising=False)


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda s: s.__name__.rsplit(".", 1)[-1])
def test_an_id_from_the_same_stage_is_deregistered(
    script: types.ModuleType, isaac: types.SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    _keep(script, monkeypatch, uid=2, stage=7)
    script.stop()
    assert isaac.removed == [2]
    assert getattr(builtins, script.HANDLE) is None


@pytest.mark.parametrize("script", SCRIPTS, ids=lambda s: s.__name__.rsplit(".", 1)[-1])
def test_an_id_from_another_stage_is_left_alone(
    script: types.ModuleType, isaac: types.SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    _keep(script, monkeypatch, uid=2, stage=7)
    isaac.stage_id = 8  # a file was opened since: id 2 may now be another script's
    script.stop()
    assert isaac.removed == []
    assert getattr(builtins, script.HANDLE) is None


def test_a_handle_kept_by_an_older_script_is_still_deregistered(
    isaac: types.SimpleNamespace, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A session that ran the scripts before this fix kept (api, uid) with no stage."""
    monkeypatch.setattr(builtins, isaac_runner.HANDLE, ("simulation_manager", 3), raising=False)
    isaac_runner.stop()
    assert isaac.removed == [3]
