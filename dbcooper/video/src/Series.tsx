// Series pieces: hook + recap intros for parts 2 and 3, and end cards (follow CTA) for every part.
import React from 'react';
import {AbsoluteFill, Audio, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import SW from '../series-words.json';
import {clamp, easeOut, lerp, Pop, Serif, Spr, Tag, TCtx, useT} from './kit';
import {BigQ, Chute, PlaneSide, Photo, Rain, Stars, Ticket} from './props';

type Wd = {w: string; s: number; e: number};
const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
/** whisper words, with split numbers joined and the one mis-heard word fixed */
const words = (key: string): Wd[] => {
	const out: Wd[] = [];
	for (const x of (SW as Record<string, Wd[]>)[key]) {
		if (x.w.startsWith(',') && out.length) {
			out[out.length - 1] = {...out[out.length - 1], w: out[out.length - 1].w + x.w, e: x.e};
			continue;
		}
		out.push({...x});
	}
	return out.map((x) => (norm(x.w) === 'follows' ? {...x, w: 'Follow,'} : norm(x.w) === 'later' && key === 'cta2' ? {...x, w: 'later.'} : x));
};
const cue = (ws: Wd[], word: string, nth = 0) => {
	const hits = ws.filter((q) => norm(q.w) === norm(word));
	if (!hits[nth]) throw new Error(`series cue not found: ${word}`);
	return hits[nth].s;
};

const Badge: React.FC<{n: number; color: string; out?: number}> = ({n, color, out}) => (
	<Pop at={0.05} out={out} x={540} y={330}>
		<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 76, color: '#fff', background: color, padding: '8px 40px', borderRadius: 22, letterSpacing: 6, boxShadow: '0 8px 0 rgba(20,30,60,.3)', border: '5px solid #fff'}}>PART {n}</div>
	</Pop>
);

const Caps: React.FC<{ws: Wd[]}> = ({ws}) => {
	const t = useT();
	const chunks: Wd[][] = [];
	let cur: Wd[] = [];
	ws.forEach((x, i) => {
		cur.push(x);
		if (cur.length >= 3 || /[.,?!:]$/.test(x.w) || i === ws.length - 1) {
			chunks.push(cur);
			cur = [];
		}
	});
	const c = chunks.find((ch, i) => t >= ch[0].s && t < (chunks[i + 1] ? chunks[i + 1][0].s : ch[ch.length - 1].e + 0.4));
	if (!c) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center'}}>
			<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 52, color: '#fff', background: 'rgba(15,20,40,.55)', padding: '6px 22px', borderRadius: 16}}>{c.map((x) => x.w).join(' ').replace(/[.,:]$/, '')}</div>
		</div>
	);
};

const FollowPill: React.FC<{at: number; y?: number}> = ({at, y = 1040}) => (
	<Pop at={at} x={540} y={y}>
		<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 64, color: '#fff', background: '#ff3d6e', padding: '12px 46px', borderRadius: 60, boxShadow: '0 8px 0 rgba(20,30,60,.3)', border: '5px solid #fff'}}>+ FOLLOW</div>
	</Pop>
);

const Faller: React.FC<{a: number; b: number; x0: number; y0: number; x1: number; y1: number}> = ({a, b, x0, y0, x1, y1}) => {
	const t = useT();
	if (t < a) return null;
	const k = clamp((t - a) / (b - a));
	const x = lerp(x0, x1, k) + Math.sin(t * 2) * 16;
	const y = lerp(y0, y1, easeOut(k));
	const chute = clamp((t - a - 0.5) / 0.35);
	return (
		<>
			{chute > 0 && (
				<div style={{position: 'absolute', left: x, top: y - 150, transform: `translate(-50%,-50%) scale(${chute})`}}>
					<Chute h={220} />
				</div>
			)}
			<div style={{position: 'absolute', left: x, top: y, transform: 'translate(-50%,-50%)'}}>
				<Spr src="cooper" h={150} />
			</div>
		</>
	);
};

const NIGHT = 'linear-gradient(180deg,#0b1636 0%,#22356e 100%)';
const PURPLE = 'linear-gradient(180deg,#6b4dff 0%,#a07bff 100%)';
const SAND = 'linear-gradient(180deg,#ffd166 0%,#f4a259 100%)';
const BLUE = 'linear-gradient(180deg,#2563eb 0%,#60a5fa 100%)';
const TEAL = 'linear-gradient(180deg,#14b8a6 0%,#7ee0c3 100%)';

