import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 75.92
ev = [('braam', 0.0, 0.3), ('pop', 0.3, 0.3), ('pop', 1.9, 0.3), ('pop', 4.2, 0.3), ('flame_burst', 6.8, 0.55), ('hit', 7.0, 0.4), ('rewind', 7.7, 0.45), ('whoosh', 9.5, 0.4), ('stamp', 10.7, 0.35), ('pop', 12.95, 0.3),
 ('whoosh2', 15.0, 0.4), ('horn', 16.1, 0.25), ('pop', 16.8, 0.3), ('pop', 20.2, 0.35), ('pop', 22.1, 0.35), ('paper', 24.1, 0.4), ('stamp', 27.6, 0.45), ('whoosh', 28.2, 0.4), ('thud', 30.6, 0.35),
 ('whoosh2', 32.0, 0.4), ('flame_burst', 32.5, 0.45), ('pop', 33.7, 0.3), ('whoosh', 36.3, 0.4), ('flame_burst', 38.6, 0.35), ('whoosh2', 39.6, 0.4), ('stamp', 39.95, 0.3), ('pop', 43.9, 0.3),
 ('pop', 47.5, 0.3), ('flame_burst', 49.3, 0.55), ('explosion_big', 49.6, 0.3), ('whoosh', 50.5, 0.4), ('boom', 51.7, 0.4), ('boom', 52.4, 0.35), ('boom', 53.0, 0.3), ('swell', 53.3, 0.35), ('ding', 53.9, 0.3),
 ('paper', 55.9, 0.35), ('pop', 58.9, 0.35), ('whoosh2', 59.8, 0.4), ('paper', 60.1, 0.35), ('stamp', 62.0, 0.5), ('whoosh', 64.4, 0.4), ('tick', 66.0, 0.4), ('explosion_big', 67.4, 0.35), ('boom', 67.6, 0.4),
 ('pop', 70.0, 0.3), ('pop', 71.2, 0.35), ('pop', 72.5, 0.35), ('pop', 73.4, 0.35), ('hit', 74.2, 0.4)]
trim = {}
BEDS = []
CUSTOM = [('march.wav', 1.8, 6.8, 0.3), ('fire_bed.wav', 6.8, 7.7, 0.5), ('fire_bed.wav', 32.5, 36.4, 0.35), ('march.wav', 42.0, 46.5, 0.3), ('fire_bed.wav', 49.3, 50.6, 0.5)]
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
