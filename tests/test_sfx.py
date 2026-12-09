import wave

import pytest

from shorts import sfx
from shorts.cli import main


@pytest.mark.parametrize("name", sorted(sfx.GENERATORS))
def test_every_generator_writes_a_clean_wav(name, tmp_path):
    p = sfx.synth(name, tmp_path)
    with wave.open(str(p)) as w:
        assert w.getframerate() == 48000 and w.getnchannels() == 1 and w.getsampwidth() == 2
        assert 0.1 < w.getnframes() / 48000 < 1.0
        data = w.readframes(w.getnframes())
    peak = max(abs(int.from_bytes(data[i:i + 2], "little", signed=True)) for i in range(0, len(data), 2))
    assert 0.75 * 32767 < peak <= 0.81 * 32767           # peak-normalised to ~0.8, not silent


def test_synth_is_deterministic_per_seed(tmp_path):
    a = sfx.synth("whoosh", tmp_path / "a", seed=7).read_bytes()
    b = sfx.synth("whoosh", tmp_path / "b", seed=7).read_bytes()
    c = sfx.synth("whoosh", tmp_path / "c", seed=8).read_bytes()
    assert a == b and a != c


def test_slide_whistle_rises_and_falls():
    up, down = sfx.slide_up(), sfx.slide_down()
    def crossings(x):
        return sum(1 for i in range(1, len(x)) if x[i - 1] < 0 <= x[i])
    q = len(up) // 4
    assert crossings(up[-q:]) > crossings(up[:q])            # pitch rises
    assert crossings(down[-q:]) < crossings(down[:q])        # pitch falls


def test_cli_synth(tmp_path, capsys):
    assert main(["synth", "boing", "pop", "--out", str(tmp_path)]) == 0
    assert (tmp_path / "boing.wav").is_file() and (tmp_path / "pop.wav").is_file()
    assert "CC0" in capsys.readouterr().out
    assert main(["synth", "nope", "--out", str(tmp_path)]) == 2
