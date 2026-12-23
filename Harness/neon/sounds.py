"""用标准库合成游戏里的全部音效和一段循环音乐(16 位单声道 WAV)。"""
import array
import math
import random
import wave

RATE = 22050
TAU = math.tau


def render(seconds, fn):
    return [fn(i / RATE) for i in range(int(seconds * RATE))]


def sweep(f0, f1, seconds, decay, shape="sin", noise=0.0, gain=0.8):
    """从 f0 滑到 f1 的音,指数衰减,可混入噪声。"""
    out, phase = [], 0.0
    for i in range(int(seconds * RATE)):
        t = i / RATE
        k = t / seconds
        phase += TAU * f0 * (f1 / f0) ** k / RATE
        s = math.sin(phase)
        if shape == "square":
            s = 0.6 if s > 0 else -0.6
        s = s * (1 - noise) + random.uniform(-1, 1) * noise
        out.append(s * math.exp(-t * decay) * min(1, t * 400) * min(1, (seconds - t) * 100) * gain)
    return out


def mix(*tracks):
    size = max(offset + len(t) for offset, t in tracks)
    out = [0.0] * size
    for offset, track in tracks:
        for i, s in enumerate(track):
            out[offset + i] += s
    return out


def lowpass(samples, amount):
    out, last = [], 0.0
    for s in samples:
        last += (s - last) * amount
        out.append(last)
    return out


def at(seconds):
    return int(seconds * RATE)


def notes(freqs, step, length, decay, **kw):
    return mix(*[(at(i * step), sweep(f, f, length, decay, **kw)) for i, f in enumerate(freqs)])


def music():
    """8 小节 120 BPM 的合成器低音循环;尾音绕回开头,循环时没有接缝。"""
    beat, total = 0.5, 16.0
    out = [0.0] * at(total)

    def add(when, track):
        start = at(when)
        for i, s in enumerate(track):
            out[(start + i) % len(out)] += s

    kick = sweep(130, 42, 0.22, 14, gain=0.75)
    hat = sweep(6000, 6000, 0.04, 90, noise=0.95, gain=0.16)
    snare = lowpass(sweep(190, 140, 0.18, 20, noise=0.75, gain=0.5), 0.6)
    roots = [55.0, 55.0, 43.65, 49.0]  # Am Am F G
    chords = [(220, 261.6, 329.6), (220, 261.6, 329.6), (174.6, 220, 261.6), (196, 246.9, 293.7)]
    for bar in range(8):
        root, chord = roots[bar % 4], chords[bar % 4]
        for b in range(4):
            now = (bar * 4 + b) * beat
            add(now, kick)
            add(now + beat / 2, hat)
            if b % 2:
                add(now, snare)
            for e in range(4):
                note = root * (2 if e == 2 else 1)
                add(now + e * beat / 4, lowpass(sweep(note, note, 0.12, 9, "square", gain=0.42), 0.25))
            if bar >= 4 or b % 2 == 0:
                lead = chord[(b + bar) % 3] * 2
                add(now + beat / 4, sweep(lead, lead, 0.35, 8, gain=0.13))
        pad = render(4 * beat, lambda t: sum(math.sin(TAU * f * t) for f in chord)
                     * 0.045 * min(1, t * 2, (4 * beat - t) * 2))
        add(bar * 4 * beat, pad)
    return out


def make_all(folder):
    random.seed(7)
    sounds = {
        "S_Shoot": mix((0, sweep(1500, 260, 0.13, 22, "square", 0.15, 0.55)), (0, sweep(170, 60, 0.1, 30, gain=0.6))),
        "S_Hit": sweep(2100, 1700, 0.06, 45, gain=0.55),
        "S_Boom": mix((0, lowpass(sweep(150, 34, 0.5, 8, noise=0.6, gain=1.3), 0.35)), (0, sweep(700, 90, 0.2, 16, "square", 0.2, 0.3))),
        "S_Hurt": lowpass(sweep(240, 80, 0.28, 11, "square", 0.3, 0.95), 0.4),
        "S_Heal": notes((523, 659, 784), 0.06, 0.22, 12, gain=0.4),
        "S_Dash": lowpass(sweep(300, 1400, 0.26, 9, noise=0.8, gain=0.9), 0.35),
        "S_Nova": mix((0, sweep(70, 900, 0.18, 2, "square", 0.1, 0.35)), (at(0.12), lowpass(sweep(220, 28, 0.95, 4, noise=0.45, gain=1.3), 0.4))),
        "S_Overheat": notes((330, 247, 196), 0.09, 0.14, 16, shape="square", gain=0.5),
        "S_Wave": notes((220, 330, 440, 660), 0.11, 0.4, 7, shape="square", gain=0.33),
        "S_GameOver": notes((440, 392, 330, 220, 110), 0.2, 0.6, 5, shape="square", gain=0.38),
        "S_Bolt": sweep(420, 900, 0.18, 14, "square", gain=0.35),
        "S_Music": music(),
    }
    import tracks
    sounds.update(tracks.make())
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, samples in sounds.items():
        peak = max(1.0, max(abs(s) for s in samples))
        data = array.array("h", (int(s / peak * 30000) for s in samples))
        paths[name] = folder / f"{name}.wav"
        with wave.open(str(paths[name]), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(data.tobytes())
    return paths
