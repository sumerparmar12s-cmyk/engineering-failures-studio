// Death Valley & Mount Whitney — 1-minute explainer. Every visual and sound is cued to a spoken word via w(phrase, paragraph).
// Layout rule: text lives between y≈330 and y≈1140 (captions at y≈1185); labels never overlap.
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import captions from '../captions.json';
import geo from '../geo.json';
import {clamp, Draw, ease, easeOut, END, Hand, lerp, P, PE, Pop, Serif, Spr, Svg, Tag, TCtx, track, useT, useZ, w, Win, ZCtx} from './kit';

// ======================= CUES =======================
const c1 = {highest: w('highest', 1), lowest: w('lowest', 1), miles: w('eighty-five miles', 1)};
const c2 = {whitney: w('Mount Whitney', 2), feet: w('fourteen thousand', 2), badwater: w('Badwater Basin', 2), below: w('below sea level', 2), lowest: w('lowest point', 2)};
const c3 = {dry: w('so dry', 3), hottest: w('hottest air temperature', 3), deg: w('one hundred thirty-four', 3), year: w('1913', 3)};
const c4 = {racetrack: w('Racetrack Playa', 4), rocks: w('heavy rocks', 4), move: w('move all by themselves', 4), trails: w('long trails', 4)};
const c5 = {why: w('no one knew why', 5), y2014: w('2014', 5), caught: w('caught them moving', 5), ice: w('thin sheets of ice', 5), winds: w('gentle winds', 5)};
const c6 = {top: w('From the top', 6), bottom: w('to the bottom', 6), miles: w('eighty-five miles', 6)};

const SFX: [number, string, number][] = [
	[0, 'whoosh', 0.45], [c1.highest, 'pop', 0.5], [c1.lowest, 'pop', 0.5], [c1.miles, 'pencil', 0.45],
	[c2.whitney - 0.3, 'whoosh', 0.45], [c2.feet, 'ding', 0.4], [c2.badwater - 0.4, 'whoosh', 0.45], [c2.below, 'hit', 0.5], [c2.lowest - 0.2, 'whoosh', 0.4],
	[P[3] - 0.2, 'whoosh', 0.45], [c3.hottest, 'riser', 0.35], [c3.deg, 'hit', 0.6], [c3.year, 'pop', 0.45],
	[P[4] - 0.2, 'whoosh', 0.45], [c4.racetrack, 'pop', 0.45], [c4.move, 'scrape', 0.45], [c4.trails, 'scrape', 0.35],
	[c5.why, 'boom', 0.5], [c5.y2014, 'pop', 0.5], [c5.caught, 'click', 0.7], [c5.ice, 'sparkle', 0.45], [c5.winds, 'whoosh', 0.5], [c5.winds + 0.8, 'scrape', 0.4],
	[P[6] - 0.2, 'whoosh', 0.5], [c6.miles, 'boom', 0.6],
];

// ======================= MAP =======================
type L = {src: string; x: number; y: number; w: number; h: number};
const zOf = (l: L) => Number(l.src.match(/_z(\d+)/)![1]);
const LAYERS = [...(geo.layers as L[])].sort((a, b) => zOf(a) - zOf(b));
const PT = geo.pts as Record<string, [number, number]>;
const STATES = geo.states as Record<string, string>;
const WH = PT.whitney;
const BW = PT.badwater;
const RT = PT.racetrack;
const MID: [number, number] = [(WH[0] + BW[0]) / 2, (WH[1] + BW[1]) / 2];
const CA: [number, number] = [8100, 13700];

