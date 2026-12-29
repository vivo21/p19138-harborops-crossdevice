from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.core.paginator import EmptyPage, PageNotAnInteger, Paginator
from django.db import transaction
from django.db.models import Case, Count, IntegerField, Q, QuerySet, When

from .models import TransferOrder

DEFAULT_PER_PAGE = 10
MAX_PER_PAGE = 50
MAX_QUERY_LENGTH = 80

COMPACT_FIELDS = (
    "id",
    "reference",
    "vessel_name",
    "berth_code",
    "window_start",
    "window_end",
    "status",
    "status_label",
    "priority",
    "priority_label",
    "operator_name",
    "version",
    "detail_url",
)

FULL_FIELDS = (
    "id",
    "reference",
    "vessel_name",
    "berth_code",
    "berth_name",
    "operator",
    "operator_name",
    "window_start",
    "window_end",
    "cargo_kind",
    "cargo_kind_label",
    "cargo_description",
    "tonnes",
    "status",
    "status_label",
    "priority",
    "priority_label",
    "notes",
    "version",
    "updated_at",
    "detail_url",
    "transition_url",
    "image_key",
)

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    TransferOrder.Status.SCHEDULED: {
        TransferOrder.Status.WORKING,
        TransferOrder.Status.BLOCKED,
    },
    TransferOrder.Status.WORKING: {
        TransferOrder.Status.COMPLETED,
        TransferOrder.Status.BLOCKED,
    },
    TransferOrder.Status.BLOCKED: {TransferOrder.Status.SCHEDULED},
    TransferOrder.Status.COMPLETED: set(),
}


class RequestError(ValueError):
    def __init__(
        self, code: str, message: str, http_status: int = 400, **extra: Any
    ):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status
        self.extra = extra

    def as_dict(self) -> dict[str, Any]:
        return {"error": self.code, "message": self.message, **self.extra}


@dataclass(frozen=True)
class ListQuery:
    q: str = ""
    status: str = ""
    priority: str = ""
    page: int = 1
    per_page: int = DEFAULT_PER_PAGE
    surface: str = "full"


def _positive_int(raw: str | None, name: str, default: int) -> int:
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except (TypeError, ValueError) as exc:
        raise RequestError("invalid_query", f"参数 {name} 必须是整数") from exc
    if value < 1:
        raise RequestError("invalid_query", f"参数 {name} 必须大于等于 1")
    return value


def parse_list_query(params: Any, *, allow_compact: bool = False) -> ListQuery:
    q = (params.get("q") or "").strip()
    if len(q) > MAX_QUERY_LENGTH:
        raise RequestError("invalid_query", f"搜索词不能超过 {MAX_QUERY_LENGTH} 个字符")

    status = (params.get("status") or "").strip()
    if status and status not in TransferOrder.Status.values:
        raise RequestError("invalid_query", "未知的任务状态")

    priority = (params.get("priority") or "").strip()
    if priority and priority not in TransferOrder.Priority.values:
        raise RequestError("invalid_query", "未知的优先级")

    page = _positive_int(params.get("page"), "page", 1)
    per_page = _positive_int(params.get("per_page"), "per_page", DEFAULT_PER_PAGE)
    if per_page > MAX_PER_PAGE:
        raise RequestError("invalid_query", f"per_page 不能超过 {MAX_PER_PAGE}")

    surface = (params.get("surface") or "full").strip()
    if surface not in {"full", "field"}:
        raise RequestError("invalid_query", "未知的返回视图")
    if surface == "field" and not allow_compact:
        raise RequestError("invalid_query", "当前接口不支持紧凑视图")

    return ListQuery(
        q=q,
        status=status,
        priority=priority,
        page=page,
        per_page=per_page,
        surface=surface,
    )


def ordered_orders() -> QuerySet[TransferOrder]:
    return (
        TransferOrder.objects.select_related("berth", "operator")
        .annotate(
            priority_rank=Case(
                When(priority=TransferOrder.Priority.URGENT, then=0),
                default=1,
                output_field=IntegerField(),
            )
        )
        .order_by("priority_rank", "window_start", "reference")
    )


