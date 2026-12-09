import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 74.54
ev = [('stamp', 0.05, 0.4), ('pop', 3.0, 0.3), ('pop', 4.7, 0.3), ('creak', 5.0, 0.3), ('pop', 5.8, 0.3), ('creak', 6.0, 0.3), ('pop', 6.7, 0.3), ('creak', 7.0, 0.3), ('pop', 7.7, 0.3), ('pop', 8.2, 0.3), ('ding', 9.1, 0.3), ('pop', 10.6, 0.3), ('whoosh', 12.7, 0.4), ('clank', 13.0, 0.3), ('clank', 13.6, 0.25), ('stamp', 14.2, 0.4), ('hit', 16.1, 0.3), ('whoosh2', 17.1, 0.5), ('ding', 18.4, 0.3), ('marker', 19.2, 0.3), ('whoosh', 19.9, 0.5), ('splash', 20.4, 0.3), ('pop', 21.7, 0.3), ('pop', 23.1, 0.3), ('whoosh2', 24.0, 0.45), ('stamp', 24.6, 0.4), ('pop', 27.8, 0.3), ('pop', 29.0, 0.3), ('thud', 30.2, 0.3), ('crunch', 31.0, 0.3), ('swell', 31.8, 0.25), ('pop', 33.8, 0.3), ('ding', 35.2, 0.3), ('pop', 36.0, 0.3), ('whoosh', 36.8, 0.45), ('clank', 37.6, 0.3), ('pop', 39.3, 0.3), ('creak', 39.5, 0.3), ('creak', 40.5, 0.3), ('creak', 41.5, 0.3), ('pop', 41.0, 0.3), ('whoosh2', 42.3, 0.45), ('stamp', 42.7, 0.4), ('pop', 45.6, 0.3), ('whoosh', 44.8, 0.4), ('pop', 44.7, 0.3), ('pop', 47.4, 0.3), ('pop', 48.7, 0.3), ('pop', 50.3, 0.3), ('ding', 51.6, 0.3), ('swell', 52.9, 0.25), ('pop', 53.1, 0.3), ('whoosh2', 54.9, 0.45), ('pop', 56.5, 0.3), ('whoosh', 58.6, 0.45), ('pop', 59.0, 0.3), ('whoosh2', 61.0, 0.45), ('stamp', 62.1, 0.4), ('pop', 63.0, 0.3), ('pop', 64.0, 0.3), ('ding', 65.4, 0.3), ('whoosh', 67.5, 0.45), ('pop', 69.7, 0.3), ('swell', 70.5, 0.25), ('ding', 70.8, 0.3), ('bell', 72.6, 0.3)]
trim = {}
BEDS = []
CUSTOM = [('hooves.wav', 20.2, 23.8, 0.18), ('hooves.wav', 58.4, 61.0, 0.18)]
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
