# News crossword engine: key choices and results

## Choices
- **News:** RSS from The Hindu and Indian Express, grouped into sports, entertainment and current affairs.
- **Model:** Gemini Flash-Lite (free tier). The larger Flash model kept returning "high demand" errors.
- **Grid:** my own randomized search in Python. The LLM only proposes answers and clues, so grid rules are enforced by code.
- **Creator:** answers must appear in the source article and must not appear in the clue.
- **Player:** fixed. One guess per word, chooses its own order, sees letters only from correct answers. Full articles are capped at 4,000 characters.
- **Loop:** an LLM reads each persona's solves and misses and rewrites topic mix and guidance. Code sets a difficulty level (1-5) from the average score.

## What I rejected
- Letting the LLM draw the grid.
- Version 1 of the loop (LLM reflection only): it mostly made small wording changes. It is kept in `runs_v1/`.

## What the creator learned
Its final strategy moved to difficulty 1 (more direct clues, headline answers allowed), with guidance on helping readers outside their own topic.

## Did it improve?
Not reliably. First vs final creator on 31 Dec, a day not used for training (sports / entertainment / current affairs, out of 8):

| Trial | First | Final |
|---|---|---|
| 1 | 5 / 3 / 2 | 6 / 6 / 4 |
| 2 | 6 / 8 / 6 | 5 / 3 / 2 |
| 3 | 5 / 5 / 2 | 7 / 7 / 6 |

Average words outside the 5-6 target fell from 3.3 to 2.7, but the first creator hit the target 5 times out of 9 and the final one 4. Puzzle-to-puzzle variation was larger than any effect of the changes.

## Next steps
Learn from several puzzles per round instead of one, and check clue quality before publishing a puzzle.

## How the player differs from a real person
- It knows far more background than a typical fan and never forgets what it has just read.
- It reads every headline and article carefully.
- It does not enjoy, get bored, or reason about wordplay the way a person does.
- It cannot revisit a missed word after getting more crossing letters.
