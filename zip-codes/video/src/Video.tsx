// How ZIP Codes Work — 1:06 explainer in a "postal" visual language: airmail border, postmark transitions,
// label-tape captions, a fully vector map (always sharp). Every visual and sound is cued to a spoken word via w(phrase, paragraph).
// Layout rule: text lives between y≈330 and y≈1140 (captions at y≈1185); labels never overlap.
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import captions from '../captions.json';
import MAP from '../zipmap.json';
import {clamp, ease, easeOut, END, lerp, P, PE, Pop, Spr, TCtx, useT, w} from './kit';

// ======================= CUES =======================
const c1 = {zip: w('Your ZIP code', 1), five: w('five digits', 1), tells: w('tells the mail', 1), go: w('where to go', 1)};
const c2 = {y1963: w('Before 1963', 2), hand: w('sorted by hand', 2), drowning: w('drowning', 2), introduced: w('introduced the ZIP code', 2), zone: w('Zone Improvement Plan', 2), improvement: w('Improvement', 2), plan: w('Plan', 2)};
const c3 = {first: w('first digit', 3), ten: w('ten big regions', 3), zero: w('zero in the Northeast', 3), nine: w('nine on the West Coast', 3), boston: w('Boston', 3), la: w('Los Angeles', 3)};
const c4 = {next: w('next two digits', 4), sorting: w('central sorting facility', 4), last: w('last two', 4), local: w('local post office', 4)};
const c5 = {famous: w('are famous', 5), wh: w('Two-oh-five-hundred', 5), house: w('White House', 5), santaZip: w('one-two-three-four-five', 5), company: w('a company in New York', 5), santa: w('Santa', 5)};
const c6 = {today: w('Today', 6), k41: w('forty-one thousand', 6), handles: w('handles over', 6), million: w('three hundred million', 6), day: w('every single day', 6)};
const c7 = {all: w('All of it', 7), five: w('five little numbers', 7)};

// ======================= PALETTE =======================
const DIG = ['#ff4d6d', '#ff8c1a', '#f7c600', '#3fbf6f', '#18b5a8', '#3a86ff', '#8338ec', '#c77dff', '#f15bb5', '#00a6ed'];
const INK = '#16213e';
const NAVY = '#1d3a8a';
const RED = '#d62839';

// ======================= SOUND =======================
const SFX: [number, string, number][] = [
	[0, 'whoosh', 0.4], [c1.zip, 'pop', 0.45], ...[0, 1, 2, 3, 4].map((i) => [c1.five + i * 0.12, 'pop2', 0.4] as [number, string, number]), [c1.go, 'whoosh', 0.55],
	[c2.y1963 - 0.15, 'stamp', 0.75], [c2.hand, 'page', 0.5], [c2.hand + 0.4, 'page', 0.5], [c2.drowning, 'riser', 0.35], [c2.introduced, 'stamp', 0.8], [c2.zone, 'pop', 0.45], [c2.improvement, 'pop', 0.45], [c2.plan, 'pop', 0.45],
	[P[3] - 0.15, 'stamp', 0.7], ...Array.from({length: 10}, (_, i) => [c3.ten + 0.1 + i * 0.13, 'pop2', 0.35] as [number, string, number]), [c3.zero, 'ding', 0.35], [c3.nine, 'ding', 0.35], [c3.boston, 'pop', 0.5], [c3.la, 'pop', 0.5],
	[P[4] - 0.15, 'whoosh', 0.45], [c4.next, 'pop', 0.45], [c4.sorting, 'engine', 0.35], [c4.last, 'pop', 0.45], [c4.local, 'steps', 0.45],
	[P[5] - 0.15, 'stamp', 0.7], [c5.wh, 'pop', 0.5], [c5.house, 'ding', 0.4], [c5.santaZip, 'pop', 0.5], [c5.santa, 'sparkle', 0.5],
	[P[6] - 0.15, 'stamp', 0.7], [c6.k41, 'pop', 0.45], [c6.million, 'riser', 0.35], [c6.day, 'ding', 0.4],
	[c7.all - 0.1, 'whoosh', 0.45], [c7.five, 'stamp', 0.8],
];

