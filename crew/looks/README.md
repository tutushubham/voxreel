# Looks

Starting points, not templates. Every reel should change the colours, the main
character or the setting. Each folder is a 6 second HyperFrames example:

```bash
npx hyperframes@0.10.70 render crew/looks/paper-cut-out --fps 60 --output look.mp4
```

| Look | Fonts | Good for |
| --- | --- | --- |
| `paper-cut-out` | Bricolage Grotesque, Caveat | Stories with a character |
| `night-terminal` | Departure Mono, JetBrains Mono | Code and developer tools |
| `clay-kitchen` | Archivo | Teams, roles and systems, shown as a place |
| `loud-poster` | Anton, Archivo | Big numbers and strong opinions |

`paper-cut-out` and `clay-kitchen` also have a `look.js`, so they can film a whole reel from a
plan. See [film/README.md](../../film/README.md). `clay-kitchen` is 3D and doesn't use HyperFrames.
Its characters and props are in `kit.js`.

The fonts come from Fontsource under the SIL Open Font License. GSAP has its own free licence.
