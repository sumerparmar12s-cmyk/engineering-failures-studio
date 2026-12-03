import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 70.8
ev = [('swell', 0.0, 0.3), ('whoosh', 0.0, 0.5), ('pop', 1.0, 0.3), ('marker', 2.1, 0.35), ('whoosh2', 2.8, 0.45), ('pop', 2.8, 0.3), ('riser', 2.9, 0.2), ('stamp', 3.6, 0.35),
 ('whoosh', 4.7, 0.45)] + [('pop', 5.0 + i * 0.32, 0.3) for i in range(5)] + [('whoosh2', 8.9, 0.45), ('thud', 9.4, 0.4), ('pop', 13.9, 0.3), ('whoosh', 14.8, 0.4),
 ('pop', 15.7, 0.3), ('thud', 16.9, 0.4), ('creak', 17.7, 0.35), ('ding', 19.0, 0.3), ('pop', 20.3, 0.3), ('pop', 21.5, 0.32), ('whoosh2', 22.4, 0.45), ('pop', 22.8, 0.3),
 ('pop', 25.8, 0.3), ('whoosh', 28.3, 0.45), ('riser', 28.4, 0.22), ('stamp', 30.0, 0.35), ('whoosh', 31.8, 0.4), ('pop', 32.5, 0.3), ('pop', 34.3, 0.3), ('whoosh', 36.5, 0.4),
 ('stamp', 36.7, 0.3), ('pop', 37.6, 0.3), ('whoosh', 39.0, 0.4), ('pop', 39.1, 0.3), ('marker', 39.5, 0.35), ('whoosh2', 41.4, 0.4), ('pop', 41.5, 0.3), ('whoosh', 43.7, 0.4),
 ('pop', 43.8, 0.3), ('whoosh2', 45.3, 0.4), ('pop', 45.4, 0.3), ('marker', 45.8, 0.35), ('whoosh', 47.7, 0.4), ('pop', 47.7, 0.3), ('whoosh2', 49.7, 0.4), ('pop', 50.2, 0.3),
 ('pop', 51.3, 0.3), ('pop', 51.9, 0.3), ('pop', 53.5, 0.3), ('whoosh', 54.2, 0.5), ('pop', 54.4, 0.3), ('marker', 55.4, 0.35), ('marker', 56.3, 0.35), ('pop', 56.4, 0.3),
 ('pop', 58.6, 0.3), ('pop', 60.2, 0.3), ('ding', 62.3, 0.35), ('pop', 63.2, 0.3), ('pop', 64.3, 0.3), ('whoosh', 65.5, 0.5), ('swell', 65.6, 0.3)] + \
 [('pop', 67.0 + i * 0.14, 0.26) for i in range(6)] + [('ding', 67.5, 0.3), ('ding', 69.3, 0.3)]
trim = {}
BEDS = []
CUSTOM = [('engine.wav', 11.3, 22.6, 0.2), ('engine.wav', 59.9, 65.5, 0.1)]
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
