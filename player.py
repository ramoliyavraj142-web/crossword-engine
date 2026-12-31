"""Player agent: three personas solve puzzles/DATE.json. It never changes between rounds."""
import json
import re
import sys
from pathlib import Path

from llm import ask

PERSONAS = {  # name: (topic read in full, misses in a row before giving up)
    "sports_fan": ("sports", 3),
    "entertainment_fan": ("entertainment", 4),
    "current_affairs_fan": ("current_affairs", 6),
}


def reading(news, topic):
    return "\n\n".join(
        f"{a['title']}\n{a['text'][:4000]}" if a["topic"] == topic else f"HEADLINE: {a['title']}"
        for a in news)


def pattern(word, known):
    r, c = word["row"] - 1, word["col"] - 1
    down = word["direction"] == "down"
    return "".join(known.get((r + i, c) if down else (r, c + i), "_")
                   for i in range(len(word["answer"])))


def play(puzzle, news, persona):
    topic, limit = PERSONAS[persona]
    text = reading(news, topic)
    left = {w["id"]: w for w in puzzle["words"]}
    known, attempts, misses, solved = {}, [], 0, 0

    while left and misses < limit:
        board = "\n".join(f"{i}: {w['clue']} | {pattern(w, known)} ({len(w['answer'])} letters)"
                          for i, w in left.items())
        prompt = f"""You are a {persona.replace('_', ' ')} solving a news crossword.
Answer only from what you remember of today's news below. If you do not know, guess "".
Pick the ONE clue you are most confident about.
Return JSON: {{"word": "<id>", "guess": "<one word>"}}

TODAY'S NEWS
{text}

UNSOLVED CLUES
{board}"""
        reply = ask(prompt, as_json=True, temperature=0.2)
        reply = reply if isinstance(reply, dict) else {}
        word_id = reply.get("word") if reply.get("word") in left else next(iter(left))
        guess = re.sub(r"[^A-Z]", "", str(reply.get("guess") or "").upper())
        word = left.pop(word_id)
        attempts.append({"word": word_id, "guess": guess})
        if guess == word["answer"]:  # the game checks this, the player never sees answers
            solved, misses = solved + 1, 0
            r, c = word["row"] - 1, word["col"] - 1
            for i, ch in enumerate(guess):
                known[(r + i, c) if word["direction"] == "down" else (r, c + i)] = ch
        else:
            misses += 1

    return {"persona": persona, "attempts": attempts,
            "gave_up": misses >= limit, "words_solved": solved}


def play_all(date):
    path = Path(f"puzzles/{date}.json")
    puzzle = json.loads(path.read_text(encoding="utf-8"))
    news = json.loads(Path(f"data/{date}.json").read_text(encoding="utf-8"))
    puzzle["plays"] = []
    for persona in PERSONAS:
        result = play(puzzle, news, persona)
        puzzle["plays"].append(result)
        print(f"{persona}: {result['words_solved']}/8, gave up: {result['gave_up']}")
    path.write_text(json.dumps(puzzle, indent=2, ensure_ascii=False), encoding="utf-8")
    return puzzle


if __name__ == "__main__":
    play_all(sys.argv[1] if len(sys.argv) > 1 else "2026-12-26")
