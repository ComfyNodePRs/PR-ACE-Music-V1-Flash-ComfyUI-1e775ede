# ACE Music Flash for ComfyUI

Generate stereo songs at 48 kHz with [ACE Music](https://acemusic.ai). [Russian](README_RU.md) / [Chinese](README_ZH.md)

## First song

1. Place this folder under ComfyUI/custom_nodes and restart ComfyUI.
2. Open **1 - Generate a song** from the example workflows. Edit the caption and lyrics, or clear the lyrics for an instrumental. Press Run. The FLAC file appears under output/ACE-Flash.
3. **Generate Song** uses the first compatible local Flash checkpoint. If missing, the first run downloads [Comfy-Org INT8](https://huggingface.co/Comfy-Org/ACE-Music-V1-Flash/tree/main/checkpoints) (6.92 GB) under checkpoints. Existing external model paths work. Connect **Options** with download set to off to disable automatic transfers, including the writer.
4. For manual installation place ace_music_v1_flash_int8_convrot.safetensors under models/checkpoints. The pack uses the Python dependencies in requirements.txt and the host Torch installation.

Tested on ComfyUI 0.48.1 on Windows with an RTX 5090. The auto backend checks for native Flash support and otherwise uses a private Flash engine. Older builds must provide compatible ComfyUI model, attention, prefetch and comfy_kitchen APIs. No core patch is installed.

## Workflows

- **2 - Write and sing** connects **Write Song** to **Generate Song**. Model list opens a separate GGUF catalog. Auto prefers local Qwen3.5-4B Q4_K_M, then local catalog models and other compatible files. An empty installation downloads the writer on demand. The optional llama-cpp-python wheel can keep it loaded. The fallback runs llama.cpp as a separate process and can download a runtime. Each model has its own license.
- **Plan** produces ABC and YAML. **3 - Choose a score** uses **Plan Batch** and **Select Plan** (zero based) before **Render Plan**. **Decode Latents** reuses the rendered tensor. **Generation Info** splits the JSON into reusable values.
- Use Copy ABC, Copy YAML, .abc and .json after execution. For a repeat, supply both strings, the same caption and lyrics, duration and seeds. A nonempty caption in YAML controls the final sound. Blank YAML with a supplied score allows the model to plan internally. Duration is a ceiling up to 600 seconds. Zero uses a rough estimate. Sampler seed -1 follows the main seed. Score mode none ignores ABC.

## Local settings

Use Model list > Import JSON to preview and merge a copy of writers.json. Conflicts are skipped. Writer edits persist in user/ace_music_flash/writers.json. Put GGUF files in models/LLM. ACE_FLASH_MODELS_ROOT adds a model root for GGUF discovery. ACE_FLASH_OLLAMA_MODELS selects Ollama storage. ACE_FLASH_LLAMA_BIN or user/ace_music_flash/llama_bin.txt selects a local binary. ACE_FLASH_CONSOLE_PROGRESS=0 hides the extra console bar. ACE_FLASH_ALLOW_REMOTE_EDITS=1 permits remote catalog changes and file operations. Keep it unset on shared servers.

See [NOTICE](NOTICE.md) for source credits and [the model license](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE) for weight terms. This is a development build.
