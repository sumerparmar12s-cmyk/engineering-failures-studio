import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 69.02
ev = [('pop', 0.0, 0.3), ('pop', 1.4, 0.32), ('marker', 3.6, 0.3), ('pop', 3.7, 0.3), ('whoosh', 4.0, 0.45), ('stamp', 4.2, 0.35)] + \
 [('pop', 7.8 + i * 0.12, 0.22) for i in range(11)] + [('ding', 11.7, 0.3), ('whoosh2', 12.6, 0.4), ('whoosh', 14.0, 0.45), ('pop', 15.2, 0.3), ('pop', 17.1, 0.3),
 ('pop', 18.6, 0.3), ('whoosh2', 21.0, 0.45), ('horn', 22.6, 0.25), ('pop', 23.9, 0.3), ('whoosh', 24.9, 0.45), ('thud', 25.1, 0.35), ('pop', 25.7, 0.3), ('pop', 25.95, 0.3),
 ('pop', 26.2, 0.3), ('pop', 28.3, 0.3), ('whoosh2', 31.4, 0.45), ('marker', 33.0, 0.35), ('pop', 33.8, 0.3), ('pop', 35.4, 0.3), ('pop', 36.0, 0.3), ('pop', 36.6, 0.3),
 ('pop', 37.2, 0.3), ('ding', 38.3, 0.3), ('stamp', 39.7, 0.35), ('whoosh', 40.4, 0.45), ('bell', 43.0, 0.28), ('rewind', 46.4, 0.45), ('pop', 48.0, 0.3),
 ('ding', 50.6, 0.35), ('bell', 50.7, 0.22), ('stamp', 51.9, 0.35), ('swell', 52.0, 0.25), ('whoosh2', 54.2, 0.45), ('thud', 54.4, 0.35), ('pop', 55.6, 0.3), ('pop', 56.0, 0.3),
 ('stamp', 59.3, 0.35), ('whoosh', 61.3, 0.45), ('horn', 62.0, 0.2), ('pop', 64.6, 0.32), ('ding', 64.7, 0.25), ('swell', 66.0, 0.25), ('ding', 68.0, 0.3)]
trim = {('bell', 43.0): 2.6, ('bell', 50.7): 2.0}
BEDS = []
CUSTOM = [('tick_bed.wav', 0.0, 4.2, 0.22), ('tick_bed.wav', 41.9, 51.0, 0.22), ('train_rumble.wav', 21.0, 25.4, 0.3), ('train_rumble.wav', 61.3, 69.02, 0.22)]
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
