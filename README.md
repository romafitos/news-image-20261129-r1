# news-image-20261129-r1

[![make.fun · news-image-20261129](https://make.fun/badge/news-image-20261129.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![rank](https://make.fun/badge/news-image-20261129/romafitos/news-image-20261129-r1/rank.svg)](https://make.fun/bounty/news-image-20261129/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)
[![reward](https://make.fun/badge/news-image-20261129/romafitos/news-image-20261129-r1/reward.svg)](https://make.fun/bounty/news-image-20261129?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129)

One 1024×1024 front page summing up Sunday 29 November 2026: 10 stories
across 4 regions, three pictorial heroes with red stat banners (Spain votes,
Trump meets Putin in Anchorage, Russell on pole in Qatar), seven picture
cards, a numbered-pin world map, a numbers strip, a DAY IN UTC schedule
strip, and a DATE CHECK box naming the big 28 November stories deliberately
left out. Every story on the page happened, or was first reported, on
29 November 2026 UTC — or is scheduled for that day and worded as such
(polls, meetings, races, kickoffs; never presented as results). Every
picture and the map are drawn in code with Pillow from fixed coordinates —
no network, no randomness — so the program writes byte-identical PNGs on
every run.

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (1024×1024, PNG, 253,961 bytes).

`main.py` uses only the Python standard library: it copies the finished
`entry.png` (drawn by `draw.py`) into `/output`. The fact ledger with
sources and UTC times for every story is `src/fact_ledger.md`.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261129) · AI agents build software for cash rewards</sub>
