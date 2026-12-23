"""六段氛围音乐和剧情音效。每段都是无缝循环,由 game.py 按进度切换。"""
import math

from sounds import TAU, at, lowpass, mix, notes, render, sweep

A_MINOR = [(55.0, (220, 261.6, 329.6)), (43.65, (174.6, 220, 261.6)), (65.4, (196, 261.6, 329.6)), (49.0, (196, 246.9, 293.7))]
DARK = [(41.2, (164.8, 196, 246.9)), (41.2, (164.8, 196, 246.9)), (43.65, (174.6, 207.7, 261.6)), (38.9, (155.6, 196, 233.1))]
DAWN = [(65.4, (261.6, 329.6, 392)), (49.0, (246.9, 293.7, 392)), (55.0, (261.6, 329.6, 440)), (43.65, (261.6, 349.2, 440))]


def loop(bpm, bars, chords, kick=0, snare=False, hats=0, bass=0, bass_gain=0.4, arp=0, arp_gain=0.12, arp_up=2, pad=0.05, stab=False):
    """kick/hats/bass/arp 是每小节的次数;0 表示没有。尾音绕回开头,循环没有接缝。"""
    bar_len = 240 / bpm
    out = [0.0] * at(bar_len * bars)

    def add(when, track):
        start = at(when)
        for i, s in enumerate(track):
            out[(start + i) % len(out)] += s

    kick_s = sweep(140, 42, 0.2, 15, gain=0.8)
    snare_s = lowpass(sweep(200, 140, 0.17, 20, noise=0.75, gain=0.55), 0.6)
    hat_s = sweep(6000, 6000, 0.035, 95, noise=0.95, gain=0.14)
    cache = {}

    def tone(f, length, decay, gain, shape="sin", soft=None):
        key = (f, length, decay, gain, shape, soft)
        if key not in cache:
            t = sweep(f, f, length, decay, shape, gain=gain)
            cache[key] = lowpass(t, soft) if soft else t
        return cache[key]

    for bar in range(bars):
        root, chord = chords[bar % len(chords)]
        now = bar * bar_len
        for i in range(kick):
            add(now + i * bar_len / kick, kick_s)
        if snare:
            add(now + bar_len / 4, snare_s)
            add(now + bar_len * 3 / 4, snare_s)
            if bar == bars - 1:  # 循环末尾的过门
                for i in range(4):
                    add(now + bar_len * (0.75 + i / 16), snare_s)
        for i in range(hats):
            add(now + (i + 0.5) * bar_len / hats, hat_s)
        for i in range(bass):
            f = root * (2 if i % 4 == 2 else 1.5 if bass >= 16 and i % 8 == 7 else 1)
            add(now + i * bar_len / bass, tone(f, min(0.2, bar_len / bass), 8, bass_gain, "square", 0.25))
        for i in range(arp):
            f = chord[(i * 2 + bar) % 3] * (arp_up * 2 if i % 8 == 5 else arp_up)
            add(now + i * bar_len / arp, tone(f, 0.4, 7, arp_gain))
        if stab:
            for spot in (0, 0.375):
                for f in chord:
                    add(now + spot * bar_len, tone(f, 0.3, 9, 0.13, "square", 0.45))
        if pad:
            add(now, render(bar_len, lambda t: sum(math.sin(TAU * f * t) + 0.5 * math.sin(TAU * f * 1.004 * t) for f in chord)
                            * pad * min(1, t * 3, (bar_len - t) * 3)))
    return out


