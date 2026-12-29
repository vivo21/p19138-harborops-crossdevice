from __future__ import annotations

import json
from typing import Any
from urllib.parse import urlencode

from django.db import connection
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST

from .models import TransferOrder
from .services import (
    RequestError,
    get_order_page,
    parse_list_query,
    serialize_order,
    summarize_statuses,
    transition_order,
)


def _json(data: Any, status: int = 200) -> JsonResponse:
    return JsonResponse(
        data,
        status=status,
        safe=isinstance(data, dict),
        json_dumps_params={"ensure_ascii": False},
    )


def _base_query(request: HttpRequest) -> str:
    values = {
        key: request.GET.get(key, "").strip()
        for key in ("q", "status", "priority")
        if request.GET.get(key, "").strip()
    }
    return urlencode(values)


@require_GET
def home(request: HttpRequest) -> HttpResponse:
    try:
        query = parse_list_query(request.GET)
        result = get_order_page(query)
    except RequestError as exc:
        return render(
            request,
            "dispatch/error.html",
            {"message": exc.message, "code": exc.code},
            status=exc.http_status,
        )
    status_labels = dict(TransferOrder.Status.choices)
    priority_labels = dict(TransferOrder.Priority.choices)
    context = {
        "orders": result["items"],
        "page": result["page"],
        "pages": result["pages"],
        "total": result["total"],
        "per_page": result["per_page"],
        "summary": summarize_statuses(),
        "q": query.q,
        "selected_status": query.status,
        "selected_priority": query.priority,
        "status_choices": TransferOrder.Status.choices,
        "priority_choices": TransferOrder.Priority.choices,
        "selected_status_label": status_labels.get(query.status, "全部状态"),
        "selected_priority_label": priority_labels.get(query.priority, "全部优先级"),
        "filters_active": bool(query.q or query.status or query.priority),
        "base_query": _base_query(request),
        "data_mode": "full",
        "active_view": query.status if query.status in {"blocked", "completed"} else "tasks",
    }
    return render(request, "dispatch/list.html", context)


@require_GET
def api_order_list(request: HttpRequest) -> JsonResponse:
    try:
        query = parse_list_query(request.GET)
        result = get_order_page(query)
    except RequestError as exc:
        return _json(exc.as_dict(), status=exc.http_status)
    payload = {
        "items": [serialize_order(order) for order in result["items"]],
        "page": result["page"],
        "pages": result["pages"],
        "total": result["total"],
        "per_page": result["per_page"],
    }
    return _json(payload)


@require_GET
def api_order_detail(request: HttpRequest, order_id: int) -> JsonResponse:
    try:
        order = TransferOrder.objects.select_related("berth", "operator").get(
            pk=order_id
        )
    except TransferOrder.DoesNotExist:
        return _json(
            {"error": "not_found", "message": "任务不存在"}, status=404
        )
    return _json(serialize_order(order))


@require_POST
@csrf_protect
def api_order_transition(request: HttpRequest, order_id: int) -> JsonResponse:
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _json(
            {"error": "invalid_payload", "message": "请求正文必须是有效的 JSON"},
            status=400,
        )
    if not isinstance(payload, dict) or set(payload) != {"to", "version"}:
        return _json(
            {
                "error": "invalid_payload",
                "message": "请求正文必须且只能包含 to 与 version",
            },
            status=400,
        )
    target = payload.get("to")
    version = payload.get("version")
    if not isinstance(target, str) or not isinstance(version, int) or isinstance(
        version, bool
    ):
        return _json(
            {"error": "invalid_payload", "message": "to 必须是字符串，version 必须是整数"},
            status=400,
        )
    try:
        result = transition_order(order_id, target, version)
    except RequestError as exc:
        return _json(exc.as_dict(), status=exc.http_status)
    return _json(result)


@require_GET
def healthz(request: HttpRequest) -> JsonResponse:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return _json({"status": "error", "database": "unavailable"}, status=503)
    return _json({"status": "ok", "database": "ok"})
