import subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
END = 74.1
ev = [('tick', 0.12, 0.22), ('tick', 0.25, 0.22), ('tick', 0.38, 0.22), ('tick', 0.51, 0.22), ('tick', 0.64, 0.22), ('tick', 0.77, 0.22), ('tick', 0.9, 0.22), ('tick', 1.03, 0.22), ('tick', 1.1600000000000001, 0.22), ('tick', 1.29, 0.22), ('tick', 1.42, 0.22), ('tick', 1.5500000000000003, 0.22), ('tick', 1.6800000000000002, 0.22), ('whoosh', 3.9, 0.45), ('ding', 4.3, 0.35), ('pop', 5.9, 0.3), ('stamp', 6.8, 0.4), ('pop', 7.9, 0.3), ('pop', 8.7, 0.3), ('glitch', 9.85, 0.35), ('whoosh2', 10.8, 0.45), ('ding', 11.7, 0.3), ('marker', 14.9, 0.3), ('snap', 16.1, 0.4), ('crunch', 16.3, 0.25), ('pop', 17.0, 0.3), ('ding', 17.5, 0.3), ('whoosh', 18.4, 0.45), ('pop', 21.2, 0.3), ('paper', 22.5, 0.35), ('whoosh', 22.7, 0.3), ('pop', 23.7, 0.3), ('pop', 25.9, 0.3), ('tick', 28.5, 0.3), ('stamp', 29.8, 0.45), ('hit', 29.85, 0.25), ('whoosh2', 30.6, 0.45), ('snap', 31.3, 0.3), ('pop', 32.4, 0.32), ('pop', 33.0, 0.32), ('pop', 34.1, 0.32), ('pop', 35.0, 0.32), ('ding', 36.0, 0.3), ('pop', 36.9, 0.3), ('paper', 39.1, 0.35), ('whoosh', 40.2, 0.45), ('ding', 40.9, 0.25), ('tick', 42.4, 0.3), ('tick', 42.5, 0.3), ('tick', 42.6, 0.3), ('tick', 42.699999999999996, 0.3), ('tick', 42.8, 0.3), ('tick', 42.9, 0.3), ('tick', 43.0, 0.3), ('marker', 43.9, 0.35), ('thud', 45.1, 0.4), ('whoosh2', 46.0, 0.45), ('stamp', 46.7, 0.4), ('whoosh', 48.3, 0.4), ('pop', 49.0, 0.3), ('pop', 50.1, 0.3), ('pop', 51.4, 0.3), ('pop', 51.95, 0.3), ('whoosh', 52.7, 0.45), ('stamp', 53.0, 0.4), ('clank', 55.8, 0.35), ('stamp', 55.9, 0.3), ('pop', 57.2, 0.3), ('creak', 57.45, 0.4), ('crunch', 57.55, 0.3), ('pop', 57.9, 0.3), ('whoosh2', 59.1, 0.45), ('stamp', 59.4, 0.4), ('sub_drop', 61.9, 0.35), ('marker', 62.5, 0.35), ('riser', 62.9, 0.2), ('hit', 63.9, 0.35), ('whoosh', 64.8, 0.4), ('swell', 65.9, 0.25), ('ding', 66.4, 0.3), ('whoosh2', 67.4, 0.4), ('pop', 67.7, 0.3), ('pop', 68.8, 0.3), ('pop', 70.3, 0.3), ('bell', 71.6, 0.3)]
trim = {('riser', 62.9): 1.0}
BEDS = []
CUSTOM = [('march.wav', 12.6, 15.9, 0.22)]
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
