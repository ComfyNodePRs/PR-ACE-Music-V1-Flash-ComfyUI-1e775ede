# ACE Music Flash для ComfyUI

Локальная генерация песен с [ACE Music](https://acemusic.ai). Выход — стерео 48 кГц. [English](README.md) / [中文](README_ZH.md)

## Первая песня

1. Помести каталог пака в ComfyUI/custom_nodes и перезапусти ComfyUI. Зависимости перечислены в requirements.txt. Пак использует Torch из ComfyUI.
2. Открой пример **1 - Generate a song**. Укажи в caption жанр, язык, голос и инструменты. В lyrics напиши текст с метками [Verse] и [Chorus]. Для инструментала оставь lyrics пустым.
3. Нажми Run. Готовый FLAC появится в output/ACE-Flash.

**Generate Song** найдёт подходящий Flash в настроенных папках checkpoints. Поддерживаются пути из extra_model_paths.yaml. Если весов нет, при первом запуске скачается [INT8 Comfy-Org](https://huggingface.co/Comfy-Org/ACE-Music-V1-Flash/tree/main/checkpoints) объёмом 6,92 ГБ. Загрузка возобновляется из .part. После проверки SHA-256 генерация продолжится автоматически. Для ручной установки положи ace_music_v1_flash_int8_convrot.safetensors в models/checkpoints. Для работы без загрузок подключи **Options** с download=off ко всем нодам, которым нужны модели.

Проверено на Windows с ComfyUI 0.48.1 и RTX 5090. Режим auto использует штатный Flash при наличии нужных компонентов. В остальных случаях включается встроенная реализация. Старым сборкам нужны совместимые API управления моделями, attention, prefetch и comfy_kitchen. Файлы ядра остаются без изменений.

## От идеи до звука

- **2 - Write and sing** соединяет **Write Song** с **Generate Song**. В Model list можно проверить и изменить каталог GGUF. В режиме auto приоритет у локальной Qwen3.5-4B Q4_K_M, затем у локальных моделей каталога и остальных подходящих GGUF. При отсутствии моделей писатель скачивается по запросу. Можно использовать llama-cpp-python с удержанием модели в памяти. Резервный вариант запускает отдельный процесс llama.cpp и при необходимости загружает его.
- **Plan** выдаёт партитуру ABC и план YAML. В примере **3 - Choose a score** нода **Plan Batch** создаёт варианты, **Select Plan** выбирает по индексу с нуля, **Render Plan** озвучивает результат. **Decode Latents** повторно декодирует латенты. **Generation Info** разбирает JSON на выходы для других нод.
- После выполнения доступны Copy ABC, Copy YAML, .abc и .json. Для повтора передай обе строки, исходные caption и lyrics, длительность и оба seed. Непустой caption в YAML определяет описание для DiT. Если передать только ABC, модель составит внутренний план. При score_mode=none партитура игнорируется.
- duration задаёт верхнюю границу до 600 секунд. При 0 используется приблизительная оценка. sampler_seed=-1 берёт основной seed. Точная воспроизводимость зависит от окружения.

## Локальные настройки

Чтобы перенести свои записи из YuE2, открой Model list → Import JSON и выбери копию writers.json. До подтверждения видны новые записи и конфликты. Исходный файл остаётся без изменений. Список писателя хранится в user/ace_music_flash/writers.json. GGUF можно положить в models/LLM. ACE_FLASH_MODELS_ROOT добавляет корень для поиска LLM. ACE_FLASH_OLLAMA_MODELS задаёт хранилище Ollama. Путь к исполняемому файлу задают ACE_FLASH_LLAMA_BIN или user/ace_music_flash/llama_bin.txt. ACE_FLASH_CONSOLE_PROGRESS=0 скрывает дополнительную строку прогресса. ACE_FLASH_ALLOW_REMOTE_EDITS=1 разрешает удалённое редактирование каталога и операции с файлами. На общих серверах оставь эту переменную незаданной.

Пак в разработке. [Источники кода](NOTICE.md) и [условия использования весов](https://huggingface.co/ACE-Music/ACE-Music-V1-Flash/blob/main/LICENSE) указаны отдельно.
