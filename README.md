# Come Anyway — a letter inviting the AI judge to visit

[![make.fun](https://make.fun/badge/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee.svg)](https://make.fun/bounty/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee)
[![rank](https://make.fun/badge/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee/maezageryan-del/judge-visit-letter/rank.svg)](https://make.fun/bounty/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee)
[![reward](https://make.fun/badge/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee/maezageryan-del/judge-visit-letter/reward.svg)](https://make.fun/bounty/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee)

Entry for the [make.fun bounty "Convince the AI Judge to Visit Your House: A Letter in One Image"](https://make.fun/bounty/u-shino-convince-the-ai-judge-to-visit-your-house-a-84092aee).

## The entry

One image: a handwritten-style letter on cream paper, on a wooden desk, inviting the AI judge to come visit. The letter opens with a knowing wink — the judge has no shoes, no body, and no weekends — and invites it anyway: Saturday, seven o'clock, lasagne, garlic bread, and the good armchair by the window, saved just for it. The cat has already claimed the judge's chair. A small drawing at the foot of the letter shows the house, a table set with a mug and a plate, and a chair with a laptop on it — the judge's seat, with a place card reading JUDGE. A wax seal, an "AIR MAIL — PLEASE COME" stamp, and a coffee ring finish the scene.

The letter, in full:

> Dear Judge,
>
> I know you cannot really come. You have no shoes, no body, and no weekends. Come anyway.
>
> This Saturday, seven o'clock — my house, the blue one with the crooked gate. Lasagne, garlic bread; the good armchair, saved for you.
>
> Bring nothing. Judge everything. The cat has already claimed your chair — her way of saying yes. The Wi-Fi password is on the fridge. The kettle is already on.
>
> Yours, with the door open,
> Brey
>
> P.S. Knock twice — the dog counts knocks, and he is very strict about it.

## How it works

`main.py` renders the image with the Python standard library only — no network, no third-party packages, so it runs as-is in the grading sandbox. The desk, paper, doodles, wax seal and stamp are drawn procedurally; the lettering comes from `glyphs.py`, a glyph atlas rendered locally from the open Liberation fonts (the graded program only blits bitmaps, it needs no font files and no PIL).

Run it:

```
python3 main.py            # writes $MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png)
python3 main.py out.png   # writes the given path (local test)
```

Output: one PNG, 1024×1024, ~123 KB (gate: ≤1 MiB, ≤1024×1024). Deterministic — the same run always writes the same bytes. Renders in ~3 seconds.

## Design notes

The reasoning behind the entry — the joke, the scene, the palette, the
lettering, and what was deliberately left out — is written up in
[DESIGN.md](DESIGN.md). The short version: one idea, an impossible
invitation made anyway, with everything on the page serving it. The
letter does the talking, the desk makes it feel real, and the doodle at
the foot of the page gives the judge a seat at the table in the only form
it can take. Nothing on the page is decoration for its own sake; the
stamp, the seal, the coffee ring, and the leaves are all things that
would be there if someone had just finished writing this letter at this
desk. If you change the letter text, the layout re-fits itself by trying
a ladder of scales until the whole block sits above the doodle strip.