const Intro2: React.FC = () => {
	const t = useT();
	const ws = words('intro2');
	const feet = cue(ws, 'feet');
	const lowered = cue(ws, 'lowered');
	const stepped = cue(ws, 'stepped');
	const prev = cue(ws, 'Previously,');
	const hijacked = cue(ws, 'hijacked');
	const got = cue(ws, 'got');
	const part = cue(ws, 'Part');
	return (
		<>
			{t < prev && (
				<AbsoluteFill style={{background: NIGHT}}>
					<Stars />
					<div style={{position: 'absolute', left: 80, top: 450}}>
						<PlaneSide w={760} stairs={clamp((t - lowered - 0.2) / 0.8)} />
					</div>
					<Tag at={feet} x={300} y={1080} text="10,000 FEET" size={52} bg="#ff8c1a" color="#fff" />
					<Faller a={stepped} b={stepped + 4} x0={760} y0={720} x1={600} y1={1000} />
					<Rain amt={1} />
					<Badge n={2} color="#ff3d6e" />
				</AbsoluteFill>
			)}
			{t >= prev && (
				<AbsoluteFill style={{background: PURPLE}}>
					<Tag at={prev} x={540} y={400} text="PREVIOUSLY" size={60} bg="#fff" color="#6b4dff" />
					<Pop at={hijacked} x={540} y={640} scale={0.75}>
						<Ticket />
					</Pop>
					<Pop at={got} x={330} y={900} bob={4}>
						<Spr src="moneybag" h={220} />
					</Pop>
					<Tag at={got + 0.3} x={760} y={900} text="$200,000" size={60} bg="#24b47e" color="#fff" />
					<Tag at={part} x={540} y={1090} text="▶ PART 1 IS ON MY ACCOUNT" size={46} bg="#ffd21f" color="#14213d" />
				</AbsoluteFill>
			)}
		</>
	);
};

const Intro3: React.FC = () => {
	const t = useT();
	const ws = words('intro3');
	const nine = cue(ws, 'Nine');
	const boy = cue(ws, 'boy');
	const found = cue(ws, 'found');
	const sofar = cue(ws, 'So');
	const jumped = cue(ws, 'jumped');
	const fbi = cue(ws, 'FBI');
	const parts = cue(ws, 'Parts');
	return (
		<>
			{t < sofar && (
				<AbsoluteFill style={{background: SAND}}>
					<Badge n={3} color="#7048e8" />
					<Serif at={nine} x={540} y={520} text="9 YEARS LATER" size={100} font="Inter" weight={800} />
					<Pop at={boy} x={280} y={1080} anchor="bottom" bob={3}>
						<Spr src="boy" h={360} />
					</Pop>
					<Pop at={found} x={720} y={820}>
						<Photo src={staticFile('img/sandphoto.jpg')} w={330} h={250} rot={4} />
					</Pop>
					<Tag at={found + 0.3} x={720} y={1060} text="COOPER'S MONEY" size={44} bg="#24b47e" color="#fff" />
				</AbsoluteFill>
			)}
			{t >= sofar && (
				<AbsoluteFill style={{background: NIGHT}}>
					<Stars />
					<Tag at={sofar} x={540} y={400} text="SO FAR" size={60} bg="#fff" color="#22356e" />
					<Faller a={jumped} b={jumped + 3} x0={540} y0={560} x1={460} y1={820} />
					<Pop at={fbi} x={820} y={980} anchor="bottom" bob={3}>
						<Spr src="fbi" h={300} />
					</Pop>
					<Pop at={fbi + 0.4} x={830} y={600} rot={10}>
						<BigQ size={160} />
					</Pop>
					<Tag at={parts} x={540} y={1090} text="▶ PARTS 1 & 2 ARE ON MY ACCOUNT" size={42} bg="#ffd21f" color="#14213d" />
				</AbsoluteFill>
			)}
		</>
	);
};

const Cta: React.FC<{n: 1 | 2 | 3}> = ({n}) => {
	const ws = words(`cta${n}`);
	const follow = cue(ws, n === 2 ? 'Follow,' : 'Follow', 0);
	if (n === 1)
		return (
			<AbsoluteFill style={{background: BLUE}}>
				<Serif at={0.1} x={540} y={600} text="PART 2" size={180} font="Inter" weight={800} />
				<Tag at={0.4} x={540} y={790} text="COMING NEXT" size={60} bg="#fff" color="#2563eb" />
				<FollowPill at={follow} />
			</AbsoluteFill>
		);
	if (n === 2)
		return (
			<AbsoluteFill style={{background: PURPLE}}>
				<Serif at={0.1} x={540} y={420} text="PART 3" size={160} font="Inter" weight={800} />
				<Pop at={cue(ws, 'money')} x={540} y={720}>
					<Photo src={staticFile('img/sandphoto.jpg')} w={300} h={220} rot={-3} />
				</Pop>
				<FollowPill at={follow} y={1060} />
			</AbsoluteFill>
		);
	return (
		<AbsoluteFill style={{background: TEAL}}>
			<Serif at={0.1} x={540} y={560} text="MORE TRUE STORIES" size={92} font="Inter" weight={800} />
			<FollowPill at={follow} y={800} />
		</AbsoluteFill>
	);
};

export const SeriesPiece: React.FC<{piece: string}> = ({piece}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const ws = words(piece);
	const body = piece === 'intro2' ? <Intro2 /> : piece === 'intro3' ? <Intro3 /> : <Cta n={Number(piece.slice(-1)) as 1 | 2 | 3} />;
	return (
		<TCtx.Provider value={t}>
			<AbsoluteFill style={{background: '#000'}}>
				{body}
				<Caps ws={ws} />
			</AbsoluteFill>
			<Audio src={staticFile(`${piece}.mp3`)} />
			<Audio src={staticFile('sfx/music.mp3')} volume={0.12} />
			<Audio src={staticFile('sfx/whoosh.wav')} volume={0.45} />
		</TCtx.Provider>
	);
};
