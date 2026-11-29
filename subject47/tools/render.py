"""Render a vertical animatic for one part of Subject 47: "Earth's Envoy".

usage: python3 render.py <part_number> [--fast]
Reads ../partN_script_en.md and ../partN_audio/*.mp3, writes ../video/subject47_partN.mp4
"""
import json
import os
import re
import subprocess
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFilter, ImageFont

import art

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf"
if not os.path.exists(FONT_I):
    FONT_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"

TITLES = {1: "THE SIGNAL", 2: "THE LAUNCH", 3: "INSIDE THE MONOLITH", 4: "THE NEGOTIATION", 5: "THE DECISION"}
SCENE_BG = {
    1: ["space", "room_night", "door", "facility", "briefing", "briefing"],
    2: ["training", "room_night", "facility", "launchpad", "orbit", "capsule_cube"],
    3: ["cube_close", "alien_hall", "colors", "colors", "archive", "archive"],
    4: ["throne", "throne", "alien_hall", "throne", "throne"],
    5: ["throne", "throne", "ocean", "apartment", "window_glow"],
}
BG_TINT = dict(space=(20, 40, 90), cube_close=(90, 10, 10), room_night=(20, 30, 70), door=(90, 60, 30),
               facility=(20, 70, 80), briefing=(30, 40, 80), training=(50, 55, 65), launchpad=(120, 70, 40),
               capsule=(40, 50, 70), capsule_cube=(90, 15, 20), orbit=(20, 50, 110), alien_hall=(80, 10, 15),
               colors=(60, 30, 110), archive=(20, 40, 90), throne=(50, 30, 110), ocean=(120, 80, 60),
               stage=(40, 40, 80), apartment=(100, 60, 30), window_glow=(80, 20, 90), black=(20, 20, 20))
NAME_COLOR = dict(NAZA=(255, 210, 90), KIRA=(90, 220, 220), BRAM=(170, 200, 110), AGENT=(120, 160, 255),
                  DIRECTOR=(210, 210, 220), MOM=(255, 160, 170), FLIGHT=(140, 190, 255), NEWSCASTER=(255, 120, 120),
                  ARCHIVIST=(140, 200, 255), WEIGHER=(190, 150, 255))
DISPLAY = dict(FLIGHT="FLIGHT CONTROL", ARCHIVIST="THE ARCHIVIST", WEIGHER="THE WEIGHER")
EXPR_DIR = os.path.join(ROOT, "assets", "naza", "ekspresi")
EXPR = {f.split("_", 1)[0]: os.path.join(EXPR_DIR, f) for f in os.listdir(EXPR_DIR)}


# ---------------------------------------------------------------- parsing
def parse(part):
    path = os.path.join(ROOT, f"part{part}_script_en.md")
    events, scene, last_expr = [], -1, "01"
    for raw in open(path, encoding="utf-8"):
        line = raw.strip()
        if line.startswith("### SCENE"):
            scene += 1
            last_expr = "01"
            continue
        if scene < 0:
            continue
        m = re.match(r"\*\*\[(\d+)\] (\w+)(?: \w+)?:\*\* (.+?)(?: — (\d\d)_\S+.*)?$", line)
        if m:
            n, who, text, code = m.groups()
            if code:
                last_expr = code
            events.append(dict(kind="line", n=n, who=who, text=text.strip(), scene=scene, expr=last_expr))
            continue
        if line.startswith("Visual:"):
            c = re.search(r"\b(\d\d)_[a-z]+", line)
            if c:
                last_expr = c.group(1)
                events.append(dict(kind="react", expr=last_expr, scene=scene))
            continue
        if line.startswith("SFX:"):
            events.append(dict(kind="sfx", text=line[4:].lower(), scene=scene))
            continue
        if line.startswith("ON-SCREEN TEXT:"):
            events.append(dict(kind="end", text=line.split(":", 1)[1].strip(), scene=scene))
    return events


def mood_for(who, text):
    t = text.lower()
    if who == "KIRA":
        if any(k in t for k in ("we did it", "finally", "oh wow", "i got it")):
            return "happy"
        if any(k in t for k in ("oh no", "did it just", "next one", "no!")):
            return "shock"
        return "worried"
    if who == "BRAM":
        if "wrong about you" in t:
            return "neutral"
        if any(k in t for k in ("mercy", "destroyed", "trap", "how does it", "not a ship")):
            return "angry" if "not a ship" not in t and "how does" not in t else "shock"
        return "angry" if "!" in t else "neutral"
    if who == "MOM":
        return "happy" if "came home" in t else "sad"
    if who == "AGENT":
        return "neutral"
    return "neutral"


