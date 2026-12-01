// Animation kit: timing, easing, camera, sprites, labels, drawn lines.
import React, {createContext, useContext} from 'react';
import {Img, staticFile} from 'remotion';
import wordsJson from '../words.json';
import parasJson from '../paragraph-timing.json';

// ---------- time ----------
export const TCtx = createContext(0);
export const useT = () => useContext(TCtx);
/** zoom of the enclosing world (1 on screen); world items divide by it to keep screen size */
export const ZCtx = createContext(1);
export const useZ = () => useContext(ZCtx);

export const P: number[] = [0, ...parasJson.map((p) => p.start)];
export const PE: number[] = [0, ...parasJson.map((p) => p.end)];
export const END = parasJson[parasJson.length - 1].end;

const norm = (s: string) => s.toLowerCase().replace(/[^a-z0-9]/g, '');
const WORDS = (wordsJson as {w: string; s: number; e: number; p: number}[]).map((x) => ({...x, n: norm(x.w)}));
/** start time (s) of the first occurrence of `phrase` in paragraph `para` (or anywhere at/after `after`). */
export function w(phrase: string, para: number, useEnd = false): number {
	const parts = phrase.split(/\s+/).map(norm).filter(Boolean);
	for (let i = 0; i < WORDS.length; i++) {
		if (WORDS[i].p !== para) continue;
		let ok = true;
		for (let j = 0; j < parts.length; j++) {
			if (!WORDS[i + j] || WORDS[i + j].n !== parts[j]) {
				ok = false;
				break;
			}
		}
		if (ok) return useEnd ? WORDS[i + parts.length - 1].e : WORDS[i].s;
	}
	throw new Error(`cue not found: "${phrase}" in paragraph ${para}`);
}

// ---------- math ----------
export const clamp = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a: number, b: number, x: number) => a + (b - a) * x;
export const ease = (x: number) => {
	x = clamp(x);
	return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};
export const easeOut = (x: number) => 1 - Math.pow(1 - clamp(x), 3);
export const backOut = (x: number) => {
	x = clamp(x);
	const c1 = 1.9;
	const c3 = c1 + 1;
	return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};
export const prog = (t: number, a: number, d: number) => clamp((t - a) / d);

/** keyframe track: keys = [time, v1, v2, ...]; eased interpolation between keys */
export function track(t: number, keys: number[][]): number[] {
	if (t <= keys[0][0]) return keys[0].slice(1);
	for (let i = 0; i < keys.length - 1; i++) {
		const a = keys[i];
		const b = keys[i + 1];
		if (t <= b[0]) {
			const x = ease((t - a[0]) / (b[0] - a[0]));
			return a.slice(1).map((v, k) => lerp(v, b[k + 1], x));
		}
	}
	return keys[keys.length - 1].slice(1);
}

// ---------- visibility window ----------
export const Win: React.FC<{a: number; b: number; children: React.ReactNode}> = ({a, b, children}) => {
	const t = useT();
	if (t < a - 0.2 || t > b + 0.6) return null;
	return <>{children}</>;
};

// ---------- pop-in element ----------
type PopProps = {
	at: number;
	out?: number;
	x: number;
	y: number;
	rot?: number;
	bob?: number;
	anchor?: 'center' | 'bottom';
	pos?: (t: number) => [number, number];
	scale?: number;
	style?: React.CSSProperties;
	children: React.ReactNode;
	fade?: boolean;
};
export const Pop: React.FC<PopProps> = ({at, out, x, y, rot = 0, bob = 0, anchor = 'center', pos, scale = 1, style, children, fade}) => {
	const t = useT();
	const z = useZ();
	if (t < at) return null;
	if (out !== undefined && t > out + 0.35) return null;
	let s = fade ? 1 : backOut((t - at) / 0.38);
	let o = fade ? clamp((t - at) / 0.35) : clamp((t - at) / 0.08);
	if (out !== undefined && t > out) {
		const k = clamp((t - out) / 0.3);
		s *= 1 - 0.5 * k;
		o *= 1 - k;
	}
	const [px, py] = pos ? pos(t) : [x, y];
	const by = bob ? Math.sin((t - at) * 2.4) * bob : 0;
	return (
		<div
			style={{
				position: 'absolute',
				left: px,
				top: py,
				opacity: o,
				transform: `translate(-50%, ${anchor === 'bottom' ? '-100%' : '-50%'}) translateY(${by / z}px) rotate(${rot}deg) scale(${(s * scale) / z})`,
				transformOrigin: anchor === 'bottom' ? '50% 100%' : '50% 50%',
				...style,
			}}
		>
			{children}
		</div>
	);
};

