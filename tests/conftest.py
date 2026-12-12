"""Make ace_music_flash importable without ComfyUI and without installing anything.

The package is registered by hand rather than imported. The repository root
cannot go on sys.path -- it holds ComfyUI's entry point __init__.py, which only
makes sense with a parent package, and any tool that walks sys.path tries to
import it and fails. Handing the package a __path__ lets every submodule import
normally while nothing above it is ever touched.

Nothing here imports ComfyUI.
"""

import pathlib
import sys
import types

import pytest

PACKAGE = "ace_music_flash"
ROOT = pathlib.Path(__file__).resolve().parent.parent

if PACKAGE not in sys.modules:
    module = types.ModuleType(PACKAGE)
    module.__path__ = [str(ROOT / PACKAGE)]
    sys.modules[PACKAGE] = module


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """Use no real user, model, HF, Ollama or checkpoint directories."""
    from ace_music_flash import checkpoints

    for key in ("HOME", "USERPROFILE", "HF_HOME", "HF_HUB_CACHE", "OLLAMA_MODELS",
                "ACE_FLASH_MODELS_ROOT", "ACE_FLASH_OLLAMA_MODELS"):
        monkeypatch.setenv(key, str(tmp_path / key))
    for key in ("HF_TOKEN", "HUGGING_FACE_HUB_TOKEN", "HUGGINGFACE_TOKEN", "ACE_FLASH_LLAMA_BIN"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(checkpoints, "roots", lambda: [])


@pytest.fixture(autouse=True)
def writer_list_of_the_test_alone(monkeypatch, tmp_path):
    """Every test reads the pack's own model list and writes any edit of it into its own folder.

    Outside ComfyUI the live list would go to the pack's user folder inside the
    working tree, and a list edited on the machine running the tests would be
    read instead of the pack's.
    """
    from ace_music_flash import catalog

    catalog.forget()
    monkeypatch.setattr(catalog, "live_file", lambda: str(tmp_path / "writer_list" / catalog.FILE_NAME))
    yield
    catalog.forget()
