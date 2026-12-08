# A player for the lid maze, used to test it without a mouse. Plain Python: no Unreal imports.
#
#   maze = load()                     the layout from blender/export/manifest.json
#   steer(px, py, vx, vy, maze)       where to tip the tray for this ball position and speed: (tx, ty), length <= 1,
#                                     in the tray's own plane (x and y as in the Blender scene)
#   simulate(maze)                    the same ball physics as BP_Maze, played by steer(); run this file to try it
#
# steer() keeps no memory: it looks at which ring the ball must pass next, picks the gap it can reach without
# crossing a spoke, rolls there at a walking pace, and tips inward once the ball is in front of the gap.
import json, math

MANIFEST = 'C:/Users/mina-/Downloads/Compressed/Room-Clone/blender/export/manifest.json'
GRAVITY = 9.81 * 5 / 7          # a solid ball rolling without slipping
TARGET_MAX = 0.1                # the tilt the hand asks for at full drag (radians)
HAND_K, HAND_C, SPRING_K, DAMPING = 240.0, 24.0, 70.0, 9.0
RESTITUTION = 0.34
STEP = 1 / 480


def load(path=MANIFEST):
    m = json.load(open(path))['maze']
    rings = {}
    for r, mid, half in m['arcs']:
        rings.setdefault(r, []).append(((mid - half) % 360, (mid + half) % 360))
    gaps = {}
    for r, spans in rings.items():
        spans.sort()
        gaps[r] = []
        for i, (a0, a1) in enumerate(spans):
            nxt = spans[(i + 1) % len(spans)][0]
            width = (nxt - a1) % 360
            gaps[r].append(((a1 + width / 2) % 360, width / 2))        # centre, half width
    m['gaps'] = gaps
    m['ring_radii'] = sorted(rings)
    m['spoke_list'] = [(math.degrees(math.atan2(y0, x0)) % 360, math.hypot(x0, y0), math.hypot(x1, y1)) for x0, y0, x1, y1 in m['spokes']]
    return m


def steer(px, py, vx, vy, maze, pace=0.09):
    rho = math.hypot(px, py)
    if rho < 1e-6:
        return 0.0, 0.0
    rx, ry = px / rho, py / rho
    tx, ty = -ry, rx                                    # anticlockwise
    vt = vx * tx + vy * ty
    vr = vx * rx + vy * ry
    inner = [r for r in maze['ring_radii'] if r < rho]
    if not inner:                                       # inside the last ring: make for the hole
        k = min(1.0, rho / 0.012)
        ax = -rx * k - vx * 4.0
        ay = -ry * k - vy * 4.0
    else:
        ring = inner[-1]
        th = math.degrees(math.atan2(py, px)) % 360
        spokes = [a for a, r0, r1 in maze['spoke_list'] if r0 < ring + 1e-3 and r1 > ring + 1e-3]
        best = None
        for centre, half in maze['gaps'][ring]:
            for d in (1, -1):
                arc = ((centre - th) * d) % 360
                if any(0 < ((s - th) * d) % 360 < arc for s in spokes):
                    continue
                if best is None or arc < best[0]:
                    best = (arc, d, half)
        arc, d, half = best
        margin = math.degrees((maze['ball_r'] + maze['post_r'] + 0.0025) / ring)
        if arc < half - margin or 360 - arc < half - margin:        # in front of the gap: go in
            along = max(-0.6, min(0.6, -vt * 8.0))
            ax = -rx + tx * along
            ay = -ry + ty * along
        else:
            want = d * min(pace, 2.5 * math.radians(arc) * rho)
            along = max(-1.0, min(1.0, (want - vt) * 14.0))
            inward = 0.3 + max(0.0, vr * 3.0)
            ax = tx * along - rx * inward
            ay = ty * along - ry * inward
    n = math.hypot(ax, ay)
    if n > 1.0:
        ax, ay = ax / n, ay / n
    return ax, ay