const CAM: number[][] = [
	[0, CA[0], CA[1], 0.075, 0],
	[c1.lowest + 0.4, CA[0] + 300, CA[1] - 80, 0.11, 0],
	[c1.miles, MID[0], MID[1] + 40, 0.42, 0],
	[P[2], MID[0], MID[1] + 40, 0.45, 0],
	[c2.whitney + 0.6, WH[0], WH[1] + 20, 3.4, 0],
	[c2.badwater - 0.9, WH[0], WH[1] + 20, 3.6, 0],
	[c2.badwater - 0.2, MID[0], MID[1], 0.45, 0],
	[c2.badwater + 0.5, BW[0], BW[1] - 10, 5.5, 0],
	[c2.lowest, BW[0], BW[1] - 10, 6.2, 0],
	[P[4], RT[0], RT[1], 0.5, 0],
	[c4.racetrack + 0.2, RT[0], RT[1], 9, 0],
	[c4.rocks, RT[0], RT[1], 10, 0],
	[P[6], MID[0], MID[1] + 40, 0.44, 0],
	[END + 3, MID[0], MID[1] + 40, 0.42, 0],
];

const World: React.FC<{cam: number[]; children?: React.ReactNode}> = ({cam, children}) => {
	const [cx, cy, z] = cam;
	return (
		<AbsoluteFill style={{background: '#0d2a4a', overflow: 'hidden'}}>
			<div style={{position: 'absolute', left: 0, top: 0, width: 10, height: 10, transformOrigin: '0 0', transform: `translate(540px,960px) scale(${z}) translate(${-cx}px,${-cy}px)`}}>
				{LAYERS.map((l) => {
					// a layer only shows at zooms where it adds detail, fading in (no hard tile boxes, never upscaled)
					const zl = zOf(l);
					const th = 1 / (4 * 2 ** (10 - zl));
					const o = zl <= 5 ? 1 : clamp((z - th) / th);
					return o > 0 ? <Img key={l.src} src={staticFile(`img/${l.src}`)} style={{position: 'absolute', left: l.x, top: l.y, width: l.w, height: l.h, opacity: o}} /> : null;
				})}
				<ZCtx.Provider value={z}>
					<svg width={10} height={10} style={{position: 'absolute', overflow: 'visible'}}>
						{z < 0.2 && Object.entries(STATES).map(([n, d]) => <path key={n} d={d} fill="none" stroke="#ffffff" strokeOpacity={0.5} strokeWidth={2 / z} />)}
					</svg>
					{children}
				</ZCtx.Provider>
			</div>
		</AbsoluteFill>
	);
};

const Glow: React.FC<{d: string; at: number; out?: number; color: string; w?: number; fill?: string}> = ({d, at, out, color, w: sw = 6, fill}) => {
	const t = useT();
	const z = useZ();
	if (t < at || (out !== undefined && t > out + 0.3)) return null;
	const o = clamp((t - at) / 0.4) * (out !== undefined && t > out ? 1 - clamp((t - out) / 0.3) : 1);
	return (
		<g opacity={o}>
			{fill && <path d={d} fill={fill} />}
			<path d={d} fill="none" stroke={color} strokeWidth={(sw * 3) / z} opacity={0.35} />
			<path d={d} fill="none" stroke={color} strokeWidth={sw / z} />
		</g>
	);
};

/** map pin + coloured label, counter-scaled to stay screen-sized */
const Pin: React.FC<{x: number; y: number; at: number; out?: number; label: string; color: string; side?: 'left' | 'right'}> = ({x, y, at, out, label, color, side = 'right'}) => {
	const t = useT();
	const z = useZ();
	if (t < at || (out !== undefined && t > out + 0.3)) return null;
	const k = easeOut((t - at) / 0.3);
	const o = out !== undefined && t > out ? 1 - clamp((t - out) / 0.3) : 1;
	return (
		<div style={{position: 'absolute', left: x, top: y, transform: `scale(${1 / z})`, transformOrigin: '0 0', opacity: o}}>
			<svg width={56} height={74} viewBox="0 0 60 80" style={{position: 'absolute', left: -28, top: -72 * k, filter: 'drop-shadow(3px 5px 0 rgba(20,30,60,.35))'}}>
				<path d="M30 78 C 30 78 4 46 4 28 A 26 26 0 1 1 56 28 C 56 46 30 78 30 78 Z" fill={color} stroke="#fff" strokeWidth="4" />
				<circle cx="30" cy="28" r="10" fill="#fff" />
			</svg>
			<div style={{position: 'absolute', top: -66, [side === 'right' ? 'left' : 'right']: 36, background: color, color: '#fff', fontFamily: 'Inter', fontWeight: 800, fontSize: 40, padding: '4px 16px', borderRadius: 12, whiteSpace: 'nowrap', boxShadow: '0 6px 0 rgba(20,30,60,.3)', opacity: clamp((t - at - 0.1) / 0.2)}}>
				{label}
			</div>
		</div>
	);
};

