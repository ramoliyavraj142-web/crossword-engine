# News crossword engine that learns

A creator agent builds a 9x9, 8-word news crossword. A player agent solves it as three personas.
The creator changes its strategy from their results.

## Run
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    echo "GEMINI_API_KEY=your_key" > .env
    echo "GEMINI_MODEL=gemini-flash-lite-latest" >> .env
    python fetch_news.py --date YYYY-MM-DD   # once per day; feeds keep only recent news
    python loop.py                           # all 5 rounds; dates are set in DAYS

`loop.py` resumes from `runs/`. Move that folder away to start fresh.

    python loop.py compare YYYY-MM-DD        # first vs final creator
    python loop.py final D1 D2 D3            # writes puzzles/final-1..3.json

## Files
- `creator.py`: LLM picks answers and clues; `grid.py` places them
- `player.py`: fixed personas; see clues, lengths and letters from correct guesses
- `loop.py`: scoring, reflection, difficulty control, log
- `runs_v1/`: first version of the loop, kept for comparison
