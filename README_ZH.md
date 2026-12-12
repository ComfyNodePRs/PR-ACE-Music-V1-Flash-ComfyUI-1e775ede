# ACE Music Flash for ComfyUI

使用 [ACE Music](https://acemusic.ai) 在本地生成 48 kHz 立体声音乐。[English](README.md) / [Русский](README_RU.md)

将本目录放到 ComfyUI/custom_nodes，使用 ComfyUI 自带的 Torch 和 requirements.txt 列出的依赖，然后重启。打开 **1 - Generate a song**，填写 caption 和 lyrics，点击 Run。纯音乐请留空歌词。FLAC 文件保存在 output/ACE-Flash。

**Generate Song** 先在 checkpoints 目录中查找兼容模型，支持 extra_model_paths.yaml。首次运行时如果缺少模型，会自动下载 [INT8 检查点](https://huggingface.co/Comfy-Org/ACE-Music-V1-Flash/tree/main/checkpoints)（6.92 GB）并验证 SHA-256。也可手动将 ace_music_v1_flash_int8_convrot.safetensors 放入 models/checkpoints。离线运行请给相关节点连接 **Options** 并设为 download=off。已在 Windows、ComfyUI 0.48.1、RTX 5090 上测试。auto 优先使用完整的原生支持，否则使用内置实现。主程序文件保持不变。

**2 - Write and sing** 将 **Write Song** 接到 **Generate Song**。可用 Model list 管理 GGUF 模型，配置保存在 user/ace_music_flash/writers.json。使用 Import JSON 可以预览并合并 writers.json 的副本，跳过冲突项。支持 models/LLM、Ollama、Hugging Face 缓存。首次使用时可下载写歌模型和 llama.cpp 运行程序。安装 llama-cpp-python 后可以保留模型。

**Plan** 生成 ABC 乐谱和 YAML 计划。**3 - Choose a score** 使用 **Plan Batch**、**Select Plan**（从 0 开始）和 **Render Plan**。**Decode Latents** 再次解码，**Generation Info** 解析参数。可以复制 ABC、YAML 或下载 .abc 和 .json 文件。复现时保留两个文本、描述、歌词、时长和种子。YAML 中的 caption 优先。duration 为时长上限，最多 600 秒，0 表示估算。sampler_seed=-1 使用主种子。

此版本仍在开发中。环境变量见 [英文说明](README.md)。请参阅[代码来源](NOTICE.md)和[模型许可证](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE)。
