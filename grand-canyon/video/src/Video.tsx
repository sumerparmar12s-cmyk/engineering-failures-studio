// Grand Canyon — 1-minute explainer. Every visual and sound is cued to a spoken word via w(phrase, paragraph).
// Layout rule: all text lives between y≈330 and y≈1140 (captions sit at y≈1185) and labels never share space.
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import captions from '../captions.json';
import geo from '../geo.json';
import {clamp, Draw, ease, easeOut, END, Hand, lerp, P, PE, Pop, Serif, Spr, Svg, Tag, TCtx, track, useT, useZ, w, Win, ZCtx} from './kit';

// ======================= CUES =======================
const c1 = {see: w('usually see', 1), crack: w('giant crack', 1), arizona: w('Arizona', 1)};
const c2 = {bigger: w('much bigger', 2), miles: w('two hundred seventy-seven', 2), wide: w('eighteen miles wide', 2), deep: w('a mile deep', 2), stack: w('stack four', 2), empire: w('Empire State Buildings', 2)};
const c3 = {carved: w('carved', 3), river: w('one river', 3), colorado: w('the Colorado', 3)};
const c4 = {years: w('five to six million', 4), rose: w('slowly rose', 4), cutting: w('kept cutting', 4), layer: w('layer by layer', 4)};
const c5 = {striped: w('walls look striped', 5), top: w('at the top', 5), bottom: w('very bottom', 5), billion: w('two billion', 5)};
const c6 = {hike: w('hike down', 6), back: w('back in time', 6)};
const c7 = {today: w('Today', 7), five: w('five million people', 7), huge: w('so huge', 7), space: w('from space', 7)};

const SFX: [number, string, number][] = (
	[
		[0, 'whoosh', 0.45], [c1.crack, 'swipe', 0.45], [c1.arizona, 'pop', 0.5],
		[P[2] - 0.2, 'whoosh', 0.45], [c2.miles, 'pencil', 0.45], [c2.miles + 0.5, 'pop', 0.45], [c2.wide, 'pop', 0.45], [c2.deep - 0.3, 'whoosh', 0.45], [c2.deep, 'hit', 0.5], ...[0, 1, 2, 3].map((i) => [c2.empire + i * 0.18, 'pop2', 0.45]),
		[P[3] - 0.2, 'whoosh', 0.45], [c3.river, 'riser', 0.3], [c3.colorado, 'ding', 0.4],
		[P[4] - 0.2, 'whoosh', 0.45], [c4.years, 'pop', 0.45], [c4.rose, 'riser', 0.35], [c4.cutting, 'scrape', 0.35], [c4.layer, 'tick', 0.4], [c4.layer + 0.3, 'tick', 0.4],
		[c5.top, 'pop', 0.45], [c5.bottom, 'pop', 0.45], [c5.billion, 'boom', 0.55],
		[c6.hike, 'steps', 0.5], [c6.hike + 1.6, 'steps', 0.5], [c6.back, 'sparkle', 0.45],
		[P[7] - 0.2, 'whoosh', 0.45], [c7.five, 'pop', 0.45], [c7.huge, 'whoosh', 0.5], [c7.space, 'ding', 0.45], [c7.space + 0.6, 'boom', 0.6],
	] as [number, string, number][]
);

// ======================= MAP =======================
type L = {src: string; x: number; y: number; w: number; h: number};
const LAYERS = [...(geo.layers as L[])].sort((a, b) => Number(a.src.match(/_z(\d+)/)![1]) - Number(b.src.match(/_z(\d+)/)![1]));
const PT = geo.pts as Record<string, [number, number]>;
const RIVER = geo.river as [number, number][];
const STATES = geo.states as Record<string, string>;
const AZ_C: [number, number] = PT.lbl_az;
const CAN = PT.canyon;
const MID: [number, number] = [(PT.lees[0] + PT.grandwash[0]) / 2, (PT.lees[1] + PT.grandwash[1]) / 2 + 60];

