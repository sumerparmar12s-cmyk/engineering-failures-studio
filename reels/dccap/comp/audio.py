import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 73.36
ev = [('swell', 0.0, 0.3), ('whoosh', 0.45, 0.45), ('pop', 0.5, 0.3), ('marker', 0.6, 0.3), ('pop', 3.0, 0.32), ('pop', 4.1, 0.32), ('riser', 5.6, 0.22), ('whoosh2', 8.3, 0.45), ('stamp', 8.6, 0.3),
 ('whoosh', 10.5, 0.4), ('thud', 10.9, 0.35), ('pop', 14.7, 0.3), ('pop', 21.4, 0.35), ('whoosh2', 23.0, 0.45), ('swell', 23.3, 0.25), ('pop', 24.9, 0.3), ('pop', 25.9, 0.35), ('pop', 26.0, 0.3),
 ('whoosh', 26.5, 0.45), ('whoosh2', 30.4, 0.35), ('swell', 31.3, 0.25), ('thud', 32.9, 0.35), ('pop', 33.0, 0.3), ('pop', 35.0, 0.3), ('whoosh', 36.9, 0.45), ('pop', 38.2, 0.32), ('pop', 39.0, 0.32),
 ('pop', 40.1, 0.32), ('pop', 41.3, 0.32), ('ding', 44.4, 0.3), ('whoosh2', 45.3, 0.4), ('paper', 46.2, 0.4), ('paper', 50.3, 0.4), ('stamp', 50.6, 0.25), ('whoosh', 52.6, 0.45), ('marker', 53.0, 0.4),
 ('pop', 55.4, 0.3), ('pop', 57.5, 0.3), ('pop', 58.9, 0.3), ('whoosh2', 60.3, 0.4), ('thud', 60.7, 0.4), ('pop', 64.0, 0.32), ('whoosh', 67.5, 0.45), ('swell', 67.7, 0.3), ('marker', 67.9, 0.3), ('ding', 71.6, 0.3)]
trim = {}
BEDS = []
CUSTOM = [('march.wav', 13.2, 20.8, 0.32), ('hooves.wav', 30.4, 33.4, 0.4), ('march.wav', 62.2, 64.4, 0.22)]
inp = ['-i', R + '/vo/vo.mp3', '-ss', '0', '-t', str(END), '-i', R + '/audio/music.mp3']
fc = [f"[0:a]apad=whole_dur={END},asplit=3[vo][sc][sc2]", f"[1:a]aresample=44100,volume=0.26,afade=t=in:d=0.3,afade=t=out:st={END-1.6}:d=1.6[m]",
      "[m][sc]sidechaincompress=threshold=0.04:ratio=6:attack=10:release=300[md]"]
el = []
for i, (nm, t, v) in enumerate(ev):
    inp += ['-i', f'{A}/{nm}.wav']; tr = trim.get((nm, t)); cut = f"atrim=0:{tr},afade=t=out:st={tr-0.4}:d=0.4," if tr else ''
    fc.append(f"[{i+2}:a]aresample=44100,{cut}volume={v*0.45:.3f},adelay={int(t*1000)}|{int(t*1000)}[s{i}]"); el.append(f'[s{i}]')
for j, (a0, b0) in enumerate(BEDS):
    inp += ['-stream_loop', '-1', '-i', R + '/audio/hooves.wav']; n = len(inp) // 2 - 1
    fc.append(f"[{2 + len(ev) + j}:a]aresample=44100,atrim=0:{b0 - a0},afade=t=in:d=0.3,afade=t=out:st={b0 - a0 - 0.4}:d=0.4,volume=0.16,adelay={int(a0 * 1000)}|{int(a0 * 1000)}[h{j}]"); el.append(f'[h{j}]')
for j, (fn, a0, b0, v0) in enumerate(CUSTOM):
    inp += ['-stream_loop', '-1', '-i', R + '/audio/' + fn]
    fc.append(f"[{2 + len(ev) + len(BEDS) + j}:a]aresample=44100,aformat=channel_layouts=stereo,atrim=0:{b0 - a0},afade=t=out:st={max(0, b0 - a0 - 0.15)}:d=0.15,volume={v0},adelay={int(a0 * 1000)}|{int(a0 * 1000)}[cu{j}]"); el.append(f'[cu{j}]')
fc.append(''.join(el) + f"amix=inputs={len(el)}:duration=longest:normalize=0[sfx]")
fc.append("[sfx][sc2]sidechaincompress=threshold=0.05:ratio=4:attack=5:release=250[sfxd]")
fc.append("[vo][md][sfxd]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5,alimiter=limit=0.84:level=false[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', '[a]', '-t', str(END), '-ar', '48000', '-ac', '2', R + '/work/audio.wav'], check=True)
print('audio ok')
