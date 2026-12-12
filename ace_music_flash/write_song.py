"""Turn one idea into an ACE caption and tagged lyrics."""

import logging
import os

from . import devices
from .constants import (
    CATEGORY, DEFAULT_IDEA, LANGUAGE_CHOICES, MAX_SEED, WRITER_AUTO,
    WRITER_LENGTH_CHOICES, WRITER_LENGTH_DEFAULT, WRITER_LENGTH_LINES, WRITER_MAX_NEW_TOKENS,
    WRITER_REPETITION_PENALTY, WRITER_TEMPERATURE, WRITER_TOP_K, WRITER_TOP_P, length_lines,
)
from .progress import NodeProgress, announce, refuse, translate_interrupt

log = logging.getLogger(__name__)
OPTIONS_TYPE = "ACE_FLASH_OPTIONS"
WRITER_LENGTH_TOOLTIP = "Target sung lines. " + ", ".join(
    f"{key} = {value}" for key, value in WRITER_LENGTH_LINES.items())

IDEA_TOOLTIP = (
    "What the song is about, in one line. 'a sad song about winter, female vocal' is "
    "enough, and so is the same sentence in your own language.\n\n"
    "Everything the style line needs -- genre, voice, instruments, tempo -- is written "
    "for you, so you only have to say what you cannot be bothered to look up."
)

WRITER_MODEL_TOOLTIP = (
    "The language model that does the writing. '" + WRITER_AUTO + "' uses a GGUF you "
    "already have and downloads a 2.55 GB one only if you have none.\n\n"
    "Next comes the pack's model list: each says whether it is on disk or how much its first "
    "run downloads, and the card it needs. Then every GGUF found in your ComfyUI model folders "
    "and in Ollama. Put any GGUF with a chat template into models/LLM and it appears here; "
    "Model list... on the node adds, edits and checks entries."
)

LANGUAGE_TOOLTIP = (
    "Choose the language for the lyrics. With 'auto', the writer chooses based on your "
    "idea. Writing quality depends on the selected GGUF model."
)

WRITER_SEED_TOOLTIP = (
    "The same seed with the same idea gives the same words. Change it for another take "
    "on the same idea."
)

WRITER_KEEP_TOOLTIP = (
    "Keep the writer in VRAM after it has written. Leave this off when ACE Flash generates on "
    "the same card afterwards, or the song model has less room to work in."
)

INSTRUCTIONS_TOOLTIP = (
    "Anything extra for the writer, in your own words: 'no chorus', 'keep it funny', "
    "'first person', 'end on a question'.\n\n"
    "This goes after the writing rules, so it wins where the two disagree."
)