// ======================= SHARED PIECES =======================
const PAPER = 'radial-gradient(circle at 50% 40%, #fffaf0 0%, #f6ecd8 70%, #ecdcbc 100%)';

/** red/blue airmail stripes around the whole frame */
const AirmailBorder: React.FC = () => {
	const stripe = `repeating-linear-gradient(45deg, ${RED} 0 34px, #fffaf0 34px 50px, ${NAVY} 50px 84px, #fffaf0 84px 100px)`;
	const b = 22;
	return (
		<>
			<div style={{position: 'absolute', left: 0, top: 0, right: 0, height: b, background: stripe}} />
			<div style={{position: 'absolute', left: 0, bottom: 0, right: 0, height: b, background: stripe}} />
			<div style={{position: 'absolute', left: 0, top: 0, bottom: 0, width: b, background: stripe}} />
			<div style={{position: 'absolute', right: 0, top: 0, bottom: 0, width: b, background: stripe}} />
		</>
	);
};

/** postmark that slams onto the screen at scene changes */
const Postmark: React.FC<{at: number; text: string; sub?: string; color?: string}> = ({at, text, sub = 'U.S. MAIL', color = NAVY}) => {
	const t = useT();
	const k = (t - at) / 0.9;
	if (k < 0 || k > 1) return null;
	const s = k < 0.15 ? lerp(1.8, 1, easeOut(k / 0.15)) : 1;
	const o = k < 0.6 ? 1 : 1 - (k - 0.6) / 0.4;
	return (
		<div style={{position: 'absolute', left: 540, top: 760, transform: `translate(-50%,-50%) scale(${s}) rotate(-12deg)`, opacity: o, zIndex: 50}}>
			<svg width={620} height={420} viewBox="0 0 620 420" style={{overflow: 'visible'}}>
				<circle cx="210" cy="210" r="190" fill="rgba(255,250,240,.92)" stroke={color} strokeWidth="12" />
				<circle cx="210" cy="210" r="150" fill="none" stroke={color} strokeWidth="5" />
				<text x="210" y="225" textAnchor="middle" fontFamily="Inter" fontWeight={800} fontSize={text.length > 6 ? 58 : 86} fill={color}>
					{text}
				</text>
				<text x="210" y="110" textAnchor="middle" fontFamily="Inter" fontWeight={800} fontSize={30} fill={color} letterSpacing={4}>
					{sub}
				</text>
				{[0, 1, 2, 3, 4].map((i) => (
					<path key={i} d={`M400 ${130 + i * 40} q 40 -22 80 0 t 80 0 t 80 0`} stroke={color} strokeWidth="9" fill="none" />
				))}
			</svg>
		</div>
	);
};

/** big digit tiles: 5 boxes, coloured by map region colour; hl = indexes highlighted */
const ZipTiles: React.FC<{zip: string; at: number; y: number; size?: number; hl?: number[]; dim?: number[]}> = ({zip, at, y, size = 150, hl = [], dim = []}) => {
	const t = useT();
	const gap = 14;
	const W = zip.length * size + (zip.length - 1) * gap;
	return (
		<div style={{position: 'absolute', left: 540 - W / 2, top: y - size / 2, display: 'flex', gap}}>
			{zip.split('').map((d, i) => {
				const k = clamp((t - at - i * 0.12) / 0.3);
				const lift = hl.includes(i) ? -16 : 0;
				return (
					<div
						key={i}
						style={{
							width: size,
							height: size * 1.15,
							borderRadius: 18,
							background: dim.includes(i) ? '#d9d2c3' : DIG[Number(d)],
							border: `6px solid ${INK}`,
							boxShadow: `0 10px 0 ${INK}`,
							display: 'flex',
							alignItems: 'center',
							justifyContent: 'center',
							fontFamily: 'Inter',
							fontWeight: 800,
							fontSize: size * 0.72,
							color: '#fff',
							WebkitTextStroke: `${size / 30}px ${INK}`,
							transform: `translateY(${(1 - easeOut(k)) * 80 + lift}px) scale(${0.6 + 0.4 * easeOut(k)})`,
							opacity: k,
						}}
					>
						{d}
					</div>
				);
			})}
		</div>
	);
};