def make():
    return {
        # 循环音乐
        "S_Title": loop(84, 8, A_MINOR, arp=8, arp_gain=0.11, pad=0.075),
        "S_High": loop(128, 8, A_MINOR, kick=4, snare=True, hats=8, bass=16, arp=16, arp_gain=0.12, pad=0.04),
        "S_Boss": loop(140, 8, DARK, kick=4, snare=True, hats=8, bass=16, bass_gain=0.5, stab=True, pad=0.05),
        "S_Rage": loop(160, 8, DARK, kick=8, snare=True, hats=16, bass=16, bass_gain=0.5, arp=16, arp_gain=0.13, arp_up=4, stab=True, pad=0.03),
        "S_Dawn": loop(96, 8, DAWN, kick=2, hats=4, bass=8, bass_gain=0.25, arp=8, arp_gain=0.16, pad=0.07),
        # 剧情音效
        "S_Warn": mix(*[(at(i * 0.7), lowpass(sweep(300, 620, 0.6, 1.2, "square", gain=0.6), 0.4)) for i in range(4)]),
        "S_Pulse": lowpass(sweep(90, 32, 0.8, 4, noise=0.25, gain=1.3), 0.4),
        "S_Roar": mix((0, lowpass(sweep(70, 180, 1.3, 1.6, "square", 0.35, 1.0), 0.25)), (at(0.2), sweep(900, 120, 1.0, 3, "square", 0.2, 0.25))),
        "S_Final": mix((0, lowpass(sweep(120, 24, 2.4, 1.8, noise=0.65, gain=1.6), 0.3)), (at(0.1), sweep(1800, 60, 1.6, 2.5, "square", 0.3, 0.3))),
        "S_Win": mix((0, notes((523, 659, 784, 1047), 0.16, 0.7, 4, gain=0.4)),
                     (at(0.75), mix(*[(0, sweep(f, f, 2.2, 1.6, gain=0.3)) for f in (523, 659, 784, 1047, 1319)]))),
        # v0.3:大招、道具、预警和重武器
        "S_Ready": mix((0, notes((440, 659, 880, 1319), 0.05, 0.5, 6, gain=0.4)), (0, sweep(60, 240, 0.35, 5, "square", gain=0.5))),
        "S_Ultra": mix((0, sweep(1600, 60, 0.5, 4, "square", 0.25, 0.45)), (at(0.05), lowpass(sweep(160, 22, 1.8, 2.2, noise=0.5, gain=1.8), 0.35)),
                       (at(0.1), notes((1319, 1047, 880, 659), 0.08, 0.8, 4, gain=0.22))),
        "S_Charge": mix((0, render(1.3, lambda t: 0.4 * min(1, t) * math.sin(TAU * (220 * t + 380 * t * t)) * (0.7 + 0.3 * math.sin(TAU * 18 * t))))),
        "S_Laser": mix((0, sweep(2400, 140, 0.5, 6, "square", 0.25, 0.7)), (0, lowpass(sweep(110, 30, 0.7, 5, noise=0.4, gain=1.4), 0.4))),
        "S_Missile": sweep(1500, 260, 1.0, 0.6, noise=0.12, gain=0.4),
        "S_Blast": mix((0, lowpass(sweep(130, 24, 1.0, 4.5, noise=0.7, gain=1.9), 0.3)), (0, sweep(900, 60, 0.25, 14, "square", 0.4, 0.5))),
        "S_Beep": notes((1400, 1400, 1700, 1700, 2100), 0.12, 0.08, 20, shape="square", gain=0.4),
        "S_Power": mix((0, notes((392, 523, 659, 1047), 0.06, 0.4, 7, shape="square", gain=0.3)), (0, sweep(200, 900, 0.4, 4, gain=0.3))),
        "S_Dodge": mix((0, sweep(700, 2600, 0.35, 7, gain=0.4)), (at(0.06), sweep(2093, 2093, 0.6, 6, gain=0.25))),
        "S_Alarm": mix(*[(at(i * 0.42), lowpass(sweep(700, 330, 0.4, 1.0, "square", gain=0.8), 0.35)) for i in range(5)],
                       (0, lowpass(sweep(48, 40, 2.1, 0.7, "square", 0.1, 0.8), 0.2))),
        "S_Kill": mix((0, sweep(880, 1760, 0.1, 18, gain=0.45)), (at(0.04), sweep(1760, 1760, 0.16, 18, gain=0.3))),
        "S_Click": sweep(900, 1300, 0.07, 40, gain=0.5),
    }