def collide(p, v, maze, hits):
    br = maze['ball_r']
    def bounce(nx, ny):
        vn = v[0] * nx + v[1] * ny
        if vn < 0:
            v[0] -= (1 + RESTITUTION) * vn * nx
            v[1] -= (1 + RESTITUTION) * vn * ny
            if vn < -0.035:
                hits[0] += 1
    rho = math.hypot(*p)
    lim = maze['outer_r'] - br
    if rho > lim:
        nx, ny = -p[0] / rho, -p[1] / rho
        p[0], p[1] = -nx * lim, -ny * lim
        bounce(nx, ny)
    reach = br + maze['wall_half']
    for r, mid, half in maze['arcs']:
        rho = math.hypot(*p)
        if abs(rho - r) < reach and rho > 1e-4:
            ang = math.degrees(math.atan2(p[1], p[0]))
            if abs((ang - mid + 180) % 360 - 180) < half:
                if rho > r:
                    nx, ny = p[0] / rho, p[1] / rho
                    p[0], p[1] = nx * (r + reach), ny * (r + reach)
                else:
                    nx, ny = -p[0] / rho, -p[1] / rho
                    p[0], p[1] = nx * (reach - r), ny * (reach - r)
                bounce(nx, ny)
    pr = br + maze['post_r']
    for qx, qy in maze['posts']:
        dx, dy = p[0] - qx, p[1] - qy
        dist = math.hypot(dx, dy)
        if 1e-5 < dist < pr:
            nx, ny = dx / dist, dy / dist
            p[0], p[1] = qx + nx * pr, qy + ny * pr
            bounce(nx, ny)
    for a, r0, r1 in maze['spoke_list']:
        ux, uy = math.cos(math.radians(a)), math.sin(math.radians(a))
        t = max(r0, min(r1, p[0] * ux + p[1] * uy))
        cx, cy = ux * t, uy * t
        dx, dy = p[0] - cx, p[1] - cy
        dist = math.hypot(dx, dy)
        if 1e-5 < dist < reach:
            nx, ny = dx / dist, dy / dist
            p[0], p[1] = cx + nx * reach, cy + ny * reach
            bounce(nx, ny)


def simulate(maze, seconds=120.0, think=1 / 30, start=None, log=None):
    """Returns (solved, time, wall hits). The player looks and decides `think` seconds apart."""
    p = list(start or maze['ball_start']); v = [0.0, 0.0]
    tilt = [0.0, 0.0]; tv = [0.0, 0.0]; target = [0.0, 0.0]
    hits = [0]
    t = 0.0; next_think = 0.0
    while t < seconds:
        if t >= next_think:
            ax, ay = steer(p[0], p[1], v[0], v[1], maze)
            target = [ax * TARGET_MAX, ay * TARGET_MAX]
            next_think += think
            if log is not None:
                log.append((round(t, 2), round(math.hypot(*p), 4), round(math.degrees(math.atan2(p[1], p[0])) % 360, 1)))
        for i in range(2):
            f = HAND_K * (target[i] - tilt[i]) - HAND_C * tv[i] - SPRING_K * tilt[i] - DAMPING * tv[i]
            tv[i] += f * STEP
            tilt[i] += tv[i] * STEP
        n = math.hypot(*tilt)
        if n > maze['max_tilt']:
            tilt = [tilt[0] / n * maze['max_tilt'], tilt[1] / n * maze['max_tilt']]
        v[0] += GRAVITY * math.sin(tilt[0]) * STEP
        v[1] += GRAVITY * math.sin(tilt[1]) * STEP
        sp = math.hypot(*v)
        if sp > 1e-9:
            dec = min(sp, (0.012 + 0.25 * sp) * STEP)
            v[0] *= (sp - dec) / sp; v[1] *= (sp - dec) / sp
        p[0] += v[0] * STEP; p[1] += v[1] * STEP
        collide(p, v, maze, hits)
        t += STEP
        if math.hypot(*p) < maze['hole_r'] - 0.003:
            return True, round(t, 2), hits[0]
    return False, round(t, 2), hits[0]


if __name__ == '__main__':
    mz = load()
    trace = []
    print('from the start:', simulate(mz, log=trace))
    last = None
    for row in trace[::15]:
        ring = sum(1 for r in mz['ring_radii'] if r < row[1])
        if ring != last:
            print('  t=%5.2f  inside %d rings  r=%.4f  angle=%5.1f' % (row[0], 5 - ring, row[1], row[2]))
            last = ring
    import random
    random.seed(3)
    ok = 0; worst = 0.0
    for _ in range(40):          # dropped anywhere in the outer channel, or between any two rings
        r = random.choice([0.1055, 0.089, 0.071, 0.053, 0.035])
        a = random.uniform(0, math.tau)
        s, tt, h = simulate(mz, start=[r * math.cos(a), r * math.sin(a)])
        ok += s; worst = max(worst, tt)
    print('from 40 random places: solved %d, slowest %.1f s' % (ok, worst))