const Label: React.FC<{at: number; out?: number; x: number; y: number; text: string; bg?: string; color?: string; size?: number; rot?: number}> = ({at, out, x, y, text, bg = INK, color = '#fff', size = 46, rot = 0}) => (
	<Pop at={at} out={out} x={x} y={y} rot={rot}>
		<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: size, color, background: bg, padding: `${size * 0.16}px ${size * 0.45}px`, borderRadius: size * 0.25, whiteSpace: 'nowrap', border: `4px solid ${INK}`, boxShadow: `0 6px 0 ${INK}`}}>{text}</div>
	</Pop>
);

const Envelope: React.FC<{w?: number; lines?: string[]; zip?: string; zipColor?: boolean; to?: string}> = ({w: W = 760, lines = ['JANE DOE', '123 MAPLE STREET', 'SPRINGFIELD, IL'], zip = '62704', zipColor = true, to}) => (
	<div style={{width: W, height: W * 0.56, position: 'relative', background: '#fffdf7', borderRadius: 14, border: `5px solid ${INK}`, boxShadow: `0 12px 0 rgba(22,33,62,.35)`, overflow: 'hidden'}}>
		<div style={{position: 'absolute', inset: 0, border: '16px solid transparent', borderImage: `repeating-linear-gradient(45deg, ${RED} 0 22px, #fffdf7 22px 32px, ${NAVY} 32px 54px, #fffdf7 54px 64px) 16`}} />
		<div style={{position: 'absolute', right: 40, top: 38, width: W * 0.15, height: W * 0.18, background: DIG[3], border: `4px dashed #fff`, outline: `4px solid ${INK}`, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: W * 0.045, color: '#fff'}}>USA</div>
		<div style={{position: 'absolute', left: W * 0.2, top: W * 0.22, fontFamily: 'Caveat', fontSize: W * 0.07, color: INK, lineHeight: 1.05}}>
			{to && <div style={{color: RED}}>{to}</div>}
			{lines.map((l) => (
				<div key={l}>{l}</div>
			))}
			<div style={{marginTop: 4}}>
				{zip.split('').map((d, i) => (
					<span key={i} style={{color: zipColor ? DIG[Number(d)] : INK, fontWeight: 700, WebkitTextStroke: zipColor ? `1px ${INK}` : undefined}}>
						{d}
					</span>
				))}
			</div>
		</div>
	</div>
);

// ======================= SCENES =======================
const HookScene: React.FC = () => {
	const t = useT();
	const fly = clamp((t - c1.go) / 0.6);
	const zoomZip = clamp((t - c1.zip) / 0.5);
	return (
		<AbsoluteFill style={{background: PAPER}}>
			<div style={{position: 'absolute', left: 540, top: 640 - fly * 900, transform: `translate(-50%,-50%) rotate(${-6 + fly * 25}deg) scale(${1 - fly * 0.4})`}}>
				<Envelope />
			</div>
			{t > c1.zip && t < c1.go + 0.2 && (
				<svg width={1080} height={1920} style={{position: 'absolute'}}>
					<ellipse cx={540 - 40} cy={770} rx={180 * zoomZip} ry={52 * zoomZip} fill="none" stroke={RED} strokeWidth={8} transform="rotate(-6 500 770)" />
				</svg>
			)}
			<ZipTiles zip="62704" at={c1.five} y={1020} size={130} />
		</AbsoluteFill>
	);
};