const WorldItems: React.FC = () => (
	<>
		<Win a={0} b={PE[1] + 0.5}>
			<Svg w={10} h={10}>
				<Glow d={STATES.California} at={0.2} out={c1.miles - 0.2} color="#ff8c1a" w={7} fill="rgba(255,140,26,.1)" />
			</Svg>
			<Tag at={0.3} out={c1.highest - 0.1} x={CA[0] - 900} y={CA[1] - 2600} text="CALIFORNIA" size={60} bg="#ff8c1a" color="#fff" />
		</Win>
		<Win a={0} b={P[2] + 0.4}>
			<Pin x={WH[0]} y={WH[1]} at={c1.highest} out={P[2] + 0.2} label="HIGHEST" color="#e8352b" side="left" />
			<Pin x={BW[0]} y={BW[1]} at={c1.lowest} out={P[2] + 0.2} label="LOWEST" color="#1f6fe0" />
		</Win>
		<Win a={c1.miles} b={END + 3}>
			<Svg w={10} h={10}>
				<Draw d={`M${WH[0]} ${WH[1]} L ${BW[0]} ${BW[1]}`} at={c1.miles} dur={0.9} out={c2.whitney - 0.3} color="#ffffff" w={8} dash="22 14" />
				<Draw d={`M${WH[0]} ${WH[1]} L ${BW[0]} ${BW[1]}`} at={P[6]} dur={1.4} color="#ffd21f" w={9} dash="22 14" />
			</Svg>
			<Tag at={c1.miles + 0.4} out={c2.whitney - 0.3} x={MID[0] + 60} y={MID[1] + 260} text="≈ 85 MILES" size={64} bg="#fff" color="#14213d" />
		</Win>
		<Win a={P[2]} b={c2.lowest + 0.5}>
			<Pin x={WH[0]} y={WH[1]} at={c2.whitney + 0.3} out={c2.badwater - 0.9} label="MOUNT WHITNEY" color="#e8352b" />
			<Pin x={BW[0]} y={BW[1]} at={c2.badwater + 0.3} label="BADWATER BASIN" color="#1f6fe0" side="left" />
		</Win>
		<Win a={P[4]} b={c4.rocks + 0.5}>
			<Pin x={RT[0]} y={RT[1]} at={c4.racetrack} label="RACETRACK PLAYA" color="#7048e8" />
		</Win>
		<Win a={P[6]} b={END + 3}>
			<Pin x={WH[0]} y={WH[1]} at={P[6] + 0.1} label="14,505 FT" color="#e8352b" side="left" />
			<Pin x={BW[0]} y={BW[1]} at={c6.bottom} label="−282 FT" color="#1f6fe0" />
			<Tag at={c6.miles} x={MID[0] + 60} y={MID[1] + 260} text="JUST 85 MILES" size={64} bg="#ffd21f" color="#14213d" />
		</Win>
	</>
);

const Hud: React.FC = () => (
	<>
		<Win a={P[2]} b={c2.lowest + 0.5}>
			<Tag at={c2.feet} out={c2.badwater - 0.9} x={540} y={420} text="14,505 FT ABOVE SEA LEVEL" size={48} bg="#e8352b" color="#fff" />
			<Tag at={c2.below} x={540} y={420} text="282 FT BELOW SEA LEVEL" size={48} bg="#1f6fe0" color="#fff" />
		</Win>
		<Win a={P[6]} b={END + 3}>
			<Serif at={c6.miles + 0.8} x={540} y={420} text="DEATH VALLEY" size={100} font="Inter" weight={800} />
		</Win>
	</>
);