// ---------- sprite (AI generated cut-outs) ----------
export const Spr: React.FC<{src: string; h: number; flip?: boolean; shadow?: boolean; style?: React.CSSProperties}> = ({src, h, flip, shadow = true, style}) => (
	<Img
		src={staticFile(`img/${src}.png`)}
		style={{
			height: h,
			display: 'block',
			transform: flip ? 'scaleX(-1)' : undefined,
			filter: shadow ? 'drop-shadow(9px 14px 7px rgba(35,22,10,.45))' : undefined,
			...style,
		}}
	/>
);

// ---------- text ----------
const shadow = '0 3px 10px rgba(0,0,0,.45), 0 1px 2px rgba(0,0,0,.4)';
/** handwritten label, revealed left-to-right like it's being written */
export const Hand: React.FC<{at: number; out?: number; x: number; y: number; text: string; size?: number; rot?: number; color?: string; dur?: number}> = ({
	at,
	out,
	x,
	y,
	text,
	size = 80,
	rot = -6,
	color = '#fff',
	dur = 0.6,
}) => {
	const t = useT();
	const z = useZ();
	if (t < at || (out !== undefined && t > out + 0.35)) return null;
	const p = easeOut((t - at) / dur);
	const o = out !== undefined && t > out ? 1 - clamp((t - out) / 0.3) : 1;
	return (
		<div
			style={{
				position: 'absolute',
				left: x,
				top: y,
				transform: `translate(-50%,-50%) rotate(${rot}deg) scale(${1 / z})`,
				fontFamily: 'Caveat',
				fontSize: size,
				color,
				whiteSpace: 'nowrap',
				textShadow: shadow,
				clipPath: `inset(-40% ${(1 - p) * 115 - 15}% -40% -15%)`,
				opacity: o,
				lineHeight: 1,
			}}
		>
			{text}
		</div>
	);
};

/** big serif title that pops in (reference: "1811", "Broadway") */
export const Serif: React.FC<{at: number; out?: number; x: number; y: number; text: string; size?: number; color?: string; rot?: number; font?: string; weight?: number; spacing?: number}> = ({
	at,
	out,
	x,
	y,
	text,
	size = 120,
	color = '#fff',
	rot = 0,
	font = 'Tiro',
	weight = 400,
	spacing = 0,
}) => (
	<Pop at={at} out={out} x={x} y={y} rot={rot}>
		<div style={{fontFamily: font, fontWeight: weight, fontSize: size, color, whiteSpace: 'nowrap', textShadow: shadow, lineHeight: 1, letterSpacing: spacing}}>{text}</div>
	</Pop>
);

/** sticker-style tag (white rounded box) */
export const Tag: React.FC<{at: number; out?: number; x: number; y: number; text: string; size?: number; bg?: string; color?: string; rot?: number}> = ({
	at,
	out,
	x,
	y,
	text,
	size = 44,
	bg = '#fff',
	color = '#1d1d1d',
	rot = 0,
}) => (
	<Pop at={at} out={out} x={x} y={y} rot={rot}>
		<div
			style={{
				fontFamily: 'Inter',
				fontWeight: 800,
				fontSize: size,
				color,
				background: bg,
				padding: `${size * 0.18}px ${size * 0.42}px`,
				borderRadius: size * 0.22,
				whiteSpace: 'nowrap',
				boxShadow: '0 8px 18px rgba(0,0,0,.35)',
				letterSpacing: 1,
			}}
		>
			{text}
		</div>
	</Pop>
);

// ---------- drawn strokes (inside an <svg>) ----------
let maskId = 0;
type DrawProps = {
	d: string;
	at: number;
	dur?: number;
	out?: number;
	color?: string;
	w?: number;
	dash?: string;
	neon?: boolean;
	flow?: number;
	opacity?: number;
};
export const Draw: React.FC<DrawProps> = ({d, at, dur = 0.8, out, color = '#fff', w = 8, dash, neon, flow, opacity = 1}) => {
	const t = useT();
	const z = useZ();
	if (t < at) return null;
	const p = ease((t - at) / dur);
	let o = opacity;
	if (out !== undefined) {
		if (t > out + 0.35) return null;
		if (t > out) o *= 1 - clamp((t - out) / 0.3);
	}
	const sw = w / z;
	if (dash || flow) {
		const id = `m${(maskId++ % 100000).toString()}`;
		const dashArr = (dash ?? '20 16')
			.split(' ')
			.map((v) => Number(v) / z)
			.join(' ');
		return (
			<g opacity={o}>
				<mask id={id} maskUnits="userSpaceOnUse" x={-20000} y={-20000} width={40000} height={40000}>
					<path d={d} pathLength={1} stroke="#fff" strokeWidth={sw * 3} fill="none" strokeDasharray={`${p} 2`} />
				</mask>
				<path
					d={d}
					stroke={color}
					strokeWidth={sw}
					fill="none"
					strokeDasharray={dashArr}
					strokeDashoffset={flow ? (-(t - at) * flow) / z : 0}
					strokeLinecap="round"
					mask={`url(#${id})`}
				/>
			</g>
		);
	}
	const da = `${p} 2`;
	return (
		<g opacity={o}>
			{neon && <path d={d} pathLength={1} stroke={color} strokeWidth={sw * 4} fill="none" strokeDasharray={da} strokeLinecap="round" strokeLinejoin="round" opacity={0.45} style={{filter: `blur(${10 / z}px)`}} />}
			<path d={d} pathLength={1} stroke={color} strokeWidth={sw} fill="none" strokeDasharray={da} strokeLinecap="round" strokeLinejoin="round" />
			{neon && <path d={d} pathLength={1} stroke="#fff" strokeWidth={sw * 0.38} fill="none" strokeDasharray={da} strokeLinecap="round" strokeLinejoin="round" />}
		</g>
	);
};