const Cubbies: React.FC<{fill: number}> = ({fill}) => (
	<svg width={460} height={420} viewBox="0 0 460 420">
		<rect x="0" y="0" width="460" height="420" rx="12" fill="#9b6b3d" stroke={INK} strokeWidth="6" />
		{Array.from({length: 5}).map((_, r) =>
			Array.from({length: 6}).map((__, c) => {
				const i = r * 6 + c;
				return (
					<g key={i}>
						<rect x={16 + c * 73} y={16 + r * 79} width={63} height={69} fill="#5e3f22" />
						{i / 30 < fill && <rect x={22 + c * 73} y={30 + r * 79} width={51} height={34} fill="#fffdf7" stroke={INK} strokeWidth="2" transform={`rotate(${(i % 3) - 1} ${47 + c * 73} ${47 + r * 79})`} />}
					</g>
				);
			}),
		)}
	</svg>
);

const HistoryScene: React.FC = () => {
	const t = useT();
	const pile = clamp((t - c2.hand) / (c2.introduced - c2.hand));
	const zipK = clamp((t - c2.zone + 0.2) / 0.5);
	const showWords = t > c2.zone - 0.1;
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#ffe7a3 0%,#ffcf6b 100%)'}}>
			<Postmark at={c2.y1963 - 0.15} text="1963" sub="BEFORE" color={RED} />
			{!showWords && (
				<>
					<div style={{position: 'absolute', left: 60, top: 470}}>
						<Cubbies fill={clamp((t - c2.hand) / 3)} />
					</div>
					<Pop at={c2.hand - 0.2} x={760} y={900} anchor="bottom" bob={3}>
						<Spr src="carrier" h={360} />
					</Pop>
					{/* growing pile of letters */}
					{Array.from({length: 46}).map((_, i) => {
						if (i / 46 > pile) return null;
						const x = 120 + ((i * 97) % 840);
						const y = 1050 - Math.floor(i / 9) * 46 - ((i * 13) % 20);
						return <div key={i} style={{position: 'absolute', left: x, top: y, width: 110, height: 66, background: i % 4 ? '#fffdf7' : '#dff1ff', border: `3px solid ${INK}`, borderRadius: 6, transform: `rotate(${((i * 37) % 40) - 20}deg)`}} />;
					})}
					<Label at={c2.drowning} x={540} y={400} text="DROWNING IN LETTERS" bg={RED} size={50} />
				</>
			)}
			{showWords && (
				<>
					<Pop at={c2.introduced} x={540} y={430}>
						<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 64, color: '#fff', background: NAVY, padding: '8px 30px', borderRadius: 16, border: `5px solid ${INK}`, boxShadow: `0 8px 0 ${INK}`}}>NEW IN 1963: ZIP CODE</div>
					</Pop>
					{(
						[
							['Z', 'ONE', c2.zone, DIG[0]],
							['I', 'MPROVEMENT', c2.improvement, DIG[2]],
							['P', 'LAN', c2.plan, DIG[5]],
						] as [string, string, number, string][]
					).map(([L, rest, at, col], i) => {
						const k = clamp((t - at) / 0.35);
						return (
							<div key={L} style={{position: 'absolute', left: 150, top: 600 + i * 165, display: 'flex', alignItems: 'baseline', fontFamily: 'Inter', fontWeight: 800}}>
								<span style={{fontSize: 150, color: col, WebkitTextStroke: `6px ${INK}`, opacity: zipK}}>{L}</span>
								<span style={{fontSize: 84, color: INK, opacity: k, marginLeft: 6, clipPath: `inset(0 ${100 - k * 100}% 0 0)`}}>{rest}</span>
							</div>
						);
					})}
				</>
			)}
		</AbsoluteFill>
	);
};