// ======================= STAGES =======================
// Elevation profile: Mt. Whitney -> Owens Valley -> Inyo Mts -> Panamint Valley -> Panamint Range -> Badwater
const PROF: [number, number][] = [
	[0, 14505], [3, 11000], [8, 5000], [13, 3700], [22, 3600], [30, 9500], [36, 5000], [44, 1500], [52, 2500], [60, 8000], [66, 11049], [74, 5000], [80, 800], [85, -282],
];
const px = (mi: number) => 110 + (mi / 85) * 860;
const py = (ft: number) => 960 - (Math.max(ft, -1400) / 15000) * 520 - (ft < 0 ? 30 : 0);
const ProfileScene: React.FC = () => {
	const t = useT();
	const k = ease(clamp((t - (c2.lowest - 0.3)) / 1.0));
	const line = PROF.map(([m, f], i) => `${i ? 'L' : 'M'}${px(m)} ${py(f)}`).join(' ');
	const area = `${line} L ${px(85)} 1110 L ${px(0)} 1110 Z`;
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#4fb6ff 0%,#c6ecff 100%)'}}>
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				<defs>
					<linearGradient id="earth" x1="0" y1="0" x2="0" y2="1">
						<stop offset="0" stopColor="#f2f2f2" />
						<stop offset="0.12" stopColor="#c58f5a" />
						<stop offset="0.6" stopColor="#d9a065" />
						<stop offset="1" stopColor="#a4693c" />
					</linearGradient>
					<clipPath id="reveal">
						<rect x={0} y={0} width={110 + 900 * k} height={1920} />
					</clipPath>
				</defs>
				<g clipPath="url(#reveal)">
					<path d={area} fill="url(#earth)" />
					<path d={line} fill="none" stroke="#14213d" strokeWidth={5} strokeLinejoin="round" />
				</g>
				<line x1={60} x2={1020} y1={960} y2={960} stroke="#1f6fe0" strokeWidth={5} strokeDasharray="18 12" />
			</svg>
			<Tag at={c2.lowest - 0.2} x={300} y={370} text="MT. WHITNEY · 14,505 FT" size={40} bg="#e8352b" color="#fff" />
			<Tag at={c2.lowest + 0.6} x={800} y={1050} text="BADWATER · −282 FT" size={40} bg="#1f6fe0" color="#fff" />
			<Tag at={c2.lowest + 0.3} x={560} y={900} text="SEA LEVEL" size={30} bg="#fff" color="#1f6fe0" />
			<Tag at={c2.lowest + 1.0} x={540} y={470} text="LOWEST POINT IN NORTH AMERICA" size={40} bg="#14213d" color="#fff" />
			<div style={{position: 'absolute', left: 30, top: 1130, fontFamily: 'Inter', fontWeight: 800, fontSize: 22, color: '#14213d', opacity: 0.7}}>NOT TO SCALE</div>
		</AbsoluteFill>
	);
};

