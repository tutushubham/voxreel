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

`clay-kitchen` is 3D and doesn't use HyperFrames. Its characters and props are in `kit.js`, and each
shot is a few lines in `scenes.js`:

```bash
cd crew/looks/clay-kitchen
node shot.cjs s 1.5 4          # stills
node shot.cjs v 0 360 look.mp4 # film frames 0 to 360 at 60fps
```

A long reel films faster as four frame ranges side by side, joined with FFmpeg. three.js is under the MIT licence.

The fonts come from Fontsource under the SIL Open Font License. GSAP has its own free licence.
