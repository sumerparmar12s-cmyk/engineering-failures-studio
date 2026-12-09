import subprocess, os, json
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
W = json.load(open(R + '/vo/vo.mp3.words.json')); END = round(W[-1]['e'] + 1.5, 2)
# voice only + light quiet SFX (no music, no beds)
ev = [('snap', 0.0, 0.5), ('whoosh2', 2.52, 0.35), ('whoosh', 4.88, 0.35), ('whoosh2', 7.46, 0.35), ('whoosh', 10.04, 0.35), ('whoosh2', 12.48, 0.35), ('whoosh', 16.12, 0.35), ('whoosh2', 18.14, 0.35), ('whoosh', 22.64, 0.35), ('whoosh2', 26.16, 0.35), ('whoosh', 28.7, 0.35), ('whoosh2', 35.66, 0.35), ('whoosh', 39.74, 0.35), ('whoosh2', 42.5, 0.35), ('pop', 3.0, 0.3), ('marker', 6.6, 0.3), ('pop', 8.44, 0.22), ('pop', 8.56, 0.22), ('pop', 8.68, 0.22), ('pop', 8.8, 0.22), ('pop', 8.92, 0.22), ('pop', 10.18, 0.3), ('pop', 11.04, 0.3), ('pop', 11.9, 0.3), ('clank', 15.26, 0.35), ('pop', 16.82, 0.3), ('stamp', 18.22, 0.45), ('pop', 19.28, 0.25), ('pop', 20.48, 0.25), ('clank', 21.5, 0.3), ('ding', 25.14, 0.35), ('creak', 26.62, 0.25), ('clank', 27.84, 0.35), ('stamp', 28.78, 0.4), ('riser', 30.68, 0.2), ('pop', 32.36, 0.25), ('pop', 34.94, 0.25), ('pop', 39.04, 0.25), ('clock', 41.64, 0.25), ('ding', 45.32, 0.3)]
inp = ['-i', R + '/vo/vo.mp3']; fc = [f"[0:a]apad=whole_dur={END},asplit=2[vo][sc]"]; el = []
for i, (nm, t, v) in enumerate(ev):
    inp += ['-i', f'{A}/{nm}.wav']
    fc.append(f"[{i+1}:a]aresample=44100,aformat=channel_layouts=stereo,volume={v*0.3:.3f},adelay={int(t*1000)}|{int(t*1000)}[s{i}]"); el.append(f'[s{i}]')
fc.append(''.join(el) + f"amix=inputs={len(el)}:duration=longest:normalize=0[sfx]")
fc.append("[sfx][sc]sidechaincompress=threshold=0.05:ratio=4:attack=5:release=250[sfxd]")
fc.append("[vo][sfxd]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5,alimiter=limit=0.84:level=false[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', '[a]', '-t', str(END), '-ar', '48000', '-ac', '2', R + '/work/audio.wav'], check=True)
print('audio ok', END)
