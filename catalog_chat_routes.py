"""Expose bounded catalogue chat requests with a shared response deadline."""

from asyncio import Task, create_task, shield, timeout, to_thread

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.requests import ClientDisconnect

from catalog_chat_deadline import ChatDeadline, ChatDeadlineExceeded
from catalog_chat_limits import ChatRequestLimiter
from catalog_chat_models import ChatRequest, ChatResponse
from catalog_chat_service import ChatServiceError, answer_catalog_question


_MAX_BODY_BYTES = 40_000
_BODY_TIMEOUT_SECONDS = 5.0
_DEADLINE_SCOPE_KEY = "catalog_chat.deadline"
_LIMITER = ChatRequestLimiter()
_PENDING_WORK: set[Task[ChatResponse]] = set()
_ERROR_MESSAGES = {
    400: "Invalid chat request.",
    408: "The chat request took too long to arrive.",
    413: "The chat request is too large.",
    415: "Send the chat request as uncompressed JSON.",
    422: "Please check your message and chat history.",
    429: "Too many chat requests. Please try again later.",
    500: "The catalog assistant could not process this request.",
    502: "Invalid assistant response.",
    503: "The catalog assistant is temporarily unavailable.",
    504: "The catalog assistant took too long to respond.",
}


class _ChatErrorResponse(BaseModel):
    detail: str


def _error_response(status_code: int, retry_after: int | None = None) -> JSONResponse:
    if status_code not in _ERROR_MESSAGES:
        status_code = 500
    headers = {"Cache-Control": "no-store"}
    if retry_after is not None:
        headers["Retry-After"] = str(retry_after)
    return JSONResponse(
        status_code=status_code,
        content={"detail": _ERROR_MESSAGES[status_code]},
        headers=headers,
    )


def _check_headers(request: Request) -> None:
    media_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    encoding = request.headers.get("content-encoding", "identity").strip().lower()
    if media_type != "application/json" or encoding not in {"", "identity"}:
        raise HTTPException(status_code=415)
    length = request.headers.get("content-length")
    if length is not None:
        try:
            size = int(length)
        except ValueError:
            raise HTTPException(status_code=400) from None
        if size < 0:
            raise HTTPException(status_code=400)
        if size > _MAX_BODY_BYTES:
            raise HTTPException(status_code=413)


class _LimitedChatRequest(Request):
    async def body(self) -> bytes:
        if not hasattr(self, "_body"):
            data = bytearray()
            try:
                async with timeout(_BODY_TIMEOUT_SECONDS):
                    async for chunk in self.stream():
                        if len(data) + len(chunk) > _MAX_BODY_BYTES:
                            raise HTTPException(status_code=413)
                        data.extend(chunk)
            except TimeoutError:
                raise HTTPException(status_code=408) from None
            self._body = bytes(data)
        return self._body


class ChatRoute(APIRoute):
    def get_route_handler(self):
        original_route_handler = super().get_route_handler()

        async def safe_route_handler(request: Request) -> Response:
            try:
                retry_after = _LIMITER.admit_request()
                if retry_after is not None:
                    return _error_response(429, retry_after)
                deadline = ChatDeadline.start()
                async with timeout(deadline.remaining_seconds()):
                    deadline.check()
                    _check_headers(request)
                    scope = dict(request.scope)
                    scope[_DEADLINE_SCOPE_KEY] = deadline
                    limited_request = _LimitedChatRequest(scope, request.receive)
                    response = await original_route_handler(limited_request)
                    deadline.check()
            except (ChatDeadlineExceeded, TimeoutError):
                return _error_response(504)
            except RequestValidationError:
                return _error_response(422)
            except ChatServiceError as error:
                return _error_response(error.status_code)
            except StarletteHTTPException as error:
                return _error_response(error.status_code, 1 if error.status_code == 429 else None)
            except ClientDisconnect:
                return _error_response(400)
            except Exception:
                return _error_response(500)
            response.headers["Cache-Control"] = "no-store"
            return response

        return safe_route_handler


def _answer_in_worker(data: ChatRequest, deadline: ChatDeadline) -> ChatResponse:
    # The worker owns the permit. A canceled HTTP wait cannot release work
    # which is still running, and an expired queued job acquires no permit.
    deadline.check()
    limiter = _LIMITER
    if not limiter.start_work():
        raise HTTPException(status_code=429)
    try:
        deadline.check()
        response = answer_catalog_question(data, deadline=deadline)
        deadline.check()
        return response
    finally:
        limiter.finish_work()


def _consume_finished_work(task: Task[ChatResponse]) -> None:
    _PENDING_WORK.discard(task)
    if not task.cancelled():
        task.exception()


router = APIRouter(tags=["Catalog assistant"], route_class=ChatRoute)


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask the catalog assistant",
    responses={code: {"model": _ChatErrorResponse, "description": text} for code, text in _ERROR_MESSAGES.items()},
)
async def chat(data: ChatRequest, request: Request) -> ChatResponse:
    deadline = request.scope[_DEADLINE_SCOPE_KEY]
    coroutine = to_thread(_answer_in_worker, data, deadline)
    try:
        task = create_task(coroutine)
    except BaseException:
        coroutine.close()
        raise
    _PENDING_WORK.add(task)
    task.add_done_callback(_consume_finished_work)
    return await shield(task)