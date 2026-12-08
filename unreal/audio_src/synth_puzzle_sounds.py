# Synthesises the three puzzle sounds (solve clunk, catch latch, drawer thunk) as 48 kHz mono WAVs.
# Pure standard library: damped sinusoids with pitch drops, filtered noise, and a small-room tail.
import math, random, struct, sys, wave

SR = 48000
random.seed(7)


def buf(seconds):
    return [0.0] * int(SR * seconds)


def tone(out, f, dur, vol, f2=None, when=0.0, attack=0.002, curve=5.0):
    """Sine that glides f -> f2 with an exponential decay over dur."""
    n = int(dur * SR); start = int(when * SR); ph = 0.0
    for i in range(n):
        if start + i >= len(out): break
        t = i / n
        fr = f if f2 is None else f * (f2 / f) ** min(1.0, t * 1.6)
        ph += 2 * math.pi * fr / SR
        env = math.exp(-curve * t) * min(1.0, i / max(1, attack * SR)) * (1 - t) ** 0.5
        out[start + i] += math.sin(ph) * vol * env


def biquad(kind, f, q):
    w = 2 * math.pi * f / SR; a = math.sin(w) / (2 * q); c = math.cos(w)
    if kind == 'lowpass': b0, b1, b2 = (1 - c) / 2, 1 - c, (1 - c) / 2
    elif kind == 'highpass': b0, b1, b2 = (1 + c) / 2, -(1 + c), (1 + c) / 2
    else: b0, b1, b2 = a, 0.0, -a  # bandpass
    a0, a1, a2 = 1 + a, -2 * c, 1 - a
    return b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0


def noise(out, dur, vol, kind='lowpass', f=1000.0, q=0.707, when=0.0, attack=0.001, curve=6.0):
    n = int(dur * SR); start = int(when * SR)
    b0, b1, b2, a1, a2 = biquad(kind, f, q)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(n + int(0.02 * SR)):
        if start + i >= len(out): break
        t = min(1.0, i / n)
        x = random.uniform(-1, 1) if i < n else 0.0
        y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x, y1, y
        env = math.exp(-curve * t) * min(1.0, i / max(1, attack * SR))
        out[start + i] += y * vol * env


def room(out, mix=0.12, size=1.0, damp=0.45):
    """Small Schroeder reverb: four damped combs and two all-passes."""
    combs = [int(SR * d * size) for d in (0.0297, 0.0371, 0.0411, 0.0437)]
    fb = 0.72; wet = [0.0] * len(out)
    for d in combs:
        line = [0.0] * d; idx = 0; lp = 0.0
        for i, x in enumerate(out):
            y = line[idx]
            lp = y * (1 - damp) + lp * damp
            line[idx] = x + lp * fb
            idx = (idx + 1) % d
            wet[i] += y * 0.25
    for d in (int(SR * 0.005), int(SR * 0.0017)):
        line = [0.0] * d; idx = 0; g = 0.5
        for i, x in enumerate(wet):
            y = line[idx]
            v = x + y * g
            line[idx] = v
            wet[i] = y - v * g
            idx = (idx + 1) % d
    for i in range(len(out)):
        out[i] = out[i] * (1 - mix * 0.3) + wet[i] * mix


def save(path, out, peak=0.89):
    m = max(1e-9, max(abs(v) for v in out)); k = peak / m
    fade = int(0.03 * SR)
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        frames = bytearray()
        for i, v in enumerate(out):
            g = min(1.0, (len(out) - i) / fade)
            frames += struct.pack('<h', int(max(-1.0, min(1.0, v * k * g)) * 32767))
        w.writeframes(bytes(frames))


def clunk():
    # heavy brass mechanism dropping home: low body, a short knock, a faint ring of the casket's brass
    o = buf(1.1)
    tone(o, 150, 0.2, 0.55, f2=58, curve=4.0)
    tone(o, 92, 0.3, 0.3, f2=46, curve=4.5)
    noise(o, 0.07, 0.42, 'lowpass', 1100)
    noise(o, 0.012, 0.3, 'bandpass', 2600, 1.2)
    tone(o, 128, 0.12, 0.22, f2=70, when=0.085, curve=5.0)   # second, softer seat
    noise(o, 0.04, 0.16, 'lowpass', 900, when=0.085)
    for f, v in ((523, 0.055), (1317, 0.032), (2140, 0.02), (3180, 0.01)):
        tone(o, f * random.uniform(0.985, 1.015), 0.6, v, curve=4.2)
    room(o, mix=0.2, size=1.25)
    return o