class WriteSong:
    """One line of intent in, a style line and lyrics out."""

    DESCRIPTION = (
        "Turns a one-line idea into the style description and the tagged lyrics that "
        "ACE Flash Generate Song wants, so nobody has to learn the prompt format to get a "
        "song. Any instruction-following GGUF does the writing -- a 4B on an 8 GB card "
        "is enough -- and one is downloaded on first use if the machine has none.\n\n"
        "Runs the model through llama-cpp-python when that is installed and through "
        "the official llama.cpp binaries when it is not, fetching about 32 MB of them "
        "the first time. The writer model is a separate download from ACE Flash itself and "
        "carries its own licence."
    )

    @classmethod
    def INPUT_TYPES(cls):
        from . import llm

        return {
            "required": {
                "idea": ("STRING", {"multiline": True, "default": DEFAULT_IDEA,
                                    "tooltip": IDEA_TOOLTIP}),
                "model": (llm.choices(), {"tooltip": WRITER_MODEL_TOOLTIP}),
                "language": (list(LANGUAGE_CHOICES), {"default": LANGUAGE_CHOICES[0],
                                                      "tooltip": LANGUAGE_TOOLTIP}),
                "length": (list(WRITER_LENGTH_CHOICES),
                           {"default": WRITER_LENGTH_DEFAULT,
                            "tooltip": WRITER_LENGTH_TOOLTIP}),
                "seed": ("INT", {"default": 831001, "min": 0, "max": MAX_SEED,
                                 "control_after_generate": True,
                                 "tooltip": WRITER_SEED_TOOLTIP}),
                "keep_model_loaded": ("BOOLEAN", {"default": False,
                                                  "tooltip": WRITER_KEEP_TOOLTIP}),
            },
            "optional": {
                "instructions": ("STRING", {"multiline": True, "default": "",
                                            "tooltip": INSTRUCTIONS_TOOLTIP}),
                "options": (OPTIONS_TYPE,),
                "instrumental": ("BOOLEAN", {"default": False}),
            },
            "hidden": {"unique_id": "UNIQUE_ID"},
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("caption", "lyrics")
    FUNCTION = "write"
    CATEGORY = CATEGORY

    @classmethod
    def VALIDATE_INPUTS(cls, model=WRITER_AUTO):
        """Let a workflow saved with a model the list no longer shows run when the model is still there.

        ComfyUI checks a list widget against its list unless this names the
        input. A file on disk is shown under the model list's entry once the
        list names it, and an entry's label changes with its size note; both
        still run. A choice that names nothing is refused here with a reason
        rather than "Value not in list".
        """
        from . import llm

        return llm.known(model) or True

    def write(self, idea, model, language, length, seed, keep_model_loaded,
              instructions="", options=None, unique_id=None, instrumental=False):
        from . import download, llm, writer

        settings = dict(device="auto", download="auto")
        if options:
            settings.update(options)
        progress = NodeProgress(unique_id, title="ACE Flash Write Song")

        idea = (idea or "").strip()
        if not idea:
            refuse(unique_id, "Write a line saying what the song is about. "
                              "'a sad song about winter, female vocal' is enough.")
        try:
            settings["device"] = devices.validate(settings["device"])
        except (ValueError, RuntimeError) as error:
            refuse(unique_id, str(error))

        lines = length_lines(length)
        try:
            path = llm.resolve(model, settings, progress)
        except (FileNotFoundError, download.DownloadError) as error:
            refuse(unique_id, str(error))

        style, lyrics, raw = "", "", ""
        try:
            for repair in (False, True):
                messages = writer.build_messages(idea, language, lines, instructions, repair)
                if instrumental:
                    messages[0]["content"] = (
                        "Write a single English caption for ACE Music V1 Flash. Start with STYLE on a line "
                        "of its own, then one line describing an instrumental piece, tempo in BPM, "
                        "arrangement, genre, melody and instruments. No vocals or lyrics. " + instructions)
                raw = llm.run(
                    path, messages, seed + (1 if repair else 0),
                    writer.context_needed(messages, WRITER_MAX_NEW_TOKENS),
                    settings["device"], keep_loaded=True, progress=progress,
                    settings=settings,
                    greedy=False, max_new_tokens=WRITER_MAX_NEW_TOKENS,
                    temperature=WRITER_TEMPERATURE, top_p=WRITER_TOP_P,
                    top_k=WRITER_TOP_K, repetition_penalty=WRITER_REPETITION_PENALTY,
                )
                style, lyrics = writer.split(raw)
                if instrumental and style:
                    lyrics = ""
                    break
                if writer.complete(style, lyrics):
                    break
                log.warning("[ace_music_flash] the writer answered without a usable style or "
                            "lyrics, asking once more")
                progress.text("That answer had no lyrics in it, asking again", force=True)
        except InterruptedError:
            translate_interrupt()
            raise
        finally:
            if not keep_model_loaded:
                llm.unload()

        if not (instrumental and style) and not writer.complete(style, lyrics):
            refuse(unique_id,
                   "The writer did not answer with a style and lyrics, twice. This is "
                   "what it said:\n\n" + (raw.strip()[:600] or "<nothing>")
                   + "\n\nA bigger model, or a more instruction-following one, usually "
                     "fixes it. So does saying what you want in 'instructions'.")

        notes = writer.findings(style, lyrics, lines)
        if keep_model_loaded and not llm.available():
            notes.append(("info",
                "'keep_model_loaded' did nothing: without llama-cpp-python the model "
                "runs in a subprocess and leaves with it. Every run reloads it from "
                "the page cache, which costs seconds rather than a download."))
        if len(style) + len(lyrics) + 22 > 4096:
            notes.append(("warn", "Shorten this song to fit the 4096 character Flash input."))
        announce(unique_id, notes)
        log.info("[ace_music_flash] wrote %d sung lines from %s via %s | seed %s",
                 writer.sung(lyrics), os.path.basename(path), llm.backend(), seed)
        progress.finish("{} sung lines".format(writer.sung(lyrics)))
        return (style, lyrics)
