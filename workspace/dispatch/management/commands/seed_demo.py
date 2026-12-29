from __future__ import annotations

from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from dispatch.models import Berth, Operator, TransferOrder

DISPATCH_DAY = date(2026, 12, 29)

BERTS = [
    ("A1", "东一泊", "A区"),
    ("A2", "东二泊", "A区"),
    ("A3", "东三泊", "A区"),
    ("B1", "西一泊", "B区"),
    ("B2", "西二泊", "B区"),
    ("C1", "罐区一号", "C区"),
]

OPERATORS = [
    ("林澈", "甲班", "林"),
    ("周岚", "乙班", "周"),
    ("沈砚", "甲班", "沈"),
    ("许舟", "丙班", "许"),
    ("陆遥", "丙班", "陆"),
]

ROWS = [
    ("岚舟 07", "A1", 0, "container", "集装箱 48 标箱", 620, "scheduled", "urgent", "优先靠泊；桥吊 3 号机已就位。"),
    ("澄云 12", "A2", 1, "bulk", "散装矿砂", 1850, "working", "normal", "舱单已核对。"),
    ("朔风 03", "B1", 2, "general", "钢材与管件", 940, "completed", "normal", ""),
    ("泊岳 09", "C1", 3, "tank", "液体化工品（非危）", 1300, "blocked", "normal", "需在作业前复核管线压力。"),
    ("宁汐 18", "A3", 4, "container", "集装箱 36 标箱", 510, "scheduled", "normal", "两票货分舱装载。"),
    (
        "远岫 21",
        "B2",
        None,
        "bulk",
        "散装粮食",
        2100,
        "working",
        "urgent",
        "夜间到港，等待拖轮窗口；\n负责人待分配；靠泊前需复核潮位、缆绳与船岸通讯频道。\n同步通知堆场预留 B2 西侧查验通道，并在作业前再次确认卸船顺序。\n若潮位超过警戒线，暂缓靠泊并回报调度中心。",
    ),
    ("青屿 05（夜航加班驳船）", "A1", 0, "container", "集装箱 60 标箱", 760, "completed", "normal", ""),
    ("川渡 11", "C1", 1, "tank", "液体罐箱", 880, "blocked", "urgent", "罐温读数偏高，已通知船方复核。"),
    ("望舒 08", "A2", 2, "general", "风电叶片附件", 430, "scheduled", "normal", "超长件；堆场通道东侧预留。"),
    ("归帆 15", "B1", 3, "bulk", "散装水泥熟料", 1620, "working", "normal", "防尘网已布置。"),
    ("墨洲 22", "A3", 4, "container", "集装箱 24 标箱", 340, "completed", "normal", ""),
    ("雁栖 06", "B2", 0, "general", "纸浆与卷筒纸", 690, "blocked", "normal", "怕潮，需加盖篷布。"),
    ("长庚 16", "C1", 1, "tank", "液体罐箱", 1150, "scheduled", "urgent", "优先完成交接；计量单待签。"),
    ("沧浪 10", "A1", 2, "bulk", "散装矿砂", 1750, "working", "normal", ""),
    ("鹭汀 14", "A2", 3, "container", "集装箱 52 标箱", 640, "completed", "urgent", "班期紧张，需在 17:00 前离泊。"),
    ("寒山 20", "B1", 4, "bulk", "散装粮食", 1980, "blocked", "normal", "熏蒸证明已附。"),
    ("南舸 02", "A3", None, "general", "机械设备", 520, "scheduled", "normal", "尚未分配随车调度员。"),
    ("松照 13", "B2", 0, "bulk", "散装矿砂", 1450, "working", "normal", ""),
    ("澄云 07", "A2", 1, "container", "集装箱 30 标箱", 410, "completed", "normal", "含两票冷藏箱。"),
    ("岩渡 19", "C1", 2, "tank", "液体罐箱", 990, "blocked", "normal", "作业区照明检修，请走北侧通道。"),
    ("星槎 04", "A1", 3, "container", "集装箱 66 标箱", 810, "scheduled", "urgent", "加急任务；优先安排集卡。"),
    ("雾汀 17", "A3", 4, "general", "钢卷", 730, "working", "normal", ""),
    ("泊岳 08", "B1", 0, "bulk", "散装粮食", 1540, "completed", "normal", "需核对水尺计量。"),
    ("朔风 12", "B2", 1, "general", "纸浆", 620, "blocked", "normal", "湿度记录已上传。"),
    ("归帆 23", "A2", 2, "container", "集装箱 40 标箱", 550, "scheduled", "normal", "等待理货复点。"),
    ("墨洲 05", "A3", 3, "bulk", "散装水泥熟料", 1380, "working", "normal", ""),
    ("远岫 09", "A1", 4, "container", "集装箱 18 标箱", 260, "completed", "normal", "当日最后一班驳运。"),
]


class Command(BaseCommand):
    help = "Create or update the deterministic fictional dispatch dataset."

    def add_arguments(self, parser) -> None:
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Delete existing dispatch rows before seeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options) -> None:
        if options["reset"]:
            TransferOrder.objects.all().delete()
            Operator.objects.all().delete()
            Berth.objects.all().delete()

        berths = {
            code: Berth.objects.get_or_create(
                code=code, defaults={"name": name, "zone": zone}
            )[0]
            for code, name, zone in BERTS
        }
        operators = {
            name: Operator.objects.get_or_create(
                display_name=name, defaults={"team": team, "initials": initials}
            )[0]
            for name, team, initials in OPERATORS
        }
        tz = timezone.get_current_timezone()
        for index, row in enumerate(ROWS, start=1):
            vessel, berth_code, operator_index, cargo, description, tonnes, status, priority, notes = row
            start = datetime.combine(DISPATCH_DAY, time(hour=6, minute=0)) + timedelta(
                minutes=(index - 1) * 30
            )
            start = timezone.make_aware(start, tz)
            end = start + timedelta(minutes=120 if index % 3 else 90)
            TransferOrder.objects.update_or_create(
                reference=f"BP-{DISPATCH_DAY:%y%m%d}-{index:02d}",
                defaults={
                    "vessel_name": vessel,
                    "berth": berths[berth_code],
                    "operator": (
                        operators[OPERATORS[operator_index][0]]
                        if operator_index is not None
                        else None
                    ),
                    "cargo_kind": cargo,
                    "cargo_description": description,
                    "tonnes": tonnes,
                    "window_start": start,
                    "window_end": end,
                    "status": status,
                    "priority": priority,
                    "notes": notes,
                },
            )

        self.stdout.write(
            self.style.SUCCESS(
                "seeded 27 orders, 6 berths, 5 operators "
                f"(timezone {settings.TIME_ZONE}, dispatch day {DISPATCH_DAY.isoformat()})"
            )
        )