// ---------- vector map of ZIP regions ----------
type St = {name: string; digit: number; d: string; c: [number, number]};
const STATES = MAP.states as St[];
const CITIES = MAP.cities as Record<string, [number, number]>;
const LBL: [number, number][] = [
	[958, 92], [858, 122], [882, 225], [818, 335], [784, 175], [612, 92], [680, 205], [600, 345], [440, 210], [318, 160],
];
const MAP_W = 980;
const MAP_X = 50;
const MAP_Y = 560;
const ms = MAP_W / MAP.w;
const USMap: React.FC<{fillAt: number; hl?: number | null; dimOthers?: boolean; showLabels?: boolean; children?: React.ReactNode; scale?: number; ox?: number; oy?: number}> = ({fillAt, hl = null, dimOthers = false, showLabels = true, children, scale = 1, ox = 0, oy = 0}) => {
	const t = useT();
	return (
		<div style={{position: 'absolute', left: MAP_X + ox, top: MAP_Y + oy, width: MAP_W, height: MAP.h * ms, transform: `scale(${scale})`, transformOrigin: '50% 50%'}}>
			<svg width={MAP_W} height={MAP.h * ms} viewBox={`0 0 ${MAP.w} ${MAP.h}`} style={{overflow: 'visible'}}>
				{STATES.map((s) => {
					const k = clamp((t - fillAt - s.digit * 0.13) / 0.25);
					const on = hl === null || hl === s.digit;
					return <path key={s.name} d={s.d} fill={k > 0 ? DIG[s.digit] : '#efe5cf'} fillOpacity={k > 0 ? (dimOthers && !on ? 0.25 : 0.35 + 0.65 * k) : 1} stroke={INK} strokeWidth={1.6} strokeLinejoin="round" />;
				})}
				{showLabels &&
					LBL.map(([x, y], d) => {
						const k = clamp((t - fillAt - d * 0.13) / 0.25);
						if (k <= 0) return null;
						const big = hl === d ? 1.35 : 1;
						return (
							<text key={d} x={x} y={y} textAnchor="middle" dominantBaseline="middle" fontFamily="Inter" fontWeight={800} fontSize={58 * big * (0.6 + 0.4 * easeOut(k))} fill="#fff" stroke={INK} strokeWidth={7} paintOrder="stroke" opacity={dimOthers && hl !== null && hl !== d ? 0.35 : 1}>
								{d}
							</text>
						);
					})}
				{children}
			</svg>
		</div>
	);
};

const MapPin: React.FC<{at: number; x: number; y: number; color: string}> = ({at, x, y, color}) => {
	const t = useT();
	if (t < at) return null;
	const k = easeOut((t - at) / 0.3);
	return (
		<g transform={`translate(${x} ${y - 40 * (1 - k)})`}>
			<path d="M0 0 C 0 0 -18 -22 -18 -34 A 18 18 0 1 1 18 -34 C 18 -22 0 0 0 0 Z" fill={color} stroke={INK} strokeWidth={3} />
			<circle cx={0} cy={-34} r={7} fill="#fff" />
		</g>
	);
};

const RegionsScene: React.FC = () => {
	const t = useT();
	const hl = t > c3.la - 0.1 ? 9 : t > c3.boston - 0.1 ? 0 : t > c3.nine ? 9 : t > c3.zero ? 0 : null;
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#bfe6ff 0%,#e9f7ff 100%)'}}>
			<Postmark at={P[3] - 0.15} text="0 → 9" sub="10 REGIONS" />
			<Label at={c3.first} x={540} y={400} text="1st DIGIT = REGION" bg={NAVY} size={56} />
			<USMap fillAt={c3.ten} hl={hl} dimOthers={hl !== null}>
				<MapPin at={c3.boston} x={CITIES.boston[0]} y={CITIES.boston[1]} color={DIG[0]} />
				<MapPin at={c3.la} x={CITIES.la[0]} y={CITIES.la[1]} color={DIG[9]} />
			</USMap>
			<Label at={c3.boston + 0.2} x={800} y={500} text="BOSTON: 0…" bg={DIG[0]} size={44} />
			<Label at={c3.la + 0.2} x={300} y={500} text="LOS ANGELES: 9…" bg={DIG[9]} size={44} />
		</AbsoluteFill>
	);
};