def thunk():
    # a wooden drawer meeting its stop
    o = buf(0.6)
    tone(o, 105, 0.16, 0.5, f2=52, curve=4.5)
    tone(o, 236, 0.07, 0.18, f2=180, curve=6.0)
    tone(o, 412, 0.045, 0.08, curve=7.0)
    noise(o, 0.06, 0.34, 'lowpass', 700)
    noise(o, 0.008, 0.2, 'bandpass', 1900, 1.0)
    room(o, mix=0.14, size=0.85)
    return o


def latch():
    # a small sprung catch: sharp tick, then the bolt and a trace of spring
    o = buf(0.5)
    noise(o, 0.006, 0.6, 'bandpass', 3400, 1.4)
    tone(o, 2900, 0.012, 0.22, f2=1900, curve=6.0)
    tone(o, 310, 0.1, 0.2, f2=150, when=0.035, curve=5.0)
    noise(o, 0.05, 0.24, 'bandpass', 1500, 2.0, when=0.035)
    tone(o, 2640, 0.16, 0.035, when=0.04, curve=5.5)
    tone(o, 3975, 0.11, 0.018, when=0.04, curve=6.0)
    room(o, mix=0.13, size=0.8)
    return o


def bell(o, f, vol, dur, when=0.0):
    # small struck-metal bell: inharmonic partials, the upper ones dying first
    for mult, v, d in ((1.0, 1.0, 1.0), (2.76, 0.4, 0.55), (5.4, 0.2, 0.3), (8.93, 0.08, 0.18)):
        tone(o, f * mult, dur * d, vol * v, when=when, attack=0.003, curve=5.5)


def pickup():
    # brass leaving velvet: a breath of scrape, then two small bells a fifth apart
    o = buf(2.2)
    noise(o, 0.1, 0.1, 'highpass', 5000, curve=5.0)
    noise(o, 0.18, 0.07, 'bandpass', 2600, 1.2, attack=0.03, curve=3.5)
    bell(o, 1318.5, 0.3, 1.2)
    bell(o, 1975.5, 0.25, 1.6, when=0.07)
    room(o, mix=0.24, size=1.3)
    return o


def sweep_noise(out, dur, vol, f1, f2, q, when=0.0, attack=0.2):
    """Band-passed noise whose centre glides f1 -> f2, swelling in and fading out."""
    n = int(dur * SR); start = int(when * SR)
    x1 = x2 = y1 = y2 = 0.0
    b0 = b1 = b2 = a1 = a2 = 0.0
    for i in range(n):
        if start + i >= len(out): break
        t = i / n
        if i % 48 == 0:
            b0, b1, b2, a1, a2 = biquad('bandpass', f1 * (f2 / f1) ** t, q)
        x = random.uniform(-1, 1)
        y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x, y1, y
        env = min(1.0, t / attack) * (1 - t) ** 1.6
        out[start + i] += y * vol * env


def leaf_tick():
    # the medallion's leaf passing a detent: a very small, bright tick
    o = buf(0.2)
    noise(o, 0.016, 0.5, 'bandpass', 5200, 5.0)
    tone(o, 3900, 0.02, 0.08, f2=2600, curve=7.0)
    room(o, mix=0.06, size=0.6)
    return o


def whoosh():
    # something thin swinging through the air
    o = buf(0.9)
    sweep_noise(o, 0.5, 0.6, 320, 1300, 0.8)
    room(o, mix=0.2, size=1.1)
    return o