# ---------------------------------------------------------------- drawing
def rounded(img, r):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, img.width - 1, img.height - 1], r, fill=255)
    out = img.convert("RGBA")
    out.putalpha(m)
    return out


def panel_frame(bg, panel_img, accent=(255, 255, 255)):
    base = bg.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.55))
    P = 960
    p = rounded(panel_img.convert("RGB").resize((P, P), Image.LANCZOS), 36)
    x, y = (W - P) // 2, 250
    base = art.glow(base, (W // 2, y + P // 2), 520, accent, 0.18)
    d = ImageDraw.Draw(base)
    d.rounded_rectangle([x - 6, y - 6, x + P + 6, y + P + 6], 42, outline=(235, 235, 240), width=5)
    base.paste(p, (x, y), p)
    return base


def wrap(text, font, maxw, draw):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        t = (cur + " " + w_).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def text_layer(who, text, part, narrator=False, countdown=False):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    hdr = ImageFont.truetype(FONT_B, 30)
    d.text((W // 2, 120), f"SUBJECT 47  ·  PART {part}", font=hdr, fill=(255, 255, 255, 150), anchor="mm")
    if countdown:
        f = ImageFont.truetype(FONT_B, 92)
        lines = wrap(text.upper(), f, 940, d)
        y = H // 2 - len(lines) * 55
        for ln in lines:
            d.text((W // 2, y), ln, font=f, fill=(230, 40, 40, 255), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, 255))
            y += 110
        return lay
    if narrator:
        f = ImageFont.truetype(FONT_I, 54)
        lines = wrap(text, f, 920, d)
        top = 1480 - len(lines) * 36
        band = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(band).rectangle([0, top - 60, W, top + len(lines) * 72 + 50], fill=(0, 0, 0, 140))
        lay = Image.alpha_composite(band.filter(ImageFilter.GaussianBlur(30)), lay)
        d = ImageDraw.Draw(lay)
        y = top
        for ln in lines:
            d.text((W // 2, y), ln, font=f, fill=(255, 236, 190, 255), anchor="ma", stroke_width=3, stroke_fill=(0, 0, 0, 255))
            y += 72
        return lay
    nf = ImageFont.truetype(FONT_B, 40)
    name = DISPLAY.get(who, who)
    col = NAME_COLOR.get(who, (230, 230, 230))
    tw = d.textlength(name, font=nf)
    d.rounded_rectangle([W // 2 - tw / 2 - 26, 1262, W // 2 + tw / 2 + 26, 1322], 14, fill=col + (235,))
    d.text((W // 2, 1292), name, font=nf, fill=(10, 10, 14, 255), anchor="mm")
    size = 58 if len(text) < 90 else 50 if len(text) < 170 else 44
    f = ImageFont.truetype(FONT_B, size)
    y = 1360
    for ln in wrap(text, f, 960, d)[:8]:
        d.text((W // 2, y), ln, font=f, fill=(255, 255, 255, 255), anchor="ma", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        y += int(size * 1.28)
    return lay


def title_card(part):
    bg = art.scene("space", seed=part).point(lambda v: int(v * 0.45))
    d = ImageDraw.Draw(bg)
    d.text((W // 2, 760), "SUBJECT 47", font=ImageFont.truetype(FONT_B, 130), fill=(235, 40, 40), anchor="mm",
           stroke_width=4, stroke_fill=(0, 0, 0))
    d.text((W // 2, 900), "EARTH'S ENVOY", font=ImageFont.truetype(FONT_B, 64), fill=(240, 240, 245), anchor="mm")
    d.line([(300, 990), (780, 990)], fill=(235, 40, 40), width=4)
    d.text((W // 2, 1070), f"PART {part}", font=ImageFont.truetype(FONT_R, 50), fill=(200, 200, 210), anchor="mm")
    d.text((W // 2, 1150), TITLES[part], font=ImageFont.truetype(FONT_B, 60), fill=(255, 210, 90), anchor="mm")
    return bg


def end_card(text):
    bg = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(bg)
    parts = [p.strip() for p in text.split("—")]
    d.text((W // 2, 880), parts[0], font=ImageFont.truetype(FONT_B, 110), fill=(235, 40, 40), anchor="mm")
    if len(parts) > 1:
        d.text((W // 2, 1020), parts[1], font=ImageFont.truetype(FONT_B, 56), fill=(230, 230, 235), anchor="mm")
    return bg


# ---------------------------------------------------------------- ffmpeg
def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stderr[-2000:])
        raise SystemExit(f"ffmpeg failed: {' '.join(cmd[:6])}")


def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(out)


def segment(out, base_png, dur, text_png=None, audio=None, lead=0.15, zoom=0.05, fast=False):
    frames = max(2, int(round(dur * FPS)))
    sc = 1.0 if fast else 1.5
    zw, zh = int(W * sc), int(H * sc)
    vf = (f"[0:v]scale={zw}:{zh},zoompan=z='1+{zoom}*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
          f":d={frames}:s={W}x{H}:fps={FPS}[bg]")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", base_png]
    if text_png:
        cmd += ["-loop", "1", "-i", text_png]
        vf += ";[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[v]"
    else:
        vf += ";[bg]format=yuv420p[v]"
    if audio:
        cmd += ["-i", audio]
        ai = 2 if text_png else 1
        vf += f";[{ai}:a]adelay={int(lead*1000)}:all=1,aresample=48000,aformat=channel_layouts=stereo,apad[a]"
    else:
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        ai = 2 if text_png else 1
        vf += f";[{ai}:a]anull[a]"
    cmd += ["-filter_complex", vf, "-map", "[v]", "-map", "[a]", "-t", f"{frames / FPS:.3f}",
            "-c:v", "libx264", "-preset", "veryfast" if not fast else "ultrafast", "-crf", "20", "-r", str(FPS),
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out]
    run(cmd)
    return frames / FPS


# ---------------------------------------------------------------- sound design
SFX_DIR = None


def make_sfx(tmp):
    lib = {
        "boom": "sine=f=45:d=3,afade=t=out:st=0.2:d=2.8,volume=2.5",
        "knock": "sine=f=110:d=0.12,afade=t=out:st=0:d=0.12,volume=3,apad=pad_dur=0.25,aloop=loop=2:size=17640",
        "radio": "anoisesrc=c=white:d=2.5:a=0.25,bandpass=f=1800:w=900,tremolo=f=11:d=0.8,afade=t=out:st=1.8:d=0.7",
        "slam": "anoisesrc=c=brown:d=0.5:a=0.9,lowpass=f=400,afade=t=out:st=0.02:d=0.45,volume=3",
        "rumble": "anoisesrc=c=brown:d=7:a=0.8,lowpass=f=160,afade=t=in:d=0.6,afade=t=out:st=4.5:d=2.5,volume=3",
        "beep": "sine=f=1200:d=0.15,apad=pad_dur=0.12,aloop=loop=2:size=11907,volume=0.6",
        "alarm": "sine=f=220:d=0.6,tremolo=f=2:d=1,apad=pad_dur=0.3,aloop=loop=3:size=39690,volume=0.9",
        "whoosh": "anoisesrc=c=pink:d=1.2:a=0.6,bandpass=f=900:w=1200,afade=t=in:d=0.6,afade=t=out:st=0.6:d=0.6",
    }
    out = {}
    for k, expr in lib.items():
        p = os.path.join(tmp, f"sfx_{k}.wav")
        run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", expr, "-ar", "48000", "-ac", "2", p])
        out[k] = p
    return out


def sfx_key(text):
    for keys, k in [(("knock",), "knock"), (("radio", "signal"), "radio"), (("locker", "slam"), "slam"),
                    (("rumble", "engine", "roar"), "rumble"), (("alarm", "proximity"), "alarm"), (("beep",), "beep")]:
        if any(x in text for x in keys):
            return k
    return "whoosh"


# ---------------------------------------------------------------- main
def main():
    part = int(sys.argv[1])
    fast = "--fast" in sys.argv
    tmp = os.path.join(os.environ.get("S47_TMP", "/tmp"), f"s47_part{part}")
    os.makedirs(tmp, exist_ok=True)
    outdir = os.path.join(ROOT, "video")
    os.makedirs(outdir, exist_ok=True)
    events = parse(part)
    adir = os.path.join(ROOT, f"part{part}_audio")
    audio = {f.split("_")[0]: os.path.join(adir, f) for f in os.listdir(adir) if f.endswith(".mp3")}
    sfx = make_sfx(tmp)
    bg_cache = {}

    def bg_for(scene):
        key = SCENE_BG[part][min(scene, len(SCENE_BG[part]) - 1)]
        if key not in bg_cache:
            bg_cache[key] = art.scene(key, seed=part * 10 + scene)
        return key, bg_cache[key]

    segs, cues, t = [], [], 0.0
    i = 0

    def add(name, base, dur, text=None, aud=None, zoom=0.05):
        nonlocal t, i
        bp = os.path.join(tmp, f"{i:03d}_{name}_bg.png")
        base.save(bp)
        tp = None
        if text is not None:
            tp = os.path.join(tmp, f"{i:03d}_{name}_tx.png")
            text.save(tp)
        sp = os.path.join(tmp, f"{i:03d}_{name}.mp4")
        real = segment(sp, bp, dur, tp, aud, zoom=zoom, fast=fast)
        segs.append(sp)
        t += real
        i += 1

    # title
    cues.append((0.0, "boom"))
    add("title", title_card(part), 3.2, zoom=0.04)
    for ev in events:
        if ev["kind"] == "sfx":
            cues.append((t, sfx_key(ev["text"])))
            continue
        key, bg = bg_for(ev["scene"])
        if ev["kind"] == "react":
            img = Image.open(EXPR[ev["expr"]])
            add(f"react{ev['expr']}", panel_frame(bg, img, BG_TINT[key]), 1.7,
                text_layer(None, "", part, countdown=True), zoom=0.07)
            continue
        if ev["kind"] == "end":
            cues.append((t, "boom"))
            add("end", end_card(ev["text"]), 3.6, zoom=0.03)
            continue
        who, text = ev["who"], ev["text"]
        ap = audio[ev["n"]]
        dur = duration(ap) + 0.15 + 0.4
        if who == "NARRATOR":
            countdown = "remain" in text.lower() and len(text) < 30
            base = art.scene("black") if countdown else bg
            add(f"l{ev['n']}", base, dur, text_layer(who, text, part, narrator=not countdown, countdown=countdown), ap,
                zoom=0.03 if countdown else 0.06)
        elif who == "NAZA":
            img = Image.open(EXPR[ev["expr"]])
            add(f"l{ev['n']}", panel_frame(bg, img, BG_TINT[key]), dur, text_layer(who, text, part), ap)
        else:
            img = art.portrait(who, mood_for(who, text), BG_TINT[key])
            add(f"l{ev['n']}", panel_frame(bg, img, BG_TINT[key]), dur, text_layer(who, text, part), ap)
        print(f"  {t:6.1f}s  {ev.get('who', ev['kind'])}", flush=True)

    # concat
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as f:
        for s in segs:
            f.write(f"file '{s}'\n")
    raw = os.path.join(tmp, "raw.mp4")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
    total = duration(raw)

    # ambient bed + sfx mix
    base_f = {1: 55, 2: 49, 3: 41.2, 4: 36.7, 5: 55}[part]
    bed = os.path.join(tmp, "bed.wav")
    run(["ffmpeg", "-y", "-loglevel", "error",
         "-f", "lavfi", "-i", f"sine=f={base_f}:d={total}",
         "-f", "lavfi", "-i", f"sine=f={base_f * 1.5}:d={total}",
         "-f", "lavfi", "-i", f"anoisesrc=c=brown:d={total}:a=0.5",
         "-filter_complex", "[0]volume=0.5[a];[1]volume=0.25,tremolo=f=0.15:d=0.6[b];[2]lowpass=f=300,volume=0.6[c];"
         "[a][b][c]amix=inputs=3:normalize=0,lowpass=f=900,afade=t=in:d=2,"
         f"afade=t=out:st={max(0, total - 3)}:d=3,volume=0.10",
         "-ar", "48000", "-ac", "2", bed])
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", bed]
    fc, labels = [], ["[0:a]", "[1:a]"]
    for k, (ct, key) in enumerate(cues):
        cmd += ["-i", sfx[key]]
        fc.append(f"[{k + 2}:a]volume=0.5,adelay={int(ct * 1000)}:all=1[s{k}]")
        labels.append(f"[s{k}]")
    fc.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0:duration=first,alimiter=limit=0.95[aout]")
    out = os.path.join(outdir, f"subject47_part{part}.mp4")
    cmd += ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac",
            "-b:a", "192k", "-movflags", "+faststart", out]
    run(cmd)
    print(json.dumps(dict(part=part, out=out, seconds=round(duration(out), 1), shots=len(segs))))


if __name__ == "__main__":
    main()