const Truck: React.FC = () => (
	<svg width={300} height={170} viewBox="0 0 300 170">
		<rect x="10" y="20" width="190" height="110" rx="10" fill="#fffdf7" stroke={INK} strokeWidth="6" />
		<rect x="10" y="78" width="190" height="14" fill={NAVY} />
		<rect x="10" y="92" width="190" height="8" fill={RED} />
		<path d="M200 50 L 255 50 L 288 90 L 288 130 L 200 130 Z" fill="#fffdf7" stroke={INK} strokeWidth="6" />
		<path d="M210 60 L 250 60 L 275 90 L 210 90 Z" fill="#9fd6ff" stroke={INK} strokeWidth="4" />
		<circle cx="70" cy="136" r="24" fill={INK} />
		<circle cx="70" cy="136" r="10" fill="#c9cfd8" />
		<circle cx="240" cy="136" r="24" fill={INK} />
		<circle cx="240" cy="136" r="10" fill="#c9cfd8" />
		<g transform="translate(70 40)">
			<rect x="0" y="0" width="56" height="34" fill="#fff" stroke={INK} strokeWidth="3" />
			<path d="M0 0 L 28 20 L 56 0" stroke={INK} strokeWidth="3" fill="none" />
		</g>
	</svg>
);
const Building: React.FC<{label: string; color: string; w?: number}> = ({label, color, w: W = 300}) => (
	<div style={{width: W, position: 'relative'}}>
		<svg width={W} height={W * 0.62} viewBox="0 0 300 186">
			<rect x="10" y="40" width="280" height="140" fill="#fffdf7" stroke={INK} strokeWidth="6" />
			<path d="M0 46 L 150 0 L 300 46 Z" fill={color} stroke={INK} strokeWidth="6" strokeLinejoin="round" />
			<rect x="125" y="110" width="50" height="70" fill={color} stroke={INK} strokeWidth="5" />
			{[40, 210].map((x) => (
				<rect key={x} x={x} y="75" width="50" height="40" fill="#9fd6ff" stroke={INK} strokeWidth="4" />
			))}
		</svg>
		<div style={{textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 30, color: INK, marginTop: 6}}>{label}</div>
	</div>
);
const Mailbox: React.FC = () => (
	<svg width={150} height={210} viewBox="0 0 150 210">
		<rect x="68" y="100" width="14" height="110" fill="#7a4a24" stroke={INK} strokeWidth="4" />
		<path d="M10 100 L 10 50 A 40 40 0 0 1 90 50 L 90 100 Z" fill={RED} stroke={INK} strokeWidth="6" />
		<rect x="96" y="36" width="10" height="50" fill={DIG[2]} stroke={INK} strokeWidth="3" />
		<rect x="96" y="36" width="34" height="18" fill={DIG[2]} stroke={INK} strokeWidth="3" />
	</svg>
);

const BreakdownScene: React.FC = () => {
	const t = useT();
	const step = t > c4.last - 0.1 ? 2 : t > c4.next + 0.9 ? 1 : 0;
	const hl = step === 0 ? [0] : step === 1 ? [1, 2] : [3, 4];
	const truckK = clamp((t - c4.sorting + 0.3) / 2.2);
	const walkK = clamp((t - c4.local + 0.2) / 1.8);
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#d9f5e5 0%,#b6ecd0 100%)'}}>
			<ZipTiles zip="62704" at={P[4] + 0.3} y={440} size={120} hl={hl} dim={[0, 1, 2, 3, 4].filter((i) => !hl.includes(i))} />
			{step === 0 && (
				<>
					<USMap fillAt={P[4]} hl={6} dimOthers showLabels={false} scale={0.9} oy={40} />
					<Label at={P[4] + 0.3} x={540} y={1110} text="6 = REGION (ILLINOIS)" bg={DIG[6]} size={48} />
				</>
			)}
			{step === 1 && (
				<>
					<div style={{position: 'absolute', left: 700, top: 650}}>
						<Building label="SORTING CENTER" color={DIG[2]} />
					</div>
					<div style={{position: 'absolute', left: lerp(40, 420, ease(truckK)), top: 790}}>
						<Truck />
					</div>
					<div style={{position: 'absolute', left: 0, right: 0, top: 960, height: 16, background: '#6b7280'}} />
					<Label at={c4.next + 0.2} x={540} y={1110} text="27 = SORTING CENTER" bg={DIG[2]} color={INK} size={46} />
				</>
			)}
			{step === 2 && (
				<>
					<div style={{position: 'absolute', left: 60, top: 650}}>
						<Building label="POST OFFICE" color={DIG[0]} w={260} />
					</div>
					<div style={{position: 'absolute', left: 840, top: 760}}>
						<Mailbox />
					</div>
					<div style={{position: 'absolute', left: lerp(420, 720, ease(walkK)), top: 960, transform: 'translate(-50%,-100%)'}}>
						<Spr src="carrier" h={260} />
					</div>
					<div style={{position: 'absolute', left: 0, right: 0, top: 968, height: 16, background: '#8fbf7a'}} />
					<Label at={c4.last + 0.2} x={540} y={1110} text="04 = YOUR POST OFFICE" bg={DIG[0]} size={46} />
				</>
			)}
		</AbsoluteFill>
	);
};

