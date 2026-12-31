"""Fit 8 connected words into a 9x9 grid."""
import random

SIZE, COUNT = 9, 8


def crossings(cells, word, r, c, d):
    """Number of letters shared if the word fits here, else None."""
    dr, dc = (0, 1) if d == "across" else (1, 0)
    end_r, end_c = r + dr * (len(word) - 1), c + dc * (len(word) - 1)
    if not (0 <= r and 0 <= c and end_r < SIZE and end_c < SIZE):
        return None
    if (r - dr, c - dc) in cells or (end_r + dr, end_c + dc) in cells:
        return None
    shared = 0
    for i, ch in enumerate(word):
        p = (r + dr * i, c + dc * i)
        if p in cells:
            letter, dirs = cells[p]
            if letter != ch or d in dirs:
                return None
            shared += 1
        elif (p[0] + dc, p[1] + dr) in cells or (p[0] - dc, p[1] - dr) in cells:
            return None
    return shared


def attempt(cands):
    cells, placed = {}, []
    for cand in cands:
        word = cand["answer"]
        if any(word in p["answer"] or p["answer"] in word for p in placed):
            continue
        spots = []
        for d in ("across", "down"):
            for r in range(SIZE):
                for c in range(SIZE):
                    n = crossings(cells, word, r, c, d)
                    if n is not None and (n or not placed):
                        spots.append((n + random.random(), r, c, d))
        if not spots:
            continue
        _, r, c, d = max(spots)
        for i, ch in enumerate(word):
            p = (r, c + i) if d == "across" else (r + i, c)
            dirs = cells[p][1] if p in cells else set()
            cells[p] = (ch, dirs | {d})
        placed.append({**cand, "row": r + 1, "col": c + 1, "direction": d})
        if len(placed) == COUNT:
            break
    return cells, placed


def build(cands, mix, tries=3000):
    """mix = wanted words per topic. Returns (grid rows, words) or None."""
    best, best_score = None, None
    for _ in range(tries):
        cells, placed = attempt(random.sample(cands, len(cands)))
        if len(placed) < COUNT:
            continue
        off = sum(abs(sum(w["topic"] == t for w in placed) - n) for t, n in mix.items())
        score = (-off, sum(len(d) == 2 for _, d in cells.values()))
        if best_score is None or score > best_score:
            best, best_score = (cells, placed), score
    if not best:
        return None
    cells, placed = best
    rows = ["".join(cells.get((r, c), ("#",))[0] for c in range(SIZE)) for r in range(SIZE)]
    starts = sorted({(w["row"], w["col"]) for w in placed})
    for w in placed:
        w["id"] = f"{starts.index((w['row'], w['col'])) + 1}{w['direction'][0].upper()}"
    return rows, sorted(placed, key=lambda w: (int(w["id"][:-1]), w["id"]))
