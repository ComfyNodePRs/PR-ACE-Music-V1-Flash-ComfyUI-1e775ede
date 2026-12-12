"""Match ComfyUI translations to the node and socket IDs."""

import json
from pathlib import Path

from ace_music_flash.nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS


def test_locales(monkeypatch):
    from ace_music_flash import llm

    monkeypatch.setattr(llm, "choices", lambda: ["auto"])
    file = Path(__file__).resolve().parents[1] / "locales/ru/nodeDefs.json"
    locale = json.loads(file.read_text("utf8"))
    assert locale.keys() == NODE_CLASS_MAPPINGS.keys() == NODE_DISPLAY_NAME_MAPPINGS.keys()
    for name, cls in NODE_CLASS_MAPPINGS.items():
        fields = cls.INPUT_TYPES()
        assert set(locale[name]["inputs"]) <= fields["required"].keys() | fields.get("optional", {}).keys()
        assert locale[name]["display_name"]
