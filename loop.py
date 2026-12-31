"""Self-improvement loop.
  python loop.py                      5 training rounds
  python loop.py compare 2026-12-31   first vs final creator on a day not trained on
  python loop.py final D1 D2 D3       final creator makes the 3 puzzles to submit
Finished steps are saved in runs/, so re-running continues where it stopped."""
import json
import re
import sys
import time
from pathlib import Path

import creator
import player
from llm import ask

DAYS = ["2026-12-26", "2026-12-27", "2026-12-28", "2026-12-29", "2026-12-30"]
TOPICS = list(creator.DEFAULT["topic_mix"])


def paced(*args, **kwargs):
    time.sleep(5)  # stay under the per-minute limit
    return ask(*args, **kwargs)


creator.ask = player.ask = paced


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def make_and_play(date, puzzle_id, strategy, out):
    """Create a puzzle with this strategy and have all personas play it."""
    if Path(out).exists():
        puzzle = read(out)
    else:
        write(creator.STRATEGY, strategy)
        puzzle = creator.create(date, puzzle_id)
        write(out, puzzle)
    news = read(f"data/{date}.json")
    done = {p["persona"] for p in puzzle["plays"]}
    for name in player.PERSONAS:
        if name not in done:
            puzzle["plays"].append(player.play(puzzle, news, name))
            write(out, puzzle)
        score = next(p for p in puzzle["plays"] if p["persona"] == name)["words_solved"]
        print(f"  {name}: {score}/8")
    return puzzle


def scores(puzzle):
    return {p["persona"]: p["words_solved"] for p in puzzle["plays"]}


def distance(puzzle):
    """Total words outside the 5-6 target, over all personas. 0 is perfect."""
    return sum(max(5 - s, 0, s - 6) for s in scores(puzzle).values())


def reflect(puzzle, strategy, history):
    words = {w["id"]: w for w in puzzle["words"]}
    report = []
    for p in puzzle["plays"]:
        lines = [f"{p['persona']}: {p['words_solved']}/8, gave up: {p['gave_up']}"]
        for a in p["attempts"]:
            w = words[a["word"]]
            result = "solved" if a["guess"] == w["answer"] else f"missed (guessed '{a['guess']}')"
            lines.append(f"  [{w['topic']}] {w['answer']}: {w['clue']} -> {result}")
        report.append("\n".join(lines))
    prompt = f"""You improve a news crossword creator. Target: EVERY persona solves 5 or 6 of 8.
Each persona reads full articles only on its own topic and headlines for the rest.
They give up after consecutive misses: sports 3, entertainment 4, current affairs 6.
Puzzles should also be fun: lively clues, recognisable answers.

Past rounds: {json.dumps(history)}
Current strategy: {json.dumps(strategy)}
This round:
{chr(10).join(report)}

Next round uses different news, so write general rules, never specific answers or stories.
If all scores are on target, change little. Clues must stay at most 14 words.
Return JSON: {{"diagnosis": str, "change": str, "topic_mix": {{"sports": int, "entertainment": int,
"current_affairs": int}}, "clue_guidance": str, "answer_guidance": str}}. topic_mix sums to 8."""
    r = paced(prompt, as_json=True, temperature=0.4)
    new = dict(strategy)
    mix = r.get("topic_mix") or {}
    if all(isinstance(mix.get(t), int) and 1 <= mix[t] <= 6 for t in TOPICS) and sum(mix[t] for t in TOPICS) == 8:
        new["topic_mix"] = {t: mix[t] for t in TOPICS}
    for key in ("clue_guidance", "answer_guidance"):
        if r.get(key):
            new[key] = str(r[key])
    # difficulty is set by code from the scores, so it cannot be talked out of changing
    avg = sum(scores(puzzle).values()) / len(puzzle["plays"])
    step = 2 if avg >= 7.5 else 1 if avg > 6 else -1 if avg < 5 else 0
    new["difficulty"] = min(5, max(1, strategy["difficulty"] + step))
    change = f"Difficulty {strategy['difficulty']} -> {new['difficulty']} (average {avg:.1f}/8). {r.get('change', '')}"
    return {"diagnosis": r.get("diagnosis", ""), "change": change, "strategy": new}


def write_log(log):
    write("improvement_log.json", log)
    md = ["# Improvement log", ""]
    for e in log:
        md += [f"## Round {e['round']} ({e['news_date']})",
               "Solved: " + ", ".join(f"{k} {v}/8" for k, v in e["scores"].items()),
               f"Words off target: {e['off_target']}",
               f"Diagnosis: {e['diagnosis']}", f"Change: {e['change']}",
               f"Next strategy: `{json.dumps(e['next_strategy'])}`", ""]
    Path("improvement_log.md").write_text("\n".join(md), encoding="utf-8")


def train():
    strategy, log, history = creator.DEFAULT, [], []
    for n, date in enumerate(DAYS, 1):
        print(f"\nROUND {n} ({date})")
        puzzle = make_and_play(date, f"round-{n}", strategy, f"runs/round{n}.json")
        saved = Path(f"runs/round{n}_reflection.json")
        if saved.exists():
            r = read(saved)
        else:
            r = reflect(puzzle, strategy, history)
            write(saved, r)
        log.append({"round": n, "news_date": date, "scores": scores(puzzle),
                    "off_target": distance(puzzle), "diagnosis": r["diagnosis"],
                    "change": re.sub(r"(?<!^)Difficulty \d -> \d \(average [\d.]+/8\)\. ?", "", r["change"]), "strategy_used": strategy,
                    "next_strategy": r["strategy"]})
        history.append({"round": n, "topic_mix": strategy["topic_mix"],
                        "scores": scores(puzzle), "change": r["change"]})
        strategy = r["strategy"]
        write_log(log)
        print(f"Change: {r['change']}")
    write("final_strategy.json", strategy)


def compare(date):
    for label, strategy in (("first", creator.DEFAULT), ("final", read("final_strategy.json"))):
        print(f"\n{label.upper()} creator on {date}")
        puzzle = make_and_play(date, label, strategy, f"runs/compare_{label}_{date}.json")
        print(f"Words off target: {distance(puzzle)}")


def final(dates):
    strategy = read("final_strategy.json")
    for n, date in enumerate(dates, 1):
        print(f"\nFINAL {n} ({date})")
        make_and_play(date, f"final-{n}", strategy, f"puzzles/final-{n}.json")


if __name__ == "__main__":
    mode, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("train", [])
    if mode == "compare":
        compare(args[0])
    elif mode == "final":
        final(args)
    else:
        train()
