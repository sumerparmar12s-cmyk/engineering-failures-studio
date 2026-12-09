import subprocess, os, json
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = R + '/../tmi/audio/sfx'
W = json.load(open(R + '/vo/vo.mp3.words.json')); END = round(W[-1]['e'] + 1.6, 2)
# voice only + light quiet SFX (no music, no beds)
ev = [('paper', 4.0, 0.4), ('marker', 7.5, 0.3), ('whoosh', 8.4, 0.4), ('ding', 8.9, 0.3), ('whoosh2', 10.0, 0.4), ('pop', 10.4, 0.3), ('marker', 12.6, 0.3), ('pop', 15.0, 0.3),
      ('pop', 17.0, 0.3), ('pop', 19.1, 0.3), ('pop', 20.2, 0.3), ('pop', 21.5, 0.3), ('pop', 22.8, 0.3), ('whoosh', 25.0, 0.4), ('ding', 26.0, 0.3), ('whoosh2', 27.9, 0.4),
      ('pop', 28.6, 0.3), ('pop', 30.0, 0.3), ('stamp', 31.2, 0.45), ('pop', 32.9, 0.3), ('pop', 34.3, 0.3), ('pop', 35.3, 0.3), ('whoosh', 36.6, 0.4), ('paper', 36.9, 0.3),
      ('pop', 38.8, 0.3), ('whoosh2', 39.7, 0.4), ('pop', 39.6, 0.3), ('whoosh', 42.0, 0.4), ('stamp', 44.6, 0.4), ('pop', 46.0, 0.3), ('pop', 47.0, 0.3), ('ding', 48.6, 0.3),
      ('pop', 50.7, 0.3), ('whoosh2', 52.3, 0.4), ('paper', 52.6, 0.3), ('marker', 56.2, 0.3), ('ding', 56.3, 0.3), ('whoosh', 57.4, 0.4), ('pop', 58.5, 0.3), ('pop', 61.1, 0.3),
      ('stamp', 62.3, 0.4), ('swell', 63.6, 0.25), ('pop', 63.8, 0.3), ('pop', 66.8, 0.3), ('bell', 67.9, 0.3)]
inp = ['-i', R + '/vo/vo.mp3']; fc = [f"[0:a]apad=whole_dur={END},asplit=2[vo][sc]"]; el = []
for i, (nm, t, v) in enumerate(ev):
    inp += ['-i', f'{A}/{nm}.wav']
    fc.append(f"[{i+1}:a]aresample=44100,aformat=channel_layouts=stereo,volume={v*0.3:.3f},adelay={int(t*1000)}|{int(t*1000)}[s{i}]"); el.append(f'[s{i}]')
fc.append(''.join(el) + f"amix=inputs={len(el)}:duration=longest:normalize=0[sfx]")
fc.append("[sfx][sc]sidechaincompress=threshold=0.05:ratio=4:attack=5:release=250[sfxd]")
fc.append("[vo][sfxd]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5,alimiter=limit=0.84:level=false[a]")
subprocess.run(['ffmpeg', '-v', 'error', '-y'] + inp + ['-filter_complex', ';'.join(fc), '-map', '[a]', '-t', str(END), '-ar', '48000', '-ac', '2', R + '/work/audio.wav'], check=True)
print('audio ok', END)
