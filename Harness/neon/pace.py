"""把自动驾驶的日志变成节奏表:python pace.py <日志>...  每道防线用时、受伤、大招次数、命中率。"""
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
for path in sys.argv[1:]:
    rows = [dict(p.split("=") for p in m.split()) for m in re.findall(r"AUTO (state=.*)", open(path, encoding="utf-8-sig", errors="replace").read())]
    n = lambda r, k: float(r[k].replace(",", ""))  # noqa: E731
    print(path.split("/")[-1])
    for w in dict.fromkeys(r["wave"] for r in rows):
        part = [r for r in rows if r["wave"] == w and r["state"] in "15"]
        if len(part) > 1:
            a, b = part[0], part[-1]
            shots = n(b, "shots") - n(a, "shots")
            print(f"  第{w}道 {n(b, 'time') - n(a, 'time') + 2:4.0f} 秒  击落 {n(b, 'kills') - n(a, 'kills'):3.0f}  受伤 {n(b, 'hurt') - n(a, 'hurt'):4.0f}  "
                  f"大招 {n(b, 'novas') - n(a, 'novas'):.0f}  命中 {100 * (n(b, 'hits') - n(a, 'hits')) / max(1, shots):3.0f}%  等级 {b['tier']}  能量 {b['charge']}  续关 {b['continues']}")
    print("  最后:", rows[-1] if rows else "没有数据")