/** hand-drawn loop around a point (yellow highlight like the reference) */
export const ellipsePath = (cx: number, cy: number, rx: number, ry: number, rot = -12) => {
	const pts: string[] = [];
	const r = (rot * Math.PI) / 180;
	for (let i = 0; i <= 64; i++) {
		const a = -Math.PI * 0.6 + (i / 64) * Math.PI * 2.15;
		const k = 1 + 0.06 * Math.sin(i * 0.4) + (i / 64) * 0.08;
		const x = Math.cos(a) * rx * k;
		const y = Math.sin(a) * ry * k;
		pts.push(`${i ? 'L' : 'M'}${(cx + x * Math.cos(r) - y * Math.sin(r)).toFixed(1)} ${(cy + x * Math.sin(r) + y * Math.cos(r)).toFixed(1)}`);
	}
	return pts.join(' ');
};
export const Circle: React.FC<{at: number; out?: number; cx: number; cy: number; rx: number; ry?: number; color?: string; w?: number; rot?: number}> = ({
	at,
	out,
	cx,
	cy,
	rx,
	ry,
	color = '#ffd21f',
	w = 9,
	rot,
}) => <Draw d={ellipsePath(cx, cy, rx, ry ?? rx * 0.62, rot)} at={at} out={out} dur={0.55} color={color} w={w} />;

export const XMark: React.FC<{at: number; out?: number; cx: number; cy: number; r?: number; w?: number}> = ({at, out, cx, cy, r = 60, w = 18}) => (
	<>
		<Draw d={`M${cx - r} ${cy - r} L${cx + r} ${cy + r}`} at={at} dur={0.18} out={out} color="#e8352b" w={w} />
		<Draw d={`M${cx + r} ${cy - r} L${cx - r} ${cy + r}`} at={at + 0.15} dur={0.18} out={out} color="#e8352b" w={w} />
	</>
);
export const Check: React.FC<{at: number; out?: number; cx: number; cy: number; r?: number}> = ({at, out, cx, cy, r = 50}) => (
	<Draw d={`M${cx - r} ${cy} L${cx - r * 0.25} ${cy + r * 0.7} L${cx + r} ${cy - r * 0.8}`} at={at} dur={0.35} out={out} color="#35c46a" w={18} />
);

/** full-size svg layer; world-sized when inside the world */
export const Svg: React.FC<{w?: number; h?: number; children: React.ReactNode}> = ({w = 1080, h = 1920, children}) => (
	<svg width={w} height={h} style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}}>
		{children}
	</svg>
);

/** puff of smoke for "vanished" */
export const Poof: React.FC<{at: number; x: number; y: number; size?: number}> = ({at, x, y, size = 160}) => {
	const t = useT();
	const z = useZ();
	const k = (t - at) / 0.6;
	if (k < 0 || k > 1) return null;
	return (
		<div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) scale(${1 / z})`}}>
			{[0, 1, 2, 3, 4, 5].map((i) => {
				const a = (i / 6) * Math.PI * 2;
				const d = easeOut(k) * size * 0.6;
				return (
					<div
						key={i}
						style={{
							position: 'absolute',
							left: Math.cos(a) * d,
							top: Math.sin(a) * d,
							width: size * (0.5 + 0.4 * k),
							height: size * (0.5 + 0.4 * k),
							borderRadius: '50%',
							background: 'rgba(245,240,230,.9)',
							transform: 'translate(-50%,-50%)',
							opacity: 1 - k,
						}}
					/>
				);
			})}
		</div>
	);
};
