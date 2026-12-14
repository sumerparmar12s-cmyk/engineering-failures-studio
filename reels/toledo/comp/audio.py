import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 74.86
ev = [('pop', 0.1, 0.3), ('whoosh', 4.2, 0.45), ('stamp', 5.6, 0.4), ('stamp', 6.8, 0.4), ('hit', 7.1, 0.3), ('whoosh2', 7.9, 0.45), ('marker', 9.0, 0.35), ('pop', 10.7, 0.3),
 ('marker', 11.8, 0.35), ('marker', 13.6, 0.35), ('pop', 16.1, 0.32), ('pop', 16.3, 0.32), ('stamp', 17.3, 0.4), ('pop', 19.6, 0.3), ('pop', 20.8, 0.3), ('pop', 22.3, 0.3),
 ('pop', 24.9, 0.32), ('pop', 26.4, 0.32), ('whoosh', 28.0, 0.4), ('snap', 30.0, 0.35), ('snap', 30.25, 0.3), ('snap', 30.5, 0.3), ('pop', 31.5, 0.3), ('ding', 32.6, 0.3),
 ('whoosh2', 33.8, 0.4), ('pop', 34.0, 0.3), ('pop', 36.0, 0.3), ('hit', 37.0, 0.25), ('pop', 38.8, 0.3), ('pop', 41.1, 0.32), ('ding', 41.4, 0.25), ('whoosh', 42.1, 0.45),
 ('pop', 42.7, 0.3), ('stamp', 44.2, 0.4), ('pop', 45.9, 0.3), ('pop', 47.5, 0.3), ('whoosh2', 49.3, 0.45), ('paper', 49.4, 0.35), ('pop', 51.4, 0.3), ('pop', 52.5, 0.3),
 ('pop', 53.5, 0.3), ('pop', 56.5, 0.32), ('pop', 57.6, 0.32), ('stamp', 59.3, 0.4), ('swell', 61.4, 0.25), ('whoosh', 63.2, 0.45), ('clank', 64.4, 0.3), ('ding', 64.8, 0.3),
 ('pop', 65.4, 0.3), ('ding', 66.1, 0.3), ('whoosh2', 68.5, 0.45), ('pop', 70.1, 0.3), ('whoosh', 70.8, 0.3), ('pop', 71.5, 0.3), ('pop', 72.2, 0.3), ('ding', 73.4, 0.3)]
trim = {}
BEDS = []
CUSTOM = [('march.wav', 0.0, 4.2, 0.3), ('march.wav', 28.0, 30.0, 0.3), ('wind_bed.wav', 53.5, 61.0, 0.25)]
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