const HeatScene: React.FC = () => {
	const t = useT();
	const temp = lerp(70, 134, ease(clamp((t - c3.hottest) / Math.max(0.5, c3.deg - c3.hottest + 0.4))));
	const lvl = (temp - 40) / 110;
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#ff7a18 0%,#ffb347 60%,#ffd98a 100%)'}}>
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				<g transform={`rotate(${t * 12} 860 760)`}>
					{Array.from({length: 12}).map((_, i) => (
						<rect key={i} x={855} y={640} width={10} height={40} rx={5} fill="#fff3b0" transform={`rotate(${i * 30} 860 760)`} />
					))}
				</g>
				<circle cx={860} cy={760} r={70} fill="#ffe14d" stroke="#fff3b0" strokeWidth={8} />
				{/* thermometer */}
				<rect x={240} y={420} width={80} height={560} rx={40} fill="#fff" stroke="#14213d" strokeWidth={6} />
				<circle cx={280} cy={1010} r={80} fill="#fff" stroke="#14213d" strokeWidth={6} />
				<circle cx={280} cy={1010} r={62} fill="#e8352b" />
				<rect x={258} y={990 - 540 * lvl} width={44} height={540 * lvl + 20} rx={22} fill="#e8352b" />
				{[60, 80, 100, 120, 140].map((v) => (
					<g key={v}>
						<line x1={320} x2={345} y1={990 - 540 * ((v - 40) / 110)} y2={990 - 540 * ((v - 40) / 110)} stroke="#14213d" strokeWidth={4} />
					</g>
				))}
			</svg>
			{t > c3.hottest - 0.1 && (
				<div style={{position: 'absolute', left: 390, top: 990 - 540 * lvl - 20, fontFamily: 'Inter', fontWeight: 800, fontSize: 110, color: '#fff', textShadow: '0 6px 0 rgba(120,30,0,.35)'}}>{Math.round(temp)}°F</div>
			)}
			<Hand at={c3.dry} out={c3.hottest - 0.1} x={540} y={600} text="so low, so dry…" size={84} rot={-4} />
			<Tag at={c3.hottest} x={540} y={340} text="HOTTEST EVER MEASURED ON EARTH" size={40} bg="#14213d" color="#fff" />
			<Serif at={c3.year} x={700} y={1060} text="1913" size={120} font="Inter" weight={800} />
		</AbsoluteFill>
	);
};

// cracked-mud playa with sliding rocks
const CRACKS = (() => {
	const out: string[] = [];
	let s = 7;
	const r = () => ((s = (s * 9301 + 49297) % 233280) / 233280);
	for (let gy = 0; gy < 9; gy++)
		for (let gx = 0; gx < 6; gx++) {
			const x = gx * 190 + r() * 60;
			const y = 300 + gy * 110 + r() * 40;
			out.push(`M${x} ${y} l ${60 + r() * 80} ${r() * 40 - 20} l ${r() * 30} ${70 + r() * 40} M${x} ${y} l ${r() * 30 - 15} ${80 + r() * 30}`);
		}
	return out.join(' ');
})();
const ROCKS: [number, number, number, number, number][] = [
	// x, y, size, dx, dy (how far it slides)
	[260, 560, 70, 120, 90], [560, 700, 90, 140, 70], [820, 520, 60, 100, 110], [380, 900, 80, 150, 60], [760, 930, 65, 110, 80],
];
const PlayaScene: React.FC = () => {
	const t = useT();
	const slide1 = ease(clamp((t - c4.move) / 2.5)) * 0.6;
	const slide2 = ease(clamp((t - c5.winds) / 2.2)) * 0.4;
	const k = slide1 + slide2;
	const ice = clamp((t - c5.ice) / 0.6);
	const wind = clamp((t - c5.winds) / 0.4);
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#e9d3a6 0%,#d9bd8a 100%)'}}>
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				<path d={CRACKS} stroke="#b89a68" strokeWidth={4} fill="none" strokeLinecap="round" />
				{ice > 0 &&
					[
						[120, 470, 420, 240], [520, 620, 460, 260], [180, 820, 520, 230], [640, 860, 380, 220],
					].map(([x, y, w2, h], i) => <rect key={i} x={x} y={y} width={w2} height={h} rx={30} fill="#bfe6ff" opacity={0.55 * ice} stroke="#ffffff" strokeWidth={4} strokeOpacity={ice} />)}
				{ROCKS.map(([x, y, s, dx, dy], i) => (
					<g key={i}>
						<line x1={x - dx * 1.4} y1={y - dy * 1.4} x2={x + dx * k} y2={y + dy * k} stroke="#9c7f52" strokeWidth={s * 0.35} strokeLinecap="round" opacity={clamp((t - c4.trails + 1) / 0.6)} />
						<ellipse cx={x + dx * k + 8} cy={y + dy * k + 10} rx={s * 0.55} ry={s * 0.35} fill="rgba(60,40,20,.3)" />
						<path d={`M${x + dx * k - s * 0.5} ${y + dy * k} q ${s * 0.1} ${-s * 0.45} ${s * 0.5} ${-s * 0.42} q ${s * 0.45} ${0} ${s * 0.5} ${s * 0.4} q ${-s * 0.1} ${s * 0.3} ${-s * 0.5} ${s * 0.3} q ${-s * 0.4} 0 ${-s * 0.5} ${-s * 0.28} Z`} fill="#6f6a66" stroke="#3f3b38" strokeWidth={3} />
					</g>
				))}
				{wind > 0 &&
					[0, 1, 2].map((i) => {
						const x0 = ((t - c5.winds) * 260 + i * 330) % 1200 - 200;
						return <path key={i} d={`M${x0} ${360 + i * 50} q 60 -30 120 0 t 120 0`} stroke="#fff" strokeWidth={8} fill="none" strokeLinecap="round" opacity={wind} />;
					})}
			</svg>
			<Tag at={c4.racetrack - 0.2} out={c5.y2014 - 0.1} x={540} y={420} text="RACETRACK PLAYA" size={52} bg="#7048e8" color="#fff" />
			<Pop at={c5.why} out={c5.y2014 - 0.1} x={540} y={760}>
				<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 300, color: '#ffd21f', WebkitTextStroke: '8px #14213d', lineHeight: 1}}>?</div>
			</Pop>
			<Tag at={c5.y2014} x={380} y={420} text="2014" size={64} bg="#14213d" color="#fff" />
			<Pop at={c5.caught} x={720} y={420}>
				<svg width={120} height={90} viewBox="0 0 120 90">
					<rect x="6" y="18" width="108" height="66" rx="12" fill="#14213d" />
					<rect x="38" y="6" width="40" height="18" rx="5" fill="#14213d" />
					<circle cx="60" cy="51" r="22" fill="#5aa7ff" stroke="#fff" strokeWidth="5" />
				</svg>
			</Pop>
			<Tag at={c5.ice + 0.3} x={540} y={1110} text="THIN ICE + GENTLE WIND" size={46} bg="#1f8fe0" color="#fff" />
		</AbsoluteFill>
	);
};

