"""Local writer catalogue operations for ComfyUI."""

import asyncio
import logging

log = logging.getLogger(__name__)
PREFIX = "/ace-flash"
UNEXPECTED = "{} failed. See the ComfyUI console."


def _model_list(work, *args) -> tuple:
    """``(payload, status)`` for one Model list button: a refusal is read out, a failure logged too.

    A refusal is the ordinary case -- a name already taken, a network path, a
    list that does not parse -- and the window prints it beside the button, so
    it is a 200 like the score editor's.
    """
    from . import catalog

    try:
        return work(*args), 200
    except catalog.CatalogWriteError as error:
        return {"ok": False, "error": str(error)}, 200
    except Exception as error:  # noqa: BLE001 - the window shows what went wrong
        log.warning("[ace_music_flash.routes] the model list failed: %s", error, exc_info=True)
        return {"ok": False, "error": UNEXPECTED.format("The model list")}, 200


def answer_writers(local: bool = True) -> tuple:
    """``(payload, status)`` for the Model list window opening: the list, its state, the files found.

    ``local`` is whether the browser asking is on this machine. Anyone else
    sees the list with its paths cut short and is told why its buttons are
    off; see ``access``.
    """
    from . import access, model_list

    payload, status = _model_list(model_list.listing, local)
    if payload.get("ok"):
        payload["local"] = bool(local)
        payload["refused"] = "" if local else access.REMOTE
    return payload, status


def answer_writers_save(body) -> tuple:
    """``(payload, status)`` for Save in the entry form: ``{"was": old name or "", "entry": {...}}``."""
    if not isinstance(body, dict) or not isinstance(body.get("entry"), dict) \
            or not isinstance(body.get("was", ""), str):
        return {"ok": False, "error": "Send a JSON object with the 'entry' and the name it 'was'."}, 400
    from . import model_list

    return _model_list(model_list.save, body.get("was", ""), body["entry"])


def answer_writers_delete(body) -> tuple:
    """``(payload, status)`` for Delete on a card: ``{"name": ...}``."""
    if not isinstance(body, dict) or not isinstance(body.get("name"), str):
        return {"ok": False, "error": "Send a JSON object with the entry's 'name'."}, 400
    from . import model_list

    return _model_list(model_list.delete, body["name"])


def answer_writers_restore() -> tuple:
    """``(payload, status)`` for 'Restore the packaged entries'."""
    from . import model_list

    return _model_list(model_list.restore)


def answer_writers_check(body) -> tuple:
    """``(payload, status)`` for Check it in the entry form: ``{"entry": {...}}``; may ask the Hub."""
    if not isinstance(body, dict) or not isinstance(body.get("entry"), dict):
        return {"ok": False, "error": "Send a JSON object with the 'entry' to check."}, 400
    from . import model_list

    return _model_list(model_list.check, body["entry"])


def answer_writers_open(body) -> tuple:
    """``(payload, status)`` for 'Open writers.json' and 'Open the models folder': ``{"what": "list" | "folder"}``."""
    if not isinstance(body, dict) or body.get("what") not in ("list", "folder"):
        return {"ok": False, "error": "Send {\"what\": \"list\"} or {\"what\": \"folder\"}."}, 400
    from . import model_list

    return _model_list(model_list.reveal, body["what"])



def refused_answer(why: str) -> tuple:
    """``(payload, status)`` for a request from elsewhere to a route only this machine may use."""
    return {"ok": False, "error": why, "local": False}, 403


async def release_on_free(request, response):
    """Observe successful free requests without wrapping the queue or core methods."""
    if request.method != "POST" or request.path not in ("/free", "/api/free") or response.status != 200:
        return
    try:
        body = await request.json()
        if body.get("unload_models") or body.get("free_memory"):
            from . import llm
            from .backends.resolve import _load

            _load.cache_clear()
            if llm.is_loaded():
                await asyncio.to_thread(llm.unload)
    except Exception:
        log.exception("ACE Flash cache release failed")


def register() -> None:
    from aiohttp import web
    from server import PromptServer

    from . import access

    routes = PromptServer.instance.routes
    app = getattr(PromptServer.instance, "app", None)
    if app is not None and not app.frozen:
        app.on_response_prepare.append(release_on_free)

    async def body_of(request):
        try:
            return await request.json()
        except ValueError:
            return None

    def refused(request):
        """The 403 a route that changes what the pack keeps gives a request from elsewhere; None on this machine."""
        why = access.refusal_of(request)
        if not why:
            return None
        log.warning("[ace_music_flash.routes] refused %s %s from %s: only this machine may use it",
                    request.method, request.path, request.remote)
        payload, status = refused_answer(why)
        return web.json_response(payload, status=status)

    @routes.get(PREFIX + "/writers")
    async def writers(request):
        """The model list and the writer files found, for the Model list window."""
        payload, status = await asyncio.to_thread(answer_writers, not access.refusal_of(request))
        return web.json_response(payload, status=status)

    @routes.post(PREFIX + "/writers/import")
    async def writers_import(request):
        from . import catalog

        answer = refused(request)
        if answer is not None:
            return answer
        payload, status = await asyncio.to_thread(_model_list, catalog.import_writers, await body_of(request))
        return web.json_response(payload, status=status)

    @routes.post(PREFIX + "/writers/save")
    async def writers_save(request):
        """An entry added, or edited in place; this machine only."""
        answer = refused(request)
        if answer is not None:
            return answer
        payload, status = await asyncio.to_thread(answer_writers_save, await body_of(request))
        return web.json_response(payload, status=status)

    @routes.post(PREFIX + "/writers/delete")
    async def writers_delete(request):
        """An entry deleted from the list, its file left where it is; this machine only."""
        answer = refused(request)
        if answer is not None:
            return answer
        payload, status = await asyncio.to_thread(answer_writers_delete, await body_of(request))
        return web.json_response(payload, status=status)

    @routes.post(PREFIX + "/writers/restore")
    async def writers_restore(request):
        """The pack's deleted entries put back; this machine only."""
        answer = refused(request)
        if answer is not None:
            return answer
        payload, status = await asyncio.to_thread(answer_writers_restore)
        return web.json_response(payload, status=status)

    @routes.post(PREFIX + "/writers/check")
    async def writers_check(request):
        """What an entry is, read from its header or asked of the Hub; this machine only."""
        answer = refused(request)
        if answer is not None:
            return answer
        payload, status = await asyncio.to_thread(answer_writers_check, await body_of(request))
        return web.json_response(payload, status=status)

    @routes.post(PREFIX + "/writers/open")
    async def writers_open(request):
        """The list file or the models folder, opened on the machine ComfyUI runs on; this machine only."""
        answer = refused(request)
        if answer is not None:
            return answer
        payload, status = await asyncio.to_thread(answer_writers_open, await body_of(request))
        return web.json_response(payload, status=status)



try:
    register()
except (ImportError, AttributeError):
    log.debug("Running outside ComfyUI")
