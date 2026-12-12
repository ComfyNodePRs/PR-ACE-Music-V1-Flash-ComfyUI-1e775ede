"""CUDA graph utilities for speech decoding."""

import functools

from .constants import CAPTURE_MODE


def launched(graph) -> None:
    """Replay a graph just recorded, so it is never let go of before it has run.

    Under the cudaMallocAsync allocator -- ComfyUI's default with CUDA 13 --
    memory a graph allocates exists only once the graph has run. A graph let
    go of before its first replay gives its addresses back, while torch still
    counts the allocations it made as its own, so the next recording is handed
    an address torch thinks is taken. Seen on 2026-10-07: a song cancelled
    while its step was being recorded stopped at the first token, the next run
    failed while recording with "address returned by cudaMallocAsync already
    exists in ptr_info", and ComfyUI died. A stand cancelling at the first
    token after the recording did the same, every time; cancelled 50 tokens
    in, after 50 replays, it never did. Once a graph has run, what it
    allocated outlives it until torch frees it, as a finished song's does.
    """
    graph.replay()


def guarded_graph():
    """A CUDA graph that records with ``CAPTURE_MODE``, whatever mode its capture asks for.

    ``torch.cuda.graph`` passes its mode to the graph's own ``capture_begin``,
    so a graph that answers for the mode changes nothing else in the code that
    records into it -- upstream's GraphAR among them, which is left as written.
    Made fresh for every capture, the way upstream makes a plain one.

    Every other argument goes through as it came. From torch 2.13 on,
    ``torch.cuda.graph`` also passes ``check_input_liveness``; a ``capture_begin``
    that named only the pool and the mode refused it, and every song on such a
    torch failed at its first capture (issue #8).
    """
    return _guarded_class()()


@functools.lru_cache(maxsize=None)
def _guarded_class():
    """The graph class ``guarded_graph`` makes, built once torch is wanted."""
    import torch

    class GuardedGraph(torch.cuda.CUDAGraph):
        def capture_begin(self, pool=None, capture_error_mode=CAPTURE_MODE, **kwargs):
            super().capture_begin(pool=pool, capture_error_mode=CAPTURE_MODE, **kwargs)

    return GuardedGraph