// [t, cx, cy, zoom, rot] — zooms stay within each layer's native resolution (sharp)
const CAM: number[][] = [
	[0, PT.village[0], 13945, 5.5, 0],
	[c1.crack - 0.3, CAN[0], CAN[1], 1.0, 0],
	[c1.arizona, AZ_C[0], AZ_C[1] - 500, 0.115, 0],
	[P[2], AZ_C[0], AZ_C[1] - 500, 0.115, 0],
	[c2.bigger + 0.6, MID[0], MID[1], 0.5, 0],
	[c2.deep, MID[0], MID[1], 0.52, 0],
	[P[3], MID[0], MID[1], 0.5, 0],
	[PE[3], MID[0], MID[1], 0.55, 0],
	[P[7], PT.village[0], 13945, 5.5, 0],
	[c7.huge, PT.village[0], 13945, 4.5, 0],
	[c7.space + 0.2, 14200, 15500, 0.017, 0],
	[END + 3, 14200, 15500, 0.016, 0],
];

const World: React.FC<{cam: number[]; children?: React.ReactNode}> = ({cam, children}) => {
	const [cx, cy, z] = cam;
	return (
		<AbsoluteFill style={{background: '#0d2a4a', overflow: 'hidden'}}>
			<div style={{position: 'absolute', left: 0, top: 0, width: 10, height: 10, transformOrigin: '0 0', transform: `translate(540px,960px) scale(${z}) translate(${-cx}px,${-cy}px)`}}>
				{LAYERS.map((l) => {
					// a layer is only shown at zooms where it adds detail; it fades in, so there are no hard tile boxes
					const zl = Number(l.src.match(/_z(\d+)/)![1]);
					const th = 1 / (4 * 2 ** (10 - zl));
					const o = zl <= 4 ? 1 : clamp((z - th) / th);
					return o > 0 ? <Img key={l.src} src={staticFile(`img/${l.src}`)} style={{position: 'absolute', left: l.x, top: l.y, width: l.w, height: l.h, opacity: o}} /> : null;
				})}
				<ZCtx.Provider value={z}>
					<svg width={10} height={10} style={{position: 'absolute', overflow: 'visible'}}>
						{z < 0.2 &&
							Object.entries(STATES).map(([n, d]) => <path key={n} d={d} fill="none" stroke="#ffffff" strokeOpacity={0.55} strokeWidth={2 / z} />)}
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

const riverD = RIVER.map((p, i) => `${i ? 'L' : 'M'}${p[0]} ${p[1]}`).join(' ');

const WorldItems: React.FC = () => {
	const [lx, ly] = PT.lees;
	const [gx, gy] = PT.grandwash;
	const off = -330;
	return (
		<>
			<Win a={0} b={P[2] + 0.5}>
				<Hand at={0.3} out={c1.crack - 0.4} x={PT.village[0] - 40} y={PT.village[1] - 70} text="Grand Canyon" size={80} rot={-6} />
				<Svg w={10} h={10}>
					<Glow d={STATES.Arizona} at={c1.arizona - 0.2} out={P[2] + 0.4} color="#ff8c1a" w={7} fill="rgba(255,140,26,.12)" />
				</Svg>
				<Tag at={c1.arizona} out={P[2] + 0.3} x={AZ_C[0]} y={AZ_C[1]} text="ARIZONA" size={56} bg="#ff8c1a" color="#fff" />
				<Pop at={c1.crack} out={P[2] + 0.3} x={CAN[0]} y={CAN[1]}>
					<svg width={70} height={70} viewBox="0 0 70 70">
						<circle cx="35" cy="35" r="28" fill="none" stroke="#ffd21f" strokeWidth="7" />
					</svg>
				</Pop>
			</Win>
			<Win a={P[2]} b={PE[3]}>
				<Svg w={10} h={10}>
					<Draw d={`M${lx} ${ly + off} L ${gx} ${gy + off}`} at={c2.miles} dur={0.8} out={c2.deep} color="#ffffff" w={7} />
					<Draw d={`M${lx} ${ly + off - 40} L ${lx} ${ly + off + 40} M${gx} ${gy + off - 40} L ${gx} ${gy + off + 40}`} at={c2.miles} dur={0.3} out={c2.deep} color="#ffffff" w={7} />
					<Draw d={`M${CAN[0] - 120} ${CAN[1] - 120} L ${CAN[0] - 120} ${CAN[1] + 114}`} at={c2.wide} dur={0.4} out={c2.deep} color="#ffd21f" w={7} />
					<Glow d={riverD} at={c3.colorado - 0.3} color="#3ec7ff" w={6} />
				</Svg>
				<Tag at={c2.miles + 0.3} out={c2.deep} x={(lx + gx) / 2} y={(ly + gy) / 2 + off - 70} text="277 MILES LONG" size={52} bg="#fff" color="#14213d" />
				<Tag at={c2.wide + 0.2} out={c2.deep} x={CAN[0] - 600} y={CAN[1]} text="UP TO 18 MILES WIDE" size={44} bg="#ffd21f" color="#14213d" />
				<Tag at={c3.colorado} x={MID[0]} y={MID[1] + 330} text="COLORADO RIVER" size={52} bg="#1f8fe0" color="#fff" />
			</Win>
			<Win a={P[7]} b={END + 3}>
				{[0, 1, 2, 3, 4, 5].map((i) => (
					<Pop key={i} at={c7.five + i * 0.08} out={c7.huge} x={PT.village[0] - 60 + (i % 3) * 30} y={PT.village[1] + 30 + Math.floor(i / 3) * 26} scale={0.7}>
						<Walker c={['#ff3d6e', '#ffd21f', '#24b47e', '#7048e8', '#ff8c1a', '#1f6fe0'][i]} />
					</Pop>
				))}
				<Svg w={10} h={10}>
					<Glow d={riverD} at={c7.huge} color="#3ec7ff" w={6} />
				</Svg>
				<Pop at={c7.space - 0.2} x={CAN[0]} y={CAN[1]}>
					<svg width={90} height={90} viewBox="0 0 90 90">
						<circle cx="45" cy="45" r="36" fill="none" stroke="#ffd21f" strokeWidth="8" />
					</svg>
				</Pop>
			</Win>
		</>
	);
};

const Walker: React.FC<{c: string}> = ({c}) => (
	<svg width={50} height={90} viewBox="0 0 50 90">
		<circle cx="25" cy="18" r="14" fill="#f2c9a0" stroke="#14213d" strokeWidth="2" />
		<rect x="8" y="34" width="34" height="52" rx="14" fill={c} stroke="#14213d" strokeWidth="2" />
	</svg>
);

const Hud: React.FC = () => (
	<>
		<Win a={P[7]} b={END + 3}>
			<Tag at={c7.five + 0.3} out={c7.huge} x={540} y={420} text="≈ 5 MILLION VISITORS A YEAR" size={50} bg="#24b47e" color="#fff" />
			<Pop at={c7.space} x={790} y={470} bob={6}>
				<Spr src="astronaut" h={260} />
			</Pop>
			<Tag at={c7.space + 0.2} x={400} y={420} text="VISIBLE FROM SPACE" size={50} bg="#7048e8" color="#fff" />
			<Serif at={c7.space + 1.0} x={540} y={1060} text="GRAND CANYON" size={110} font="Inter" weight={800} />
		</Win>
	</>
);

// ======================= CROSS-SECTION (cut-away diagram) =======================
const STRATA: [string, string, number][] = [
	['Kaibab', '#ead6a4', 0.07],
	['Toroweap', '#dcbc8c', 0.06],
	['Coconino', '#f5e8c4', 0.09],
	['Hermit', '#c9603f', 0.08],
	['Supai', '#b44a33', 0.14],
	['Redwall', '#d0735a', 0.13],
	['Muav', '#9f978a', 0.08],
	['Bright Angel', '#7f9a72', 0.1],
	['Tapeats', '#8a6744', 0.07],
	['Vishnu', '#3d3b4a', 0.18],
];
const TOP = 560;
const DEPTH = 520; // rim to river, px
const BOT = TOP + DEPTH + 60;
// half-widths of the stepped canyon profile at depth fraction d
const PROFILE: [number, number][] = [
	[0, 430], [0.07, 410], [0.13, 330], [0.22, 300], [0.3, 240], [0.44, 220], [0.57, 150], [0.65, 120], [0.75, 70], [0.82, 50], [1, 18],
];
const notch = (cut: number) => {
	const pts = PROFILE.map(([d, hw]) => [d * cut, hw * (0.35 + 0.65 * cut)]);
	const L = pts.map(([d, hw]) => `${540 - hw} ${TOP + d * DEPTH}`);
	const R = [...pts].reverse().map(([d, hw]) => `${540 + hw} ${TOP + d * DEPTH}`);
	return `M${L.join(' L ')} L ${R.join(' L ')} Z`;
};
const wallPoint = (k: number): [number, number] => {
	// a point on the left wall at depth fraction k (for the hiker)
	let i = 0;
	while (i < PROFILE.length - 2 && PROFILE[i + 1][0] < k) i++;
	const [d0, h0] = PROFILE[i];
	const [d1, h1] = PROFILE[i + 1];
	const u = (k - d0) / (d1 - d0 || 1);
	return [540 - lerp(h0, h1, u) + 26, TOP + k * DEPTH];
};

const CrossSection: React.FC<{cut: number; rise: number; hl?: number; children?: React.ReactNode}> = ({cut, rise, hl = -1, children}) => {
	const id = React.useId().replace(/[^a-zA-Z0-9]/g, '');
	let y = TOP;
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#4fb6ff 0%,#bfe8ff 100%)'}}>
			<div style={{position: 'absolute', inset: 0, transform: `translateY(${(1 - rise) * 160}px)`}}>
				<svg width={1080} height={1920} style={{position: 'absolute'}}>
					<defs>
						<mask id={`cut${id}`}>
							<rect x={0} y={0} width={1080} height={1920} fill="#fff" />
							<path d={notch(cut)} fill="#000" />
						</mask>
					</defs>
					<g mask={`url(#cut${id})`}>
						{STRATA.map(([n, c, f], i) => {
							const h = f * DEPTH;
							const r = <rect key={n} x={0} y={y} width={1080} height={i === STRATA.length - 1 ? 900 : h + 1} fill={c} opacity={hl >= 0 && hl !== i ? 0.75 : 1} />;
							y += h;
							return r;
						})}
						<rect x={0} y={TOP - 8} width={1080} height={10} fill="#6b8f3a" />
					</g>
					{cut > 0.02 && <rect x={540 - 22 * (0.35 + 0.65 * cut)} y={TOP + cut * DEPTH - 12} width={44 * (0.35 + 0.65 * cut)} height={14} rx={6} fill="#2f9be8" />}
				</svg>
				{children}
			</div>
			<div style={{position: 'absolute', left: 30, top: 1130, fontFamily: 'Inter', fontWeight: 800, fontSize: 22, color: '#fff', opacity: 0.8}}>NOT TO SCALE</div>
		</AbsoluteFill>
	);
};

const Empire: React.FC<{h: number}> = ({h}) => (
	<svg width={h * 0.32} height={h} viewBox="0 0 32 100" style={{display: 'block'}}>
		<rect x="15" y="0" width="2" height="12" fill="#5c6370" />
		<rect x="12" y="12" width="8" height="10" fill="#c7ced9" stroke="#14213d" strokeWidth="1" />
		<rect x="8" y="22" width="16" height="22" fill="#d7dde6" stroke="#14213d" strokeWidth="1" />
		<rect x="3" y="44" width="26" height="56" fill="#e6eaf0" stroke="#14213d" strokeWidth="1" />
		{Array.from({length: 7}).map((_, i) => (
			<rect key={i} x="7" y={50 + i * 7} width="18" height="3" fill="#7a8aa3" />
		))}
	</svg>
);

const DeepScene: React.FC = () => {
	const t = useT();
	const ESB = DEPTH / 4.13; // 1,454 ft each vs ~6,000 ft canyon
	return (
		<CrossSection cut={1} rise={1}>
			<Svg>
				<Draw d={`M1010 ${TOP} L 1010 ${TOP + DEPTH}`} at={c2.deep} dur={0.5} color="#fff" w={6} />
				<Draw d={`M990 ${TOP} L 1030 ${TOP} M990 ${TOP + DEPTH} L 1030 ${TOP + DEPTH}`} at={c2.deep} dur={0.3} color="#fff" w={6} />
			</Svg>
			<Tag at={c2.deep + 0.3} x={880} y={TOP + DEPTH * 0.55} text="1+ MILE DEEP" size={42} bg="#14213d" color="#fff" />
			{[0, 1, 2, 3].map((i) => (
				<Pop key={i} at={c2.empire + i * 0.18} x={540} y={TOP + DEPTH - i * ESB} anchor="bottom">
					<Empire h={ESB} />
				</Pop>
			))}
			<Tag at={c2.empire + 0.8} x={540} y={420} text="4 × EMPIRE STATE BUILDING" size={46} bg="#fff" color="#14213d" />
		</CrossSection>
	);
};

const CarveScene: React.FC = () => {
	const t = useT();
	const rise = 0.15 + 0.85 * ease((t - c4.rose + 0.5) / 4);
	const cut = 0.05 + 0.95 * ease((t - P[4]) / (PE[4] - P[4] - 0.4));
	const hl = t > c4.layer ? Math.min(STRATA.length - 1, Math.floor((t - c4.layer) * 6)) : -1;
	return (
		<CrossSection cut={cut} rise={rise} hl={hl}>
			<Tag at={c4.years} x={540} y={400} text="5–6 MILLION YEARS" size={58} bg="#ff8c1a" color="#fff" />
			<Hand at={c4.rose} out={c4.cutting - 0.1} x={540} y={490} text="the land rises…" size={70} rot={-3} />
			<Hand at={c4.cutting} x={540} y={490} text="the river cuts down" size={70} rot={-3} color="#14213d" />
		</CrossSection>
	);
};

const AgeScene: React.FC = () => (
	<CrossSection cut={1} rise={1}>
		<Hand at={c5.striped} out={c5.top - 0.1} x={540} y={470} text="striped walls" size={80} rot={-3} color="#14213d" />
		<Tag at={c5.top} x={540} y={420} text="TOP ROCKS ≈ 270 MILLION YEARS" size={42} bg="#fff" color="#14213d" />
		<Svg>
			<Draw d={`M540 450 L 540 ${TOP - 4}`} at={c5.top + 0.2} dur={0.3} color="#fff" w={5} />
		</Svg>
		<Tag at={c5.bottom} x={800} y={TOP + DEPTH + 10} text="BOTTOM ≈ 2 BILLION YEARS" size={36} bg="#14213d" color="#ffd21f" />
	</CrossSection>
);

const HikeScene: React.FC = () => {
	const t = useT();
	const k = ease(clamp((t - c6.hike + 0.2) / 3.4));
	const [x, y] = wallPoint(k * 0.98);
	const zig = Math.sin(k * Math.PI * 6) * 14;
	const myr = lerp(270, 2000, k);
	const label = myr >= 1000 ? `${(myr / 1000).toFixed(1)} BILLION YEARS AGO` : `${Math.round(myr / 10) * 10} MILLION YEARS AGO`;
	return (
		<CrossSection cut={1} rise={1}>
			{t >= c6.hike - 0.2 && (
				<div style={{position: 'absolute', left: x + zig, top: y, transform: 'translate(-50%,-100%)'}}>
					<Spr src="hiker" h={130} />
				</div>
			)}
			{t >= c6.hike && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 390, display: 'flex', justifyContent: 'center'}}>
					<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 52, color: '#fff', background: '#7048e8', padding: '8px 26px', borderRadius: 14, boxShadow: '0 6px 0 rgba(20,30,60,.25)'}}>{label}</div>
				</div>
			)}
			<Hand at={c6.back} x={760} y={490} text="back in time…" size={72} rot={-4} color="#14213d" />
		</CrossSection>
	);
};

type Stage = {a: number; b: number; el: React.ReactNode};
const STAGES: Stage[] = [
	{a: c2.deep - 0.2, b: PE[2] + 0.2, el: <DeepScene />},
	{a: P[4] - 0.2, b: c5.striped - 0.3, el: <CarveScene />},
	{a: c5.striped - 0.3, b: PE[5] + 0.2, el: <AgeScene />},
	{a: P[6] - 0.1, b: PE[6] + 0.2, el: <HikeScene />},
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

export const GrandCanyon: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const ops = STAGES.map((_, i) => stageOpacity(i, t));
	const covered = ops.some((o) => o >= 1);
	const fadeOut = 1 - clamp((t - END - 2.3) / 0.6);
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
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.14 * (1 - clamp((f / fps - END) / 1.4))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(6 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</TCtx.Provider>
	);
};
