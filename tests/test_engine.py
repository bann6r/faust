"""Tests for Faust's engine-side frame bookkeeping."""

from faust.engine import Engine


def test_engine_starts_idle() -> None:
    engine = Engine()

    assert engine.running is False
    assert engine.elapsed_time == 0.0
    assert engine.frame_count == 0


def test_update_tracks_time_and_frames() -> None:
    engine = Engine()

    engine.update(0.25)
    engine.update(0.5)

    assert engine.elapsed_time == 0.75
    assert engine.frame_count == 2
