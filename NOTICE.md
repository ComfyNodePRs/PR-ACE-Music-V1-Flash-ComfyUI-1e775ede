# ACE Music Flash for ComfyUI

[ACE Music](https://acemusic.ai) provides the music model. The checkpoint is a
separate download subject to the [ACE Music Community License](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE).
The helper GGUFs, llama.cpp binaries and music weights are not included.

This distribution uses the GNU General Public License v3 (LICENSE).
The source of the bundled Flash engine is
[ComfyUI by Comfy-Org and contributors](https://github.com/Comfy-Org/ComfyUI/tree/7ab6aa1b07c516cc8fdd8fad32b1dce1a91c3c99).
Changes on 2026-12-12 in ace_music_flash/backends/bundled include local imports,
a private loader, interruption checks and a private AB3 sampler.

| Local module | Upstream source |
| --- | --- |
| qwen35, ace_music_flash | comfy/text_encoders/qwen35.py and ace_music_flash.py |
| music_flash, music_flash_decoder | comfy/ldm/ace/music_flash.py and music_flash_decoder.py |
| flash_ops | Flash operations from comfy_extras/nodes_ace.py |
| local | Flash portions of comfy/sd.py, comfy/model_base.py, comfy/latent_formats.py, comfy/supported_models.py and comfy/k_diffusion/sampling.py |

The writer, model discovery and catalogue, writer runtime, access controls,
progress, downloads, browser controls, tests and development tooling are
adapted from [YuE2-ComfyUI by pytraveler](https://github.com/pytraveler/YuE2-ComfyUI/tree/900396a)
under Apache-2.0 (licenses/Apache-2.0.txt). Some components originated in
[MiniMax-H3 Prompt Rewriter](https://github.com/pytraveler/MiniMax-H3-Prompt-Rewriter-ComfyUI)
by the same author. Changes include ACE-specific namespaces, model selection,
checksum checks, prompts, node contracts, tests and release rules.
No YuE2 weights or music generation code are included.