const WhiteHouse: React.FC = () => (
	<svg width={360} height={190} viewBox="0 0 360 190">
		<rect x="20" y="70" width="320" height="110" fill="#fffdf7" stroke={INK} strokeWidth="6" />
		<path d="M120 70 L 180 30 L 240 70 Z" fill="#fffdf7" stroke={INK} strokeWidth="6" />
		{[130, 160, 190, 220].map((x) => (
			<rect key={x} x={x} y="80" width="12" height="100" fill="#e4e8ee" stroke={INK} strokeWidth="3" />
		))}
		{[40, 80, 270, 310].map((x) => (
			<rect key={x} x={x - 12} y="95" width="24" height="32" fill="#9fd6ff" stroke={INK} strokeWidth="3" />
		))}
		<rect x="177" y="2" width="5" height="30" fill={INK} />
		<rect x="182" y="4" width="34" height="20" fill={RED} />
	</svg>
);

const FamousScene: React.FC = () => {
	const t = useT();
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#ffd6e0 0%,#ffeef2 100%)'}}>
			<Postmark at={P[5] - 0.15} text="FAMOUS" sub="ZIP CODES" color={RED} />
			<ZipTiles zip="20500" at={c5.wh} y={420} size={92} />
			<Pop at={c5.house - 0.3} x={300} y={640}>
				<WhiteHouse />
			</Pop>
			<Label at={c5.house} x={790} y={640} text="THE WHITE HOUSE" bg={NAVY} size={42} />
			<ZipTiles zip="12345" at={c5.santaZip} y={850} size={92} />
			<Pop at={c5.company} x={250} y={1110} anchor="bottom" bob={3}>
				<Spr src="kid" h={200} />
			</Pop>
			<Pop at={c5.santa - 0.2} x={840} y={1110} anchor="bottom" bob={4}>
				<Spr src="santa" h={210} />
			</Pop>
			{t > c5.santa &&
				Array.from({length: 7}).map((_, i) => {
					const k = clamp((t - c5.santa - i * 0.15) / 0.9);
					if (k <= 0) return null;
					return (
						<div key={i} style={{position: 'absolute', left: lerp(300, 700, k) + i * 4, top: 1010 - Math.sin(k * Math.PI) * 110 - i * 6, transform: `rotate(${k * 40 - 20}deg)`}}>
							<div style={{width: 84, height: 54, background: '#fffdf7', border: `3px solid ${INK}`, borderRadius: 6, fontFamily: 'Caveat', fontSize: 22, color: RED, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>Santa</div>
						</div>
					);
				})}
			<Label at={c5.santa + 0.2} x={540} y={1110} text="LETTERS TO SANTA" bg={RED} size={40} />
		</AbsoluteFill>
	);
};

const NumbersScene: React.FC = () => {
	const t = useT();
	const k41 = easeOut(clamp((t - c6.k41) / 1.2));
	const km = easeOut(clamp((t - c6.million) / 1.8));
	const fmt = (n: number) => Math.round(n).toLocaleString('en-US');
	return (
		<AbsoluteFill style={{background: 'linear-gradient(180deg,#d7d0ff 0%,#efeaff 100%)'}}>
			<Postmark at={P[6] - 0.15} text="TODAY" sub="U.S. MAIL" color={'#5b3fd1'} />
			{t > c6.k41 - 0.1 && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 380, textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, color: INK}}>
					<div style={{fontSize: 120, WebkitTextStroke: `3px ${INK}`, color: DIG[6]}}>{fmt(41000 * k41)}+</div>
					<div style={{fontSize: 44}}>ZIP CODES</div>
				</div>
			)}
			{/* conveyor of letters */}
			<div style={{position: 'absolute', left: 0, right: 0, top: 880, height: 26, background: INK}} />
			{Array.from({length: 10}).map((_, i) => {
				const x = ((t * 260 + i * 140) % 1400) - 160;
				return (
					<div key={i} style={{position: 'absolute', left: x, top: 812, width: 110, height: 66, background: i % 3 ? '#fffdf7' : '#dff1ff', border: `3px solid ${INK}`, borderRadius: 6}}>
						<div style={{position: 'absolute', right: 8, top: 6, width: 18, height: 22, background: DIG[i % 10]}} />
					</div>
				);
			})}
			{t > c6.million - 0.1 && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 940, textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, color: INK}}>
					<div style={{fontSize: 96, color: RED, WebkitTextStroke: `3px ${INK}`}}>{fmt(300000000 * km)}+</div>
					<div style={{fontSize: 44, opacity: clamp((t - c6.day) / 0.3)}}>PIECES OF MAIL · EVERY DAY</div>
				</div>
			)}
		</AbsoluteFill>
	);
};

