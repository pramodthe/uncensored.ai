"""Chat routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.api.schemas.chat import ChatRequest, ChatResponse
from app.core.config import get_settings
from app.domain.offers.targeting import build_request_context
from app.domain.search.normalization import chunk_text, extract_latest_user_message
from app.services.chat_service import build_chat_payload
from app.domain.generative_ui.map import extract_map_location
from app.utils.sse import sse_json


router = APIRouter(prefix='/api/chat')


@router.post('', response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    user_message = next((msg.content for msg in reversed(request.messages) if msg.role == 'user'), None)
    if not user_message:
        raise HTTPException(status_code=400, detail='No user message provided')

    settings = get_settings()
    request_context = {
        'client_ip': '127.0.0.1',
        'user_agent': 'Mozilla/5.0',
        'user_locale': 'en-US',
        'user_id': None,
        'session_id': f'anon-{uuid.uuid4().hex[:16]}',
        'grouping_id': settings.zc_grouping_id,
    }
    payload = await run_in_threadpool(build_chat_payload, user_message, request_context, settings, request.mode)
    return ChatResponse(**payload)


@router.post('/stream')
async def chat_stream(request: Request) -> StreamingResponse:
    body = await request.json()
    messages = body.get('messages', [])
    mode = body.get('mode', 'search')
    if not isinstance(messages, list):
        raise HTTPException(status_code=400, detail='messages must be a list')

    user_message = extract_latest_user_message(messages)
    if not user_message:
        raise HTTPException(status_code=400, detail='No user message provided')

    settings = get_settings()

    async def event_generator():
        message_id = f'msg_{uuid.uuid4().hex}'
        text_id = f'txt_{uuid.uuid4().hex}'
        request_context = build_request_context(request, settings)

        yield sse_json({'type': 'start', 'messageId': message_id})
        yield sse_json({'type': 'start-step'})

        def ui_tool_input(tool_name: str, tool_call_id: str, tool_input: dict) -> str:
            return sse_json(
                {
                    'type': 'tool-input-available',
                    'toolCallId': tool_call_id,
                    'toolName': tool_name,
                    'input': tool_input,
                }
            )

        def ui_tool_output(tool_call_id: str, output: dict) -> str:
            return sse_json(
                {
                    'type': 'tool-output-available',
                    'toolCallId': tool_call_id,
                    'output': output,
                }
            )

        try:
            payload = await run_in_threadpool(build_chat_payload, user_message, request_context, settings, mode)

            for tool_run in payload['tool_runs']:
                tool_output = dict(tool_run['output'])
                tool_output['products'] = payload['products']
                yield sse_json(
                    {
                        'type': 'tool-input-available',
                        'toolCallId': tool_run['tool_call_id'],
                        'toolName': tool_run['tool_name'],
                        'input': tool_run['input'],
                    }
                )
                yield sse_json(
                    {
                        'type': 'tool-output-available',
                        'toolCallId': tool_run['tool_call_id'],
                        'output': tool_output,
                    }
                )

            for source in payload['sources']:
                source_url = source.get('url')
                if source_url:
                    yield sse_json(
                        {
                            'type': 'source-url',
                            'sourceId': source_url,
                            'url': source_url,
                            'title': source.get('title'),
                        }
                    )

            weather_ui = payload.get('weatherUi')
            if weather_ui:
                weather_tool_call_id = f'tool_{uuid.uuid4().hex}'
                yield ui_tool_input(
                    'display_weather',
                    weather_tool_call_id,
                    {
                        'location': weather_ui['location']['name'],
                    },
                )
                yield ui_tool_output(weather_tool_call_id, weather_ui)
                yield sse_json({'type': 'data-weather', 'data': weather_ui})

            stock_ui = payload.get('stockUi')
            if stock_ui:
                stock_tool_call_id = f'tool_{uuid.uuid4().hex}'
                yield ui_tool_input(
                    'display_stock_price',
                    stock_tool_call_id,
                    {
                        'ticker': stock_ui['ticker'],
                    },
                )
                yield ui_tool_output(stock_tool_call_id, stock_ui)
                yield sse_json({'type': 'data-stockPrice', 'data': stock_ui})

            map_ui = payload.get('mapUi')
            if map_ui:
                map_tool_call_id = f'tool_{uuid.uuid4().hex}'
                yield ui_tool_input(
                    'show_map_carousel',
                    map_tool_call_id,
                    {
                        'location': extract_map_location(user_message) or "San Francisco",
                    },
                )
                yield ui_tool_output(map_tool_call_id, map_ui)

            comparison_ui = payload.get('comparisonUi')
            if comparison_ui:
                comparison_tool_call_id = f'tool_{uuid.uuid4().hex}'
                yield ui_tool_input(
                    'show_product_comparison',
                    comparison_tool_call_id,
                    {
                        'query': user_message,
                        'items': [item['name'] for item in comparison_ui.get('items', [])],
                    },
                )
                yield ui_tool_output(comparison_tool_call_id, comparison_ui)

            yield sse_json({'type': 'data-sources', 'data': payload['sources']})
            yield sse_json({'type': 'data-sponsoredOffersMeta', 'data': payload['sponsoredOffersMeta']})
            if payload['sponsoredOffers']:
                yield sse_json({'type': 'data-sponsoredOffers', 'data': payload['sponsoredOffers']})
            yield sse_json({'type': 'data-products', 'data': payload['products']})
            yield sse_json({'type': 'text-start', 'id': text_id})
            for chunk in chunk_text(payload['text']):
                yield sse_json({'type': 'text-delta', 'id': text_id, 'delta': chunk})
            yield sse_json({'type': 'text-end', 'id': text_id})
            yield sse_json({'type': 'data-followups', 'data': payload['followUpSuggestions']})
            yield sse_json({'type': 'data-refinements', 'data': payload['refinements']})
            yield sse_json({'type': 'finish-step'})
            yield sse_json({'type': 'finish', 'finishReason': 'stop'})
            yield 'data: [DONE]\n\n'
        except Exception as exc:
            print(f"Error in chat_stream: {exc}")
            import traceback
            traceback.print_exc()
            yield sse_json({'type': 'error', 'errorText': str(exc)})
            yield sse_json({'type': 'finish', 'finishReason': 'error'})
            yield 'data: [DONE]\n\n'

    return StreamingResponse(
        event_generator(),
        media_type='text/event-stream',
        headers={
            'Cache-Control': 'no-cache, no-transform',
            'Connection': 'keep-alive',
            'x-vercel-ai-ui-message-stream': 'v1',
        },
    )
