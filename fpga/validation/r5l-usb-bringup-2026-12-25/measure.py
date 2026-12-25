"""SRAM に書いた試験回路の結果を読む。不合格なら終了コード 1、判定できなければ 2。

python measure.py jtag    速さごとの通信の誤り (どの回路でもよい)
python measure.py io      信号線の短絡とクロック
python measure.py ddr     DDR3 (約45秒。書き込みの直後に動かす)
python measure.py hdmi    フレーム数、モニターの検出、EDID
"""
import csv
import sys
import time
from pathlib import Path

from jtag import ER2, IDCODE, Jtag


def jtag(j):
    good = True
    for div in (299, 29, 5, 2, 1, 0):  # 30/(div+1) MHz
        j.speed(div)
        bad = sum(v != IDCODE for _ in range(5) for v in j.idcodes(200))
        print("TCK %4.1f MHz、1000回のうち誤り %d 回" % (30 / (div + 1), bad), "" if div else "(参考。合否に入れない)")
        good = good and (not bad or not div)
    j.speed(29)
    return good


def io(j):
    pins = list(csv.DictReader(open(Path(__file__).with_name("pins.csv"), encoding="utf8")))
    n = len(pins)

    def get():
        v = j.tagged(0xA5C35A7E, n + 32)
        return [v >> i & 1 for i in range(n)], v >> (n + 4)

    j.write32(ER2, 0)
    c0, t = get()[1], time.perf_counter()
    time.sleep(1)
    c1, dt = get()[1], time.perf_counter() - t
    mhz = ((c1 - c0) % (1 << 28)) / dt / 1e6
    j.write32(ER2, 0x1FF)  # どの線も引かない
    time.sleep(.02)
    base = get()[0]
    stuck, short = [], []
    for i, p in enumerate(pins):
        j.write32(ER2, 0x100 | i)
        time.sleep(.004)
        v = get()[0]
        if v[i]:
            stuck.append(p["net"])
        if o := [q["net"] for k, q in enumerate(pins) if k != i and base[k] and not v[k]]:
            short.append((p["net"], o))
    j.write32(ER2, 0)
    low = [p["net"] for p, b in zip(pins, base) if not b]
    print("クロック %.2f MHz、信号線 %d 本" % (mhz, n))
    print("引かなくても Low:", low, "(モニターをつなぐと F_HPD は Low になる)")
    print("Low にできない:", stuck)
    print("一緒に Low になる:", short)
    return abs(mhz - 27) < .1 and not stuck and not short and set(low) <= {"F_HPD"}


def ddr(j):
    names = ["初期化待ち", "容量検出", "書込み1", "照合1", "書込み2 (反転)", "照合2 (反転)", "不一致", "終了"]
    t0, last, seen = time.time(), None, set()
    while time.time() - t0 < 100:
        v = j.tagged(0xD3A5C37E, 64)
        st = v & 3 | (v >> 44 & 1) << 2
        if st != last:
            print("%5.1f 秒 %s 容量 %s 番地 0x%07X" % (time.time() - t0, names[st], ("1 Gbit", "2 Gbit")[v >> 4 & 1], v >> 5 & 0x7FFFFFF), flush=True)
            last = st
            seen.add(st)
        if st in (6, 7):
            if st == 6 or v >> 3 & 1:
                return False
            if {3, 4, 5} <= seen:
                return True
            print("照合を途中から見たので判定できない。回路を書き直した直後に動かす")
            return None
        time.sleep(.05)
    print("時間切れ")
    return False


def hdmi(j):
    def get():
        return j.tagged(0xB7C15A3E, 32)

    line = lambda scl, sda: j.write32(ER2, (not scl) | (not sda) << 1)

    def start():
        line(1, 1), line(1, 0), line(0, 0)

    def write(b):
        for i in range(7, -1, -1):
            x = b >> i & 1
            line(0, x), line(1, x), line(0, x)
        line(0, 1), line(1, 1)
        ack = not get() >> 1 & 1
        line(0, 1)
        return ack

    def read(ack):
        v = 0
        for _ in range(8):
            line(0, 1), line(1, 1)
            v = v << 1 | get() >> 1 & 1
        line(0, 1), line(0, not ack), line(1, not ack), line(0, not ack)
        return v

    a, t = get(), time.perf_counter()
    time.sleep(2)
    b, dt = get(), time.perf_counter() - t
    lock, hpd, fps = b >> 3 & 1, not b >> 2 & 1, ((b >> 16) - (a >> 16)) % 65536 / dt
    print("PLL %d、モニター検出 %s、毎秒 %.2f 枚" % (lock, hpd, fps))
    line(1, 1), start()
    ok = write(0xA0) and write(0)
    start()
    ok = ok and write(0xA1)
    e = [read(i < 127) for i in range(128)] if ok else []
    line(0, 0), line(1, 0), line(1, 1)
    ok = bool(ok) and bytes(e[:8]).hex() == "00ffffffffffff00" and sum(e) % 256 == 0
    print("EDID", "正常" if ok else "読めない")
    if ok:
        d = e[54:72]
        print("推奨の解像度 %d x %d" % (d[2] | (d[4] >> 4) << 8, d[5] | (d[7] >> 4) << 8))
    print("映像が正しいかは画面を見て確かめる")
    return ok and bool(lock) and hpd and 55 < fps < 61


if __name__ == "__main__":
    tests = dict(jtag=jtag, io=io, ddr=ddr, hdmi=hdmi)
    if len(sys.argv) != 2 or sys.argv[1] not in tests:
        raise SystemExit(__doc__)
    link = Jtag()
    try:
        good = tests[sys.argv[1]](link)
    finally:
        link.close()
    print("判定できない" if good is None else "合格" if good else "不合格")
    raise SystemExit(2 if good is None else not good)
