"""Widget defaults shared by direct generation and staged workflows."""

import sys

PACK = "ACE-Music-V1-Flash"
CATEGORY = "ACE Music Flash"
ADVANCED_CATEGORY = CATEGORY + "/Advanced"
MAX_SEED = 2 ** 53 - 1
REVISION = "7ab6aa1b07c516cc8fdd8fad32b1dce1a91c3c99"
STAGES = {
    "plan": (1.0, 30, 0.9, 1.0, 0),
    "abc": (0.7, 30, 0.9, 1.005, 100),
    "music": (1.0, 100, 0.95, 1.2, 50),
}
FIELDS = {
    "temperature": ("FLOAT", 0.05, 2.0, 0.05),
    "top_k": ("INT", 1, 1000, 1),
    "top_p": ("FLOAT", 0.01, 1.0, 0.01),
    "repetition_penalty": ("FLOAT", 1.0, 2.0, 0.005),
    "penalty_window": ("INT", 0, 100, 1),
}
DEFAULTS = dict(checkpoint="auto", backend="auto", score_mode="auto", steps=15, cfg=1.0,
                sampler_seed=-1, download="auto", loop_depth=2, max_abc_tokens=8192,
                sampler="ab3", scheduler="simple")
for stage, values in STAGES.items():
    DEFAULTS.update({f"{stage}_{key}": val for key, val in zip(FIELDS, values)})


def install_command(package):
    return f'"{sys.executable}" -m pip install {package}'

MODELS_SUBDIR = "ace_music_flash"
MAX_SECONDS = 600
WRITER_REPO = "unsloth/Qwen3.5-4B-GGUF"
WRITER_SUBDIR = "LLM"
WRITER_NAME = "Qwen3.5-4B-Q4_K_M.gguf"
WRITER_PATH = WRITER_NAME
WRITER_BYTES = 2740937888
WRITER_AUTO = "auto"
LANGUAGE_CHOICES = (
    "auto", "English", "Russian", "Chinese", "Japanese", "Korean",
    "Spanish", "French", "German", "Italian", "Portuguese",
    "Thai", "Vietnamese", "Indonesian", "Swedish", "Polish",
    "Malay", "Ukrainian", "Romanian", "Tagalog", "Hungarian",
    "Turkish", "Danish", "Czech", "Hindi", "Dutch",
    "Serbian", "Afrikaans", "Bulgarian", "Norwegian", "Greek",
)

WRITER_LENGTH_LINES = {
    "short": 8,
    "normal": 16,
    "long": 24,
    "very long": 32,
}
WRITER_LENGTH_CHOICES = tuple(WRITER_LENGTH_LINES)
WRITER_LENGTH_DEFAULT = "normal"

WRITER_LINES = WRITER_LENGTH_LINES[WRITER_LENGTH_DEFAULT]
WRITER_MIN_LINES = 2
WRITER_MAX_LINES = 40
WRITER_MAX_NEW_TOKENS = 900
WRITER_CONTEXT_MARGIN = 512

WRITER_TEMPERATURE = 0.9
WRITER_TOP_P = 0.95
WRITER_TOP_K = 40
WRITER_REPETITION_PENALTY = 1.05
DEFAULT_IDEA = "a quiet song about coming home in winter, female voice"

def length_lines(choice):
    return WRITER_LENGTH_LINES.get(str(choice or "").strip().lower(), WRITER_LINES)


def auto_seconds(lyrics):
    from .planning import duration_limit

    return duration_limit(0, lyrics, "")[0]