const EndScene: React.FC = () => {
	const t = useT();
	return (
		<AbsoluteFill style={{background: PAPER}}>
			<Pop at={c7.all} x={540} y={700} rot={-4}>
				<Envelope w={680} />
			</Pop>
			<ZipTiles zip="62704" at={c7.all + 0.3} y={1050} size={110} />
			<Postmark at={c7.five} text="ZIP" sub="5 LITTLE NUMBERS" color={RED} />
			{t > c7.five + 0.6 && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 360, textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 96, color: NAVY, WebkitTextStroke: `2px ${INK}`, opacity: clamp((t - c7.five - 0.6) / 0.3)}}>ZIP CODES</div>
			)}
		</AbsoluteFill>
	);
};

type Scene = {a: number; b: number; el: React.ReactNode};
const SCENES: Scene[] = [
	{a: 0, b: P[2] - 0.1, el: <HookScene />},
	{a: P[2] - 0.1, b: P[3] - 0.1, el: <HistoryScene />},
	{a: P[3] - 0.1, b: P[4] - 0.1, el: <RegionsScene />},
	{a: P[4] - 0.1, b: P[5] - 0.1, el: <BreakdownScene />},
	{a: P[5] - 0.1, b: P[6] - 0.1, el: <FamousScene />},
	{a: P[6] - 0.1, b: P[7] - 0.2, el: <NumbersScene />},
	{a: P[7] - 0.2, b: 999, el: <EndScene />},
];

/** label-maker tape captions (unique to this video) */
const Captions: React.FC = () => {
	const t = useT();
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center', opacity: clamp((t - c.s) / 0.1)}}>
			<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 50, color: INK, background: '#ffe14d', padding: '6px 24px', borderRadius: 6, border: `4px solid ${INK}`, boxShadow: `0 6px 0 ${INK}`, transform: 'rotate(-1.5deg)', letterSpacing: 1}}>{c.t.toUpperCase()}</div>
		</div>
	);
};

export const ZipCodes: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const sc = SCENES.find((s) => t >= s.a && t < s.b) ?? SCENES[SCENES.length - 1];
	const fadeOut = 1 - clamp((t - END - 0.6) / 0.5);
	return (
		<TCtx.Provider value={t}>
			<AbsoluteFill style={{background: '#000'}}>
				<AbsoluteFill style={{opacity: fadeOut}}>
					{sc.el}
					<Captions />
					<AirmailBorder />
				</AbsoluteFill>
			</AbsoluteFill>
			<Audio src={staticFile('voiceover.mp3')} />
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.13 * (1 - clamp((f / fps - END) / 1.1))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(5 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</TCtx.Provider>
	);
};
