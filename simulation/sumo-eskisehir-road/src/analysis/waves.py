"""
SHOCK WAVE / CONGESTION EVENT DETECTION (offline, SRS FR-10, FR-11)

Input: time–space speed grid (per direction: time step × segment or cell, km/h).
Method:
  1) Cells below `speed_threshold` are marked "congested".
  2) Touching congested cells (neighbours in time or space, diagonals included) form one EVENT.
  3) Events shorter than `min_duration` seconds are noise and dropped.
  4) For each event: start, duration, covered segments, minimum speed, AMPLITUDE (free speed just before /
     around the event − minimum speed) and PROPAGATION: if the head (most downstream cell) moves upstream over
     time it is a "backward_wave" (stop-and-go wave); if the tail grows upstream it is a "growing_queue";
     otherwise "stationary" (bottleneck queue).

This definition and its thresholds are our choice (open issue D-13 in the SRS); set in defaults.json -> measurement.
"""


def find_events(grid, times, starts_km, speed_threshold=50, min_duration=30, free_speed=82):
    """grid[i][j]: speed (km/h) of unit j at times[i], or None (no vehicle = free).
    Units are ordered in the direction of travel (larger j = downstream). Returns a list of event dicts."""
    nt = len(grid)
    ns = len(grid[0]) if nt else 0
    dt = (times[1] - times[0]) if nt > 1 else 10
    jam = [[grid[i][j] is not None and grid[i][j] < speed_threshold for j in range(ns)] for i in range(nt)]
    label = [[-1] * ns for _ in range(nt)]
    groups = []
    for i0 in range(nt):
        for j0 in range(ns):
            if not jam[i0][j0] or label[i0][j0] >= 0:
                continue
            no = len(groups)
            stack, cells = [(i0, j0)], []
            label[i0][j0] = no
            while stack:
                i, j = stack.pop()
                cells.append((i, j))
                for di in (-1, 0, 1):
                    for dj in (-1, 0, 1):
                        a, b = i + di, j + dj
                        if 0 <= a < nt and 0 <= b < ns and jam[a][b] and label[a][b] < 0:
                            label[a][b] = no
                            stack.append((a, b))
            groups.append(cells)

    out = []
    for cells in groups:
        ti = sorted({i for i, _ in cells})
        duration = (ti[-1] - ti[0] + 1) * dt
        if duration < min_duration:
            continue
        sj = sorted({j for _, j in cells})
        vmin = min(grid[i][j] for i, j in cells)
        head, tail = {}, {}
        for i, j in cells:
            head[i] = max(head.get(i, -1), j)
            tail[i] = min(tail.get(i, ns), j)
        first, last = ti[0], ti[-1]
        head_shift = head[last] - head[first]            # negative = head moved upstream
        tail_shift = tail[last] - tail[first]
        if head_shift < 0:
            kind = "backward_wave"
        elif len(sj) >= 2 and tail_shift < 0:
            kind = "growing_queue"
        else:
            kind = "stationary"
        before = [grid[first - 1][j] for j in sj if first > 0 and grid[first - 1][j] is not None]
        ref = max(before) if before else free_speed
        km = [starts_km[j] for j in sj]
        speed = None
        if kind == "backward_wave" and last > first:
            d_km = starts_km[head[first]] - starts_km[head[last]]
            speed = round(d_km / ((times[last] - times[first]) / 3600), 1)
        out.append({
            "start_s": times[first], "end_s": times[last], "duration_s": duration,
            "first_unit": sj[0], "last_unit": sj[-1], "start_km": min(km), "end_km": max(km),
            "n_units": len(sj), "min_speed_kmh": round(vmin, 1),
            "amplitude_kmh": round(max(0.0, ref - vmin), 1), "kind": kind,
            "backward_speed_kmh": speed,
        })
    return sorted(out, key=lambda o: o["start_s"])
