import json
import os
import random
import string
import threading
import time
from typing import Dict, List

DATA_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))

SURNAMES = ["沙", "惠", "李", "王", "张", "刘", "陈", "杨", "赵", "黄", "周", "吴", "徐", "孙", "马", "朱", "胡", "郭", "何", "高"]
PHONE_PREFIXES = [
    "130", "131", "135", "136", "137", "138", "139", "150", "151", "152", "155", "156", "157", "158", "159",
    "166", "170", "175", "176", "177", "178", "180", "181", "182", "183", "185", "186", "187", "188", "189",
    "191", "198",
]
PRODUCTS = ["日用品", "服装", "食品", "文件", "数码配件", "化妆品", "母婴用品", "鞋靴", "家居用品", "配件"]
ROAD_NAMES = ["人民", "解放", "中山", "建设", "文化", "新华", "和平", "胜利", "花园", "学院", "科技", "工业", "民族", "滨江", "朝阳", "幸福"]
ROAD_TYPES = ["路", "街", "大道"]
COMMUNITIES = ["幸福小区", "阳光花园", "翠苑小区", "锦绣华庭", "和谐家园", "盛世华府", "东方家园", "丽景苑"]
TOWNS = ["城关镇", "新华镇", "李寨镇", "青山乡"]
VILLAGES = ["东村", "西村", "张庄", "李庄"]


def _load_json(name: str):
    path = os.path.join(DATA_DIR, name)
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def load_regions():
    return _load_json("regions.json")


def load_areas():
    return _load_json("areas.json")


def parse_prefixes(raw: str) -> List[str]:
    data = json.loads(raw)
    if not isinstance(data, list):
        return [str(data)]
    return [str(item) for item in data]


def random_digits(length: int) -> str:
    chars = []
    for _ in range(length):
        chars.append(str(random.randint(0, 9)))
    return "".join(chars)


def random_letters(length: int) -> str:
    chars = []
    for _ in range(length):
        chars.append(random.choice(string.ascii_uppercase))
    return "".join(chars)


_sf_tail_lock = threading.Lock()
_last_sf_tail = -1


def timestamp_digits(length: int) -> str:
    global _last_sf_tail
    width = length or 9
    span = 10 ** width
    with _sf_tail_lock:
        tail = int(time.time() * 1000) % span
        if tail <= _last_sf_tail:
            tail = (_last_sf_tail + 1) % span
        _last_sf_tail = tail
    return "%0*d" % (width, tail)


def make_waybill(prefixes: List[str], digits: int, letters: int) -> str:
    pool = prefixes or [""]
    prefix = random.choice(pool)
    letter_part = random_letters(letters) if letters else ""
    if prefix == "SF5156":
        number = timestamp_digits(digits or 9)
    else:
        number = random_digits(digits or 0)
    return "%s%s%s" % (prefix, letter_part, number)


def random_masked_name() -> str:
    return random.choice(SURNAMES) + "**"


def random_phone() -> str:
    return random.choice(PHONE_PREFIXES) + "****" + random_digits(4)


def random_clock() -> str:
    hour = random.randint(0, 23)
    minute = random.randint(0, 59)
    return "%s时%02d分" % (hour, minute)


def random_piece() -> str:
    total = random.choice([1, 1, 1, 2, 2, 3, 4, 5])
    index = random.randint(1, total)
    return "%s/%s" % (index, total)


def random_door() -> str:
    block = random.randint(1, 100)
    unit = random.choice(["1", "2"])
    floor = random.randint(1, 21)
    house = random.randint(1, 4)
    room = "%s%02d" % (floor, house)
    return "%s幢%s单元%s" % (block, unit, room)


def random_addr() -> str:
    area = random.choice(load_areas())
    base = area["p"] + random.choice(area["d"])
    road = random.choice(ROAD_NAMES) + random.choice(ROAD_TYPES)
    number = "%s号" % (random.randint(1, 980))
    community = random.choice(COMMUNITIES)
    building = random.choice([
        "%s栋" % random.randint(1, 18),
        "%s号楼" % random.randint(1, 12),
        random.choice(["A", "B", "C"]) + "座",
    ])
    unit = "%s单元" % random.randint(1, 6)
    floor = random.randint(1, 24)
    room = "%s%02d" % (floor, random.randint(1, 8))
    if random.random() < 0.2:
        return base + random.choice(TOWNS) + random.choice(VILLAGES) + "%s号" % random.randint(1, 28)
    return base + road + number + community + building + unit + room


def build_random_all(courier: Dict[str, object], keep: Dict[str, str]) -> Dict[str, str]:
    prefixes = courier["prefixes"]
    if not isinstance(prefixes, list):
        prefixes = [""]
    piece = random_piece()
    qty = str(random.randint(1, 9))
    seq = piece.split("/")[0]
    return {
        "courier_id": str(courier["id"]),
        "brand": str(courier["brand"]),
        "brand_en": str(courier["brand_en"]),
        "corner": str(courier["package_type"]),
        "hotline": str(courier["hotline"]),
        "website": str(courier["website"]),
        "print_date": keep.get("print_date", ""),
        "print_time": random_clock(),
        "page_no": piece,
        "piece_mark": piece,
        "waybill_no": make_waybill(prefixes, int(courier["digits"]), int(courier["letters"])),
        "recv_name": random_masked_name(),
        "recv_phone": random_phone(),
        "recv_province": keep.get("recv_province", ""),
        "recv_city": keep.get("recv_city", ""),
        "recv_district": keep.get("recv_district", ""),
        "recv_community": keep.get("recv_community", ""),
        "recv_door": random_door(),
        "send_name": random_masked_name(),
        "send_phone": random_phone(),
        "send_addr": random_addr(),
        "qty": qty,
        "seq": seq,
        "product": random.choice(PRODUCTS),
        "inspected": keep.get("inspected", ""),
    }
