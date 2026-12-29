from __future__ import annotations

from django.db import models
from django.db.models import F, Q


class Berth(models.Model):
    code = models.CharField(max_length=4, unique=True)
    name = models.CharField(max_length=40)
    zone = models.CharField(max_length=20)

    class Meta:
        ordering = ["code"]

    def __str__(self) -> str:
        return f"{self.code} {self.name}"


class Operator(models.Model):
    display_name = models.CharField(max_length=24, unique=True)
    team = models.CharField(max_length=24)
    initials = models.CharField(max_length=2)

    class Meta:
        ordering = ["display_name"]

    def __str__(self) -> str:
        return self.display_name


class TransferOrder(models.Model):
    class CargoKind(models.TextChoices):
        CONTAINER = "container", "集装箱"
        BULK = "bulk", "散货"
        TANK = "tank", "液体罐"
        GENERAL = "general", "件杂货"

    class Status(models.TextChoices):
        SCHEDULED = "scheduled", "待作业"
        WORKING = "working", "作业中"
        COMPLETED = "completed", "已完成"
        BLOCKED = "blocked", "已阻断"

    class Priority(models.TextChoices):
        URGENT = "urgent", "紧急"
        NORMAL = "normal", "常规"

    reference = models.CharField(max_length=20, unique=True)
    vessel_name = models.CharField(max_length=60)
    berth = models.ForeignKey(Berth, on_delete=models.PROTECT, related_name="orders")
    operator = models.ForeignKey(
        Operator,
        on_delete=models.PROTECT,
        related_name="orders",
        null=True,
        blank=True,
    )
    cargo_kind = models.CharField(max_length=12, choices=CargoKind.choices)
    cargo_description = models.CharField(max_length=120)
    tonnes = models.PositiveIntegerField()
    window_start = models.DateTimeField()
    window_end = models.DateTimeField()
    status = models.CharField(
        max_length=12, choices=Status.choices, default=Status.SCHEDULED
    )
    priority = models.CharField(
        max_length=8, choices=Priority.choices, default=Priority.NORMAL
    )
    notes = models.TextField(blank=True)
    version = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["window_start", "reference"]
        indexes = [
            models.Index(fields=["status", "window_start"]),
            models.Index(fields=["priority", "window_start"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(window_end__gt=F("window_start")),
                name="dispatch_window_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="dispatch_version_positive",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.reference} {self.vessel_name}"

    @property
    def status_label(self) -> str:
        return self.get_status_display()

    @property
    def priority_label(self) -> str:
        return self.get_priority_display()

    @property
    def cargo_kind_label(self) -> str:
        return self.get_cargo_kind_display()

    @property
    def image_key(self) -> str:
        return self.cargo_kind
