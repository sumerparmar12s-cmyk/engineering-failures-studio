# Build the series parts: part 1 = start..cut1 with PART 1 badge; parts 2-3 = original hook (0..H) with PART n badge + their segment.
import subprocess
SRC, H = "out/dbcooper.mp4", 9.17
CUTS = [0, 57.14, 118.3, 174.66]
def run(n, a, b):
    d = round(b - a, 2)
    badge = f"[1:v]format=rgba,fade=t=in:st=0.1:d=0.25:alpha=1,fade=t=out:st=2.8:d=0.3:alpha=1[bd];"
    if n == 1:
        fc = (badge + f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[s];[s][bd]overlay=0:0:eof_action=pass,format=yuv420p[v];"
              f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=out:st={d-0.25}:d=0.25[au]")
    else:
        fc = (badge + f"[0:v]trim=0:{H},setpts=PTS-STARTPTS[h];[h][bd]overlay=0:0:eof_action=pass,format=yuv420p[hv];"
              f"[0:a]atrim=0:{H},asetpts=PTS-STARTPTS,afade=t=out:st={H-0.2}:d=0.2[ha];"
              f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS,format=yuv420p[pv];"
              f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.08,afade=t=out:st={d-0.25}:d=0.25[pa];"
              f"[hv][ha][pv][pa]concat=n=2:v=1:a=1[v][au]")
    subprocess.run(["ffmpeg","-nostdin","-v","error","-y","-i",SRC,"-loop","1","-t","3.2","-i",f"out/badge{n}.png","-filter_complex",fc,
                    "-map","[v]","-map","[au]","-c:v","libx264","-crf","21","-preset","veryfast","-c:a","aac","-b:a","192k",
                    "-movflags","+faststart",f"out/parts/dbcooper_part{n}.mp4"],check=True)
for n in (1, 2, 3):
    run(n, CUTS[n-1], CUTS[n])
