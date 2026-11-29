# SUBJECT 47 — "Earth's Envoy" (Season 1)

A giant alien ship appears behind the Moon with one message: *"This planet will be cleansed."*
Naza, candidate number 47, and two other envoys (Kira, linguist; Bram, pilot) are sent by the
NOVA Space Agency aboard an Orbitex rocket to negotiate for Earth.

NOVA Space Agency and Orbitex are fictional organizations.

## Episodes
| Part | Title | Script | Video |
|---|---|---|---|
| 1 | The Signal | `part1_script_en.md` | `video/subject47_part1.mp4` |
| 2 | The Launch | `part2_script_en.md` | `video/subject47_part2.mp4` |
| 3 | Inside the Monolith | `part3_script_en.md` | `video/subject47_part3.mp4` |
| 4 | The Negotiation | `part4_script_en.md` | `video/subject47_part4.mp4` |
| 5 | The Decision | `part5_script_en.md` | `video/subject47_part5.mp4` |

Full season in one file: `video/subject47_season1_full.mp4`.

## Voice cast (ElevenLabs text-to-speech, model Multilingual v2)
| Character | Voice |
|---|---|
| Naza | Egi Permana - Clean (cleaned clone) |
| Narrator | Titan |
| Kira | Laura |
| Bram | Harry |
| Newscaster | Sarah |
| Agent | Adam |
| Director | Bill |
| Mom | Matilda |
| Flight Control | Daniel |
| The Archivist (alien) | The Curator |
| The Weigher (alien leader) | Blue |

Each line is its own file in `partN_audio/`, numbered to match the script, loudness-matched to about -16 LUFS.
`partN_full_preview.mp3` is all lines of a part joined together.

## Animatic videos
Vertical 1080x1920, 30 fps. Naza uses the original HQ expression renders in `assets/naza/`.
Other characters, the aliens and the scene backgrounds are drawn procedurally by `tools/art.py`.
Ambient music and sound effects are synthesized locally with ffmpeg.

Re-render a part (needs Python 3 with Pillow and numpy, and ffmpeg):

```
cd tools
python3 render.py 1          # full quality
python3 render.py 1 --fast   # quick preview
```

The renderer reads the script, so editing a script line (or replacing a line's mp3) and re-running updates the video.
Expression codes in the script (for example `— 05_smirk`) pick which Naza render is shown.
