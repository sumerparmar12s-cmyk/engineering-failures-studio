# Series parts: [intro (hook+recap) or PART-1 badge] + story segment + end card (follow CTA).
import subprocess
SRC = "out/dbcooper.mp4"
CUTS = [0, 66.67, 118.3, 174.66]
ENC = ["-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart"]
def seg(a, b, out, badge=None):
    d = round(b - a, 3)
    af = f"afade=t=in:d=0.06,afade=t=out:st={d - 0.2}:d=0.2"
    if badge:
        fc = (f"[1:v]format=rgba,fade=t=in:st=0.1:d=0.25:alpha=1,fade=t=out:st=2.8:d=0.3:alpha=1[bd];"
              f"[0:v][bd]overlay=0:0:eof_action=pass[v];[0:a]{af}[a]")
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(a), "-t", str(d), "-i", SRC, "-loop", "1", "-t", "3.2", "-i", badge, "-filter_complex", fc, "-map", "[v]", "-map", "[a]"]
    else:
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(a), "-t", str(d), "-i", SRC, "-af", af]
    subprocess.run(cmd + ENC + [out], check=True)
def norm(src, out):  # same encoding for clean concat
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src] + ENC + [out], check=True)
def concat(parts, out):
    open("out/list.txt", "w").write("".join(f"file '{p.split('/', 1)[1]}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "out/list.txt", "-c", "copy", "-movflags", "+faststart", out], check=True)
for c in ("intro2", "intro3", "cta1", "cta2", "cta3"):
    norm(f"out/{c}.mp4", f"out/n_{c}.mp4")
seg(CUTS[0], CUTS[1], "out/s1.mp4", badge="out/badge1.png")
seg(CUTS[1], CUTS[2], "out/s2.mp4")
seg(CUTS[2], CUTS[3], "out/s3.mp4")
concat(["out/s1.mp4", "out/n_cta1.mp4"], "out/parts/dbcooper_part1.mp4")
concat(["out/n_intro2.mp4", "out/s2.mp4", "out/n_cta2.mp4"], "out/parts/dbcooper_part2.mp4")
concat(["out/n_intro3.mp4", "out/s3.mp4", "out/n_cta3.mp4"], "out/parts/dbcooper_part3.mp4")
