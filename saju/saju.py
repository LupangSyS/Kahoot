#!/usr/bin/env python3
"""Saju (Four Pillars / BaZi) wealth calculator.

Pillars, solar terms and luck cycles come from `lunar_python` (astronomical
tables). Ten-gods, strength score and wealth reading are a transparent
heuristic written here, NOT unsewiki's proprietary engine.

Usage: python3 saju.py 1990-05-17 14:30 --gender m [--lon 100.5]
"""
import argparse
from datetime import datetime, timedelta
from lunar_python import Solar

STEMS = "甲乙丙丁戊己庚辛壬癸"
ELEM = {s: e for s, e in zip(STEMS, "木木火火土土金金水水")}
ELEM_TH = {"木": "ไม้", "火": "ไฟ", "土": "ดิน", "金": "ทอง", "水": "น้ำ"}
PRODUCES = {"木": "火", "火": "土", "土": "金", "金": "水", "水": "木"}
CONTROLS = {"木": "土", "土": "水", "水": "火", "火": "金", "金": "木"}
GODS = {  # (relation, same polarity?) -> name
    ("peer", True): "比肩", ("peer", False): "劫財",
    ("out", True): "食神", ("out", False): "傷官",
    ("wealth", True): "偏財", ("wealth", False): "正財",
    ("power", True): "七殺", ("power", False): "正官",
    ("res", True): "偏印", ("res", False): "正印",
}
GROUP = {"比肩": "peer", "劫財": "peer", "食神": "out", "傷官": "out",
         "偏財": "wealth", "正財": "wealth", "七殺": "power", "正官": "power",
         "偏印": "res", "正印": "res"}
GROUP_TH = {"peer": "พวกพ้อง(比劫)", "out": "ผลผลิต/ฝีมือ(食傷)",
            "wealth": "ทรัพย์(財)", "power": "อำนาจ/งาน(官殺)", "res": "ผู้อุปถัมภ์/ความรู้(印)"}


def ten_god(dm, s):
    a, b = ELEM[dm], ELEM[s]
    same = (STEMS.index(dm) % 2) == (STEMS.index(s) % 2)
    if a == b: rel = "peer"
    elif PRODUCES[a] == b: rel = "out"
    elif CONTROLS[a] == b: rel = "wealth"
    elif CONTROLS[b] == a: rel = "power"
    else: rel = "res"
    return GODS[(rel, same)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("date", help="YYYY-MM-DD (Gregorian)")
    p.add_argument("time", help="HH:MM local clock time")
    p.add_argument("--gender", choices=["m", "f"], required=True)
    p.add_argument("--lon", type=float, help="birth longitude; with --tz applies true-solar-time correction")
    p.add_argument("--tz", type=float, default=7.0, help="timezone offset hours (default 7 = Thailand)")
    a = p.parse_args()

    dt = datetime.strptime(f"{a.date} {a.time}", "%Y-%m-%d %H:%M")
    if a.lon is not None:  # shift by longitude difference to standard meridian
        dt += timedelta(minutes=4 * (a.lon - a.tz * 15))
    ec = Solar.fromYmdHms(dt.year, dt.month, dt.day, dt.hour, dt.minute, 0).getLunar().getEightChar()

    names = ["ปี", "เดือน", "วัน", "ยาม"]
    gz = [ec.getYear(), ec.getMonth(), ec.getDay(), ec.getTime()]
    hide = [ec.getYearHideGan(), ec.getMonthHideGan(), ec.getDayHideGan(), ec.getTimeHideGan()]
    dm = gz[2][0]
    print(f"เวลาที่ใช้คำนวณ: {dt:%Y-%m-%d %H:%M}   Day Master: {dm} ({ELEM_TH[ELEM[dm]]})\n")

    score = {k: 0.0 for k in GROUP_TH}
    # weights: visible stems 10 (day stem is self); branch hidden stems: main qi
    # gets the branch weight, others a third of it. Month branch counts most.
    stem_w, branch_w = [10, 12, 0, 10], [8, 30, 12, 10]
    print("เสา   ก้านฟ้า(十神)        ก้านดินซ่อน")
    for i in range(4):
        s, b = gz[i][0], gz[i][1]
        g = "日主" if i == 2 else ten_god(dm, s)
        if i != 2:
            score[GROUP[g]] += stem_w[i]
        hs = hide[i]
        for j, h in enumerate(hs):
            score[GROUP[ten_god(dm, h)]] += branch_w[i] * (1 if j == 0 else 1 / 3)
        print(f"{names[i]:<5} {s}{b}  {g:<8}  " + " ".join(f"{h}({ten_god(dm, h)})" for h in hs))

    total = sum(score.values())
    print("\nสัดส่วนพลัง (heuristic):")
    for k, v in sorted(score.items(), key=lambda x: -x[1]):
        print(f"  {GROUP_TH[k]:<28}{v / total * 100:5.1f}%  " + "#" * round(v / total * 40))
    self_pct = (score["peer"] + score["res"]) / total * 100
    strong = self_pct >= 50
    print(f"\nพลังฝั่งตัวเอง (比劫+印) = {self_pct:.1f}% → ดวง{'แข็ง' if strong else 'อ่อน'}")
    w = score["wealth"] / total * 100
    print("การอ่านด้านทรัพย์:")
    if strong and w >= 15:
        print("  ตัวแข็งและมีดาวทรัพย์พอ → รับภาระลงทุน/ทำธุรกิจได้ดี")
    elif strong:
        print("  ตัวแข็งแต่ทรัพย์น้อย → มีแรงแต่ต้องสร้างช่องทางหาเงินเพิ่ม (ผลผลิต 食傷 ช่วยแปลงฝีมือเป็นเงิน)")
    elif w >= 15:
        print("  ตัวอ่อนแต่ทรัพย์มาก (財多身弱) → เงินผ่านมือเยอะแต่เก็บยาก ควรหาหุ้นส่วน/ผู้หนุน ระวังลงทุนเกินตัว")
    else:
        print("  ตัวอ่อนและทรัพย์น้อย → เน้นสะสมวิชา/เงินออมแบบมั่นคง ค่อยขยับ")

    yun = ec.getYun(1 if a.gender == "m" else 0)
    print(f"\nจังหวะ 10 ปี (大運) เริ่มอายุ ~{yun.getStartYear()} ปี {yun.getStartMonth()} เดือน:")
    for d in yun.getDaYun()[1:9]:
        gzs = d.getGanZhi()
        g = ten_god(dm, gzs[0])
        mark = "★ ทรัพย์" if GROUP[g] == "wealth" else ""
        print(f"  อายุ {d.getStartAge():>2}-{d.getEndAge():<2} ({d.getStartYear()}-{d.getEndYear()})  {gzs} {g} {mark}")
    print("\n* ผลเชิงบันเทิง/heuristic ไม่ใช่คำแนะนำการลงทุน")


if __name__ == "__main__":
    main()
