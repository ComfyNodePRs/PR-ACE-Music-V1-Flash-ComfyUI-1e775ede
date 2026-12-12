"""Check release artifacts and import the entry point without ComfyUI."""

import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile


def check(root, kind):
    files = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
    required = {
        "__init__.py", "pyproject.toml", "requirements.txt", "LICENSE", "NOTICE.md",
        "licenses/Apache-2.0.txt", "ace_music_flash/writers.json", "ace_music_flash/nodes.py",
        "ace_music_flash/backends/bundled/local.py", "ace_music_flash/backends/bundled/qwen35.py",
        "ace_music_flash/backends/bundled/music_flash_decoder.py", "ace_music_flash/backends/native.py",
        "locales/ru/nodeDefs.json", "web/js/aceflash_plan.js", "web/js/aceflash_controls.js",
        "web/js/aceflash_writers.js", "web/js/flash_notices.js",
        "README.md", "README_RU.md", "README_ZH.md", "CHANGELOG.md", "CHANGELOG_RU.md",
    }
    if kind != "registry":
        required.add("tests/test_flash.py")
    assert not required - files, required - files
    if kind != "source":
        for name in files:
            assert not name.startswith(("tools/", ".github/", "dev-junction", ".git", "scratch/", "output/")), name
            assert name not in ("comfyui-path.txt", "ROADMAP.md", ".env", ".mcp.json"), name
            assert not name.endswith((".gguf", ".part", ".safetensors", ".flac", ".pyc")), name
            assert kind != "registry" or not name.startswith("tests/"), name
    examples = sorted((root / "example_workflows").glob("*.json"))
    assert len(examples) >= 3
    for example in examples:
        assert example.with_suffix(".jpg").is_file()
        graph = json.loads(example.read_text("utf8"))
        ids = {node["id"] for node in graph["nodes"]}
        assert all(link[1] in ids and link[3] in ids for link in graph["links"])
    with tempfile.TemporaryDirectory() as folder:
        for key in ("HOME", "USERPROFILE", "HF_HOME", "HF_HUB_CACHE", "OLLAMA_MODELS",
                    "ACE_FLASH_MODELS_ROOT", "ACE_FLASH_OLLAMA_MODELS"):
            os.environ[key] = folder
        spec = importlib.util.spec_from_file_location("flash_check", root / "__init__.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        from flash_check.ace_music_flash import paths

        paths.user_dir = lambda: folder
        assert len(module.NODE_CLASS_MAPPINGS) == 9
        for node in module.NODE_CLASS_MAPPINGS.values():
            assert node.INPUT_TYPES()["required"]
            assert callable(getattr(node, node.FUNCTION))
    print(kind, "OK", len(examples), "examples")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve(), sys.argv[2] if len(sys.argv) > 2 else "source")