def ball_hit():
    # a steel ball meeting a brass wall under glass: one small bright tick
    o = buf(0.14)
    tone(o, 3900, 0.03, 0.5, f2=2100, attack=0.0005, curve=5.0)
    tone(o, 6100, 0.014, 0.16, f2=4200, attack=0.0005, curve=6.0)
    noise(o, 0.012, 0.55, 'highpass', 3500, attack=0.0004, curve=5.0)
    room(o, mix=0.05, size=0.5)
    return o


def ball_roll(seconds=2.4, lap=0.3):
    # the ball rolling on the tray: band-passed noise with an uneven grain; the end is folded into the start so it loops
    n = int(SR * seconds); extra = int(SR * lap)
    o = [0.0] * (n + extra)
    b0, b1, b2, a1, a2 = biquad('bandpass', 1700, 1.6)
    c0, c1, c2, d1, d2 = biquad('lowpass', 420, 0.7)
    x1 = x2 = y1 = y2 = u1 = u2 = v1 = v2 = 0.0
    g = 1.0; gt = 1.0
    for i in range(n + extra):
        x = random.uniform(-1, 1)
        y = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x, y1, y
        v = c0 * x + c1 * u1 + c2 * u2 - d1 * v1 - d2 * v2      # a little low rumble under it
        u2, u1, v2, v1 = u1, x, v1, v
        if i % 190 == 0:
            gt = random.uniform(0.55, 1.0)
        g += (gt - g) * 0.02
        o[i] = (y + v * 0.35) * g
    for i in range(extra):
        k = i / extra
        o[i] = o[i] * k + o[n + i] * (1 - k)
    return o[:n]


def save_loop(path, out, peak):
    m = max(1e-9, max(abs(v) for v in out)); k = peak / m
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(b''.join(struct.pack('<h', int(max(-1.0, min(1.0, v * k)) * 32767)) for v in out))


def ratchet():
    # the pawl dropping behind a tooth of the first wheel: a hard little click, and the wheel taking the knock
    random.seed(101)
    o = buf(0.16)
    noise(o, 0.004, 0.7, 'bandpass', 4200, 1.2, attack=0.0003)
    tone(o, 2300, 0.016, 0.3, f2=1500, attack=0.0005, curve=6.0)
    tone(o, 760, 0.03, 0.2, f2=520, when=0.002, curve=6.0)
    tone(o, 3150, 0.09, 0.04, when=0.003, curve=5.0)
    room(o, mix=0.08, size=0.6)
    return o


def wheel_seat():
    # a brass wheel dropping onto its spindle: collar on steel, then the web ringing for a moment
    random.seed(102)
    o = buf(0.5)
    noise(o, 0.006, 0.55, 'bandpass', 3000, 1.3, attack=0.0004)
    tone(o, 420, 0.07, 0.3, f2=250, curve=5.0)
    noise(o, 0.03, 0.2, 'lowpass', 1200, when=0.004)
    for f, v in ((1870, 0.10), (3320, 0.06), (5210, 0.03)):
        tone(o, f, 0.28, v, when=0.004, curve=5.0)
    room(o, mix=0.12, size=0.8)
    return o


if __name__ == '__main__':
    # python synth_puzzle_sounds.py <folder> [names...]: every sound, or only the ones named.
    # The first eight share one stream of random numbers, so they come out as before only when all are made, in
    # this order; the two that follow seed themselves and can be made alone.
    dest = sys.argv[1]
    only = sys.argv[2:]
    if not only:
        for name, fn, peak in (('solve_clunk', clunk, 0.89), ('drawer_thunk', thunk, 0.8), ('catch_latch', latch, 0.7), ('pickup', pickup, 0.55), ('leaf_tick', leaf_tick, 0.5), ('whoosh', whoosh, 0.45),
                               ('ball_hit', ball_hit, 0.6)):
            save(dest + '/' + name + '.wav', fn(), peak)
            print(name, 'ok')
        save_loop(dest + '/ball_roll.wav', ball_roll(), 0.5)
        print('ball_roll', 'ok')
    for name, fn, peak in (('ratchet', ratchet, 0.6), ('wheel_seat', wheel_seat, 0.7)):
        if not only or name in only:
            save(dest + '/' + name + '.wav', fn(), peak)
            print(name, 'ok')
