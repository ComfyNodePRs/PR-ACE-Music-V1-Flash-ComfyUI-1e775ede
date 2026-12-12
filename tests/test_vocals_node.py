"""'vocals_only' on the song nodes and the ACE Flash Vocals Only node, proved without weights or torch."""

from __future__ import annotations

import contextlib

import pytest

from ace_music_flash import constants, devices, download, nodes, vocals_only
from ace_music_flash.vocals import runtime


class Waveform:
    """Stands in for a tensor: only its length is ever read by the node itself."""

    def __init__(self, name, samples=48000):
        self.name = name
        self.shape = (1, 2, samples)


def stub_separation(monkeypatch, found="weights.ckpt"):
    """The separator replaced; hands back every call and every unload."""
    calls = {"separate": [], "unload": 0}

    def separate(path, device, waveform, rate, progress=None, cancelled=None):
        calls["separate"].append({"path": path, "device": device, "waveform": waveform, "rate": rate,
                                  "progress": progress})
        return Waveform("voice of " + getattr(waveform, "name", "?"), waveform.shape[-1])

    def unload():
        calls["unload"] += 1

    monkeypatch.setattr(download, "ensure_vocals", lambda settings, progress=None: found)
    monkeypatch.setattr(devices, "resolve", lambda spec: "cpu")
    monkeypatch.setattr(runtime, "separate", separate)
    monkeypatch.setattr(runtime, "unload", unload)
    return calls


def test_the_switch_was_appended_to_the_options_widgets_and_starts_off():
    """It went on the end when it was added, and stays after everything older.

    What must never happen is a widget appearing before it -- see
    test_new_widgets_go_last_so_saved_options_keep_their_places -- and one
    added after it, as 'low_vram' was, is exactly what is allowed.
    """
    spec = nodes.Options.INPUT_TYPES()
    widgets = list(spec["optional"])
    assert widgets.index("vocals_only") > widgets.index("transpose")
    kind, settings = spec["optional"]["vocals_only"]
    assert kind == "BOOLEAN" and settings["default"] is False
    assert constants.DEFAULTS["vocals_only"] is False


def test_the_node_takes_audio_and_hands_back_vocals():
    spec = vocals_only.VocalsOnly.INPUT_TYPES()
    assert list(spec["required"]) == ["audio"]
    assert list(spec["optional"]) == ["options"]
    assert vocals_only.VocalsOnly.RETURN_TYPES == ("AUDIO",)
    assert vocals_only.VocalsOnly.RETURN_NAMES == ("vocals",)
    assert nodes.NODE_CLASS_MAPPINGS["AceFlashVocalsOnly"] is vocals_only.VocalsOnly
    assert nodes.NODE_DISPLAY_NAME_MAPPINGS["AceFlashVocalsOnly"] == "ACE Flash Vocals Only"


def test_the_node_keeps_the_rate_it_was_given_and_lets_the_model_go(monkeypatch):
    calls = stub_separation(monkeypatch)
    song = Waveform("song", 22050)
    vocals, = vocals_only.VocalsOnly().separate({"waveform": song, "sample_rate": 22050})
    assert vocals["sample_rate"] == 22050
    assert vocals["waveform"].name == "voice of song"
    assert calls["separate"][0]["rate"] == 22050 and calls["separate"][0]["path"] == "weights.ckpt"
    assert calls["unload"] == 1


def test_keep_model_loaded_keeps_the_separator(monkeypatch):
    calls = stub_separation(monkeypatch)
    vocals_only.VocalsOnly().separate({"waveform": Waveform("song"), "sample_rate": 48000},
                                          options=dict(constants.DEFAULTS, keep_model_loaded=True))
    assert calls["unload"] == 0


def test_no_audio_says_what_to_connect():
    with pytest.raises(ValueError) as refused:
        vocals_only.VocalsOnly().separate(None)
    assert "audio" in str(refused.value)


def test_weights_that_cannot_be_had_are_refused_with_the_reason(monkeypatch):
    def missing(settings, progress=None):
        raise FileNotFoundError("Mel-Band RoFormer is not on this machine yet.")

    monkeypatch.setattr(download, "ensure_vocals", missing)
    with pytest.raises(ValueError) as refused:
        vocals_only.VocalsOnly().separate({"waveform": Waveform("song"), "sample_rate": 48000})
    assert "not on this machine" in str(refused.value)