type Stage = {a: number; b: number; el: React.ReactNode};
const STAGES: Stage[] = [
	{a: c2.lowest - 0.4, b: PE[2] + 0.2, el: <ProfileScene />},
	{a: P[3] - 0.2, b: PE[3] + 0.2, el: <HeatScene />},
	{a: c4.rocks - 0.2, b: PE[5] + 0.2, el: <PlayaScene />},
];
const stageOpacity = (i: number, t: number) => {
	const s = STAGES[i];
	const next = STAGES[i + 1];
	if (t < s.a) return 0;
	const fin = clamp((t - s.a) / 0.3);
	if (t <= s.b) return fin;
	if (next && Math.abs(next.a - s.b) < 0.35) return t < next.a + 0.35 ? 1 : 0;
	return 1 - clamp((t - s.b) / 0.3);
};

const Captions: React.FC = () => {
	const t = useT();
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center', opacity: clamp((t - c.s) / 0.12)}}>
			<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 52, color: '#fff', background: 'rgba(15,20,40,.55)', padding: '6px 22px', borderRadius: 16}}>{c.t}</div>
		</div>
	);
};

export const DeathValley: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const ops = STAGES.map((_, i) => stageOpacity(i, t));
	const covered = ops.some((o) => o >= 1);
	const fadeOut = 1 - clamp((t - END - 1.3) / 0.6);
	return (
		<TCtx.Provider value={t}>
			<AbsoluteFill style={{background: '#000'}}>
				<AbsoluteFill style={{opacity: fadeOut}}>
					{!covered && (
						<>
							<World cam={track(t, CAM)}>
								<WorldItems />
							</World>
							<Hud />
						</>
					)}
					{STAGES.map((s, i) => (ops[i] > 0 ? <AbsoluteFill key={i} style={{opacity: ops[i]}}>{s.el}</AbsoluteFill> : null))}
					<Captions />
				</AbsoluteFill>
			</AbsoluteFill>
			<Audio src={staticFile('voiceover.mp3')} />
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.14 * (1 - clamp((f / fps - END) / 2.5))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(6 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</TCtx.Provider>
	);
};
