# Where the ig- skills came from

The 13 `ig-` skills and `crew/templates/author-profile.md` come from
[instagram-agent-skill](https://github.com/Jakeschincariol/instagram-agent-skill) by Jake
Schincariol, MIT licence (see `INSTAGRAM-SKILLS-LICENSE`).

Changed here: each skill starts with a note that our rules win, and private files live in
`instagram/` instead of the home folder. The Python tools are unchanged. They run offline.

Two limits to remember:
- `hookscore.py` finds bad openings. It can't pick the best good one: its author measured 0.56, where 0.50 is a coin flip.
- `beats.py` assumes 165 words a minute and short reels. Use `crew/check_script.py` for our scripts.
