"""Creator agent: one day's news -> puzzles/DATE.json"""
import json
import random
import re
import sys
from pathlib import Path

from grid import build
from llm import ask

# The improvement loop will rewrite this file. These are only the starting values.
STRATEGY = Path("strategy.json")
# difficulty 1-5: how many answers may be visible in any headline, and how direct clues are
LEVELS = {1: (8, "very direct"), 2: (5, "direct"), 3: (3, "needs one detail from inside the article"),
          4: (2, "indirect, about a detail deep in the article"), 5: (1, "oblique wordplay on a deep detail")}
DEFAULT = {
    "difficulty": 2,
    "topic_mix": {"sports": 3, "entertainment": 3, "current_affairs": 2},
    "clue_guidance": "Clear, fun clue of at most 14 words. Medium difficulty.",
    "answer_guidance": "Names and terms that are central to the story.",
}


def load_strategy():
    if not STRATEGY.exists():
        STRATEGY.write_text(json.dumps(DEFAULT, indent=2))
    return json.loads(STRATEGY.read_text())


def candidates(date, strategy):
    news = json.loads(Path(f"data/{date}.json").read_text(encoding="utf-8"))
    articles = []
    for topic in DEFAULT["topic_mix"]:
        articles += [a for a in news if a["topic"] == topic][:10]
    listing = "\n\n".join(f"[{i}] ({a['topic']}) {a['title']}\n{a['text'][:900]}"
                          for i, a in enumerate(articles))
    prompt = f"""You write a news crossword for {date}.
From the articles below, propose 45 candidate answers, spread evenly over the three topics.
Rules:
- answer: one word of 3-9 letters A-Z that appears in that article. Mix short and long.
- {strategy['answer_guidance']}
- clue style: {LEVELS[strategy['difficulty']][1]}. Proofread spelling.
- clue: {strategy['clue_guidance']} Use only facts from the article. Never include the answer.
Return a JSON list of {{"answer": str, "clue": str, "article": int}}.

{listing}"""
    out, seen = [], set()
    for item in ask(prompt, as_json=True):
        try:
            answer, clue, i = item["answer"].strip().upper(), item["clue"].strip(), int(item["article"])
            a = articles[i] if i >= 0 else None
        except (KeyError, IndexError, ValueError, TypeError, AttributeError):
            continue
        if not a or answer in seen or not re.fullmatch(r"[A-Z]{3,9}", answer):
            continue
        in_article = re.search(rf"\b{answer}\b", f"{a['title']} {a['text']}", re.I)
        if not in_article or answer.lower() in clue.lower():
            continue
        seen.add(answer)
        headline = any(re.search(rf"\b{answer}\b", n["title"], re.I) for n in news)
        out.append({"headline": headline, "answer": answer, "clue": clue, "topic": a["topic"],
                    "source": {"title": a["title"], "url": a["url"], "published_date": date}})
    return out


def create(date, puzzle_id):
    strategy = load_strategy()
    for _ in range(3):
        cands = candidates(date, strategy)
        print(f"{len(cands)} usable candidates")
        visible = [c for c in cands if c["headline"]]
        limit = LEVELS[strategy["difficulty"]][0]
        pool = [c for c in cands if not c["headline"]] + random.sample(visible, min(limit, len(visible)))
        result = build(pool, strategy["topic_mix"])
        if result:
            break
    else:
        raise SystemExit("Could not fit 8 words. Run again.")
    rows, words = result
    keys = ("id", "direction", "row", "col", "answer", "clue", "topic", "source")
    puzzle = {"puzzle_id": puzzle_id, "news_date": date, "grid": rows,
              "words": [{k: w[k] for k in keys} for w in words], "plays": []}
    Path("puzzles").mkdir(exist_ok=True)
    Path(f"puzzles/{date}.json").write_text(json.dumps(puzzle, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n".join(rows))
    for w in words:
        print(f"{w['id']:>3} [{w['topic']}] {w['clue']}  ({w['answer']})")
    return puzzle


if __name__ == "__main__":
    create(sys.argv[1] if len(sys.argv) > 1 else "2026-12-26", "draft")