def apply_order_filters(query: ListQuery) -> QuerySet[TransferOrder]:
    queryset = ordered_orders()
    if query.q:
        queryset = queryset.filter(
            Q(reference__icontains=query.q)
            | Q(vessel_name__icontains=query.q)
            | Q(berth__code__icontains=query.q)
            | Q(berth__name__icontains=query.q)
            | Q(operator__display_name__icontains=query.q)
            | Q(cargo_description__icontains=query.q)
            | Q(notes__icontains=query.q)
        )
    if query.status:
        queryset = queryset.filter(status=query.status)
    if query.priority:
        queryset = queryset.filter(priority=query.priority)
    return queryset


def get_order_page(query: ListQuery) -> dict[str, Any]:
    queryset = apply_order_filters(query)
    paginator = Paginator(queryset, query.per_page)
    total = paginator.count
    pages = paginator.num_pages if total else 0
    if total == 0:
        if query.page != 1:
            raise RequestError("out_of_range", "请求的页码超出范围")
        return {
            "items": [],
            "page": 1,
            "pages": 0,
            "total": 0,
            "per_page": query.per_page,
        }
    try:
        page = paginator.page(query.page)
    except PageNotAnInteger as exc:
        raise RequestError("invalid_query", "参数 page 必须是整数") from exc
    except EmptyPage as exc:
        raise RequestError("out_of_range", "请求的页码超出范围") from exc
    return {
        "items": list(page.object_list),
        "page": page.number,
        "pages": pages,
        "total": total,
        "per_page": query.per_page,
    }


def _datetime(value: Any) -> str:
    return value.isoformat() if value is not None else ""


def serialize_order(order: TransferOrder, *, compact: bool = False) -> dict[str, Any]:
    operator = order.operator
    base = {
        "id": order.pk,
        "reference": order.reference,
        "vessel_name": order.vessel_name,
        "berth_code": order.berth.code,
        "window_start": _datetime(order.window_start),
        "window_end": _datetime(order.window_end),
        "status": order.status,
        "status_label": order.status_label,
        "priority": order.priority,
        "priority_label": order.priority_label,
        "operator_name": operator.display_name if operator else None,
        "version": order.version,
        "detail_url": f"/api/orders/{order.pk}/",
    }
    if compact:
        return base
    return {
        **base,
        "berth_name": order.berth.name,
        "operator": (
            {
                "id": operator.pk,
                "display_name": operator.display_name,
                "team": operator.team,
                "initials": operator.initials,
            }
            if operator
            else None
        ),
        "cargo_kind": order.cargo_kind,
        "cargo_kind_label": order.get_cargo_kind_display(),
        "cargo_description": order.cargo_description,
        "tonnes": order.tonnes,
        "notes": order.notes,
        "updated_at": _datetime(order.updated_at),
        "transition_url": f"/api/orders/{order.pk}/transition/",
        "image_key": order.image_key,
    }


def summarize_statuses() -> dict[str, int]:
    rows = (
        TransferOrder.objects.values("status")
        .annotate(total=Count("id"))
        .order_by("status")
    )
    counts = {status: 0 for status in TransferOrder.Status.values}
    for row in rows:
        counts[row["status"]] = row["total"]
    return counts


def transition_order(order_id: int, target: str, version: int) -> dict[str, Any]:
    if target not in TransferOrder.Status.values:
        raise RequestError("invalid_payload", "未知的目标状态")
    with transaction.atomic():
        try:
            order = TransferOrder.objects.select_for_update().get(pk=order_id)
        except TransferOrder.DoesNotExist as exc:
            raise RequestError("not_found", "任务不存在", http_status=404) from exc
        if order.version != version:
            raise RequestError(
                "version_conflict",
                "任务已被其他调度员更新，请刷新后重试",
                http_status=409,
                current_version=order.version,
                status=order.status,
            )
        if target not in ALLOWED_TRANSITIONS[order.status]:
            raise RequestError(
                "invalid_transition",
                f"不能从「{order.status_label}」变为「{dict(TransferOrder.Status.choices).get(target, target)}」",
                from_status=order.status,
                to_status=target,
            )
        order.status = target
        order.version += 1
        order.save(update_fields=["status", "version", "updated_at"])
        order = TransferOrder.objects.select_related("berth", "operator").get(pk=order_id)
    return {
        "order": serialize_order(order),
        "message": f"状态已更新为「{order.status_label}」",
    }
