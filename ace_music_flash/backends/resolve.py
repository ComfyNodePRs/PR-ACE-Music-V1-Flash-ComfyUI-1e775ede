"""Resolve capabilities before model discovery or network access."""

import logging
from dataclasses import dataclass
from functools import lru_cache

from ..constants import REVISION
from ..checkpoints import fingerprint
from . import native


@dataclass(frozen=True)
class Backend:
    name: str
    revision: str
    reason: str
    ops: object
    runtime: object

    def load(self, name, path):
        return _load(self.name, self.revision, self.runtime, name, path, fingerprint(path))


@lru_cache(maxsize=1)
def _load(backend, revision, runtime, name, path, identity):
    """Retain one set of Comfy-managed patchers. Weights remain offloadable."""
    return runtime.load(path, name) if backend == "native" else runtime.load(path)


def bundled():
    from .bundled import local, flash_ops
    from comfy import sample, model_patcher, model_prefetch
    from comfy.sd import CLIP

    if not all((sample.sample_custom, model_patcher.CoreModelPatcher,
                model_prefetch.prefetch_queue_pop, CLIP.generate, CLIP.decode)):
        raise RuntimeError("Incomplete ComfyUI model API")
    return flash_ops, local


def resolve(requested):
    if requested not in ("auto", "native", "bundled"):
        raise ValueError("Unknown ACE Flash backend")
    reason = "Explicit selection"
    if requested != "bundled":
        try:
            ops = native.operations()
            from comfyui_version import __version__

            return Backend("native", __version__, "Native Flash available", ops, native)
        except (ImportError, AttributeError, RuntimeError, TypeError, ValueError, KeyError) as exc:
            reason = f"Native Flash unavailable ({type(exc).__name__})"
            if isinstance(exc, RuntimeError):
                reason = str(exc)
            if requested == "native":
                raise RuntimeError(reason) from exc
    try:
        ops, runtime = bundled()
    except (ImportError, AttributeError, RuntimeError, TypeError, ValueError, KeyError) as exc:
        raise RuntimeError(f"{reason}. Bundled Flash unavailable: {exc}") from exc
    logging.info("ACE Flash using bundled %s (%s)", REVISION[:7], reason)
    return Backend("bundled", REVISION, reason, ops, runtime)
