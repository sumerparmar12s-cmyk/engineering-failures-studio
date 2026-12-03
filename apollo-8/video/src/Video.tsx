// Apollo 8 — "Mission Control HUD" template. Real NASA public-domain photos + crisp vector animation.
// Every visual and sound is cued to a spoken word via w(phrase, paragraph). Text lives between y≈300 and y≈1140.
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import captions from '../captions.json';
import {clamp, ease, easeOut, END, lerp, P, PE, TCtx, useT, w} from './kit';

// ======================= CUES =======================
const c1 = {eve: w('Christmas Eve', 1), three: w('three astronauts', 1), dis: w('disappeared', 1), behind: w('behind the Moon', 1), half: w('half an hour', 1), knew: w('knew', 1), alive: w('still alive', 1)};
const c2 = {earlier: w('Three days earlier', 2), frank: w('Frank Borman', 2), launched: w('launched', 2), first: w('the first humans', 2), orbit: w("leave Earth's orbit", 2)};
const c3 = {mission: w('Their mission', 3), quarter: w('quarter of a million', 3), slip: w('slip into orbit', 3)};
const c4 = {fire: w('fire their engine', 4), far: w('far side', 4), radio: w('no radio contact', 4), short: w('Too short', 4), past: w('fly right past', 4), long: w('Too long', 4), crash: w('could crash', 4)};
const c5 = {houston: w('In Houston', 5), silent: w('went silent', 5), then: w('Then', 5), voice: w('a voice came back', 5)};
const c6 = {made: w('had made it', 6), hours: w('hours later', 6), earth: w('the Earth', 6), rising: w('rising over the Moon', 6), bill: w('Bill Anders', 6), camera: w('grabbed a camera', 6), famous: w('most famous photos', 6), earthrise: w('Earthrise', 6)};
const c7 = {day: w('Christmas Day', 7), home: w('heading home', 7), lovell: w('Jim Lovell', 7), please: w('Please be informed', 7), santa: w('Santa Claus', 7)};

// ======================= LOOK =======================
const CY = '#3ff4ff';
const AMBER = '#ffb020';
const RED = '#ff3b4f';
const GREEN = '#3dff8c';
const MONO = 'SpaceMono';
const SPACE = 'radial-gradient(ellipse at 50% 40%, #13204a 0%, #070b1d 60%, #03050d 100%)';

// ======================= SOUND =======================
const SFX: [number, string, number][] = [
	[0, 'whoosh', 0.5], [0.2, 'quindar_in', 0.5], [c1.three, 'pop', 0.4], [c1.dis, 'whoosh', 0.5], [c1.behind + 0.2, 'static', 0.6], [c1.half, 'tick', 0.5], [c1.half + 0.5, 'tick', 0.5], [c1.alive, 'boom', 0.7],
	[c2.earlier - 0.2, 'whoosh', 0.45], [c2.frank, 'shutter', 0.5], [c2.launched - 0.2, 'rumble', 0.8], [c2.first, 'riser', 0.35],
	[c3.mission - 0.2, 'quindar_in', 0.45], [c3.quarter, 'tick', 0.45], [c3.slip, 'ding', 0.35],
	[c4.fire - 0.2, 'whoosh', 0.45], [c4.radio, 'static', 0.5], [c4.short, 'swipe', 0.45], [c4.long, 'buzz', 0.4], [c4.crash, 'hit', 0.55],
	[c5.houston - 0.2, 'whoosh', 0.4], [c5.silent, 'heartbeat', 0.6], [c5.silent + 1.6, 'heartbeat', 0.6], [c5.voice - 0.15, 'quindar_in', 0.6], [c5.voice + 0.3, 'ding', 0.45],
	[c6.made, 'quindar_out', 0.45], [c6.earth - 0.3, 'riser', 0.4], [c6.rising, 'sparkle', 0.5], [c6.camera + 0.3, 'shutter', 0.75], [c6.earthrise, 'boom', 0.55],
	[c7.day - 0.2, 'bells', 0.55], [c7.please - 0.15, 'quindar_in', 0.55], [c7.santa + 0.3, 'bells', 0.5],
];

// ======================= SHARED PIECES =======================
const seeded = (n: number) => {
	let s = n;
	return () => (s = (s * 9301 + 49297) % 233280) / 233280;
};
const STARS = (() => {
	const r = seeded(11);
	return Array.from({length: 220}, () => [r() * 1080, r() * 1920, r() * 1.8 + 0.4, r()] as [number, number, number, number]);
})();

/** starfield; warp>0 streaks the stars outward from the centre */
const Stars: React.FC<{warp?: number}> = ({warp = 0}) => {
	const t = useT();
	return (
		<svg width={1080} height={1920} style={{position: 'absolute'}}>
			{STARS.map(([x, y, r, ph], i) => {
				const tw = 0.55 + 0.45 * Math.sin(t * 2 + ph * 20);
				if (warp <= 0) return <circle key={i} cx={x} cy={y} r={r} fill="#fff" opacity={tw} />;
				const dx = x - 540;
				const dy = y - 820;
				const L = warp * 0.35;
				return <line key={i} x1={x} y1={y} x2={x + dx * L} y2={y + dy * L} stroke="#cfe9ff" strokeWidth={r} opacity={tw} strokeLinecap="round" />;
			})}
		</svg>
	);
};

/** cyan HUD corner brackets + top status line */
const HudFrame: React.FC<{status: string; color?: string}> = ({status, color = CY}) => {
	const t = useT();
	const L = 70;
	const corner = (x: number, y: number, sx: number, sy: number) => <path d={`M${x} ${y + sy * L} L ${x} ${y} L ${x + sx * L} ${y}`} stroke={color} strokeWidth={6} fill="none" />;
	return (
		<>
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				{corner(50, 290, 1, 1)}
				{corner(1030, 290, -1, 1)}
				{corner(50, 1150, 1, -1)}
				{corner(1030, 1150, -1, -1)}
			</svg>
			<div style={{position: 'absolute', left: 80, top: 300, fontFamily: MONO, fontSize: 30, color, letterSpacing: 2, display: 'flex', alignItems: 'center', gap: 14}}>
				<span style={{width: 16, height: 16, borderRadius: 8, background: color, opacity: Math.sin(t * 6) > 0 ? 1 : 0.25}} />
				{status}
			</div>
		</>
	);
};

/** typed HUD text */
const Typed: React.FC<{at: number; text: string; x: number; y: number; size?: number; color?: string; cps?: number; center?: boolean; out?: number}> = ({at, text, x, y, size = 44, color = CY, cps = 26, center, out}) => {
	const t = useT();
	if (t < at || (out !== undefined && t > out)) return null;
	const n = Math.min(text.length, Math.floor((t - at) * cps));
	const cursor = n < text.length || Math.sin(t * 8) > 0;
	return (
		<div style={{position: 'absolute', left: center ? 0 : x, right: center ? 0 : undefined, top: y, textAlign: center ? 'center' : 'left', fontFamily: MONO, fontSize: size, color, letterSpacing: 2, textShadow: `0 0 10px ${color}88`}}>
			{text.slice(0, n)}
			<span style={{opacity: cursor ? 1 : 0}}>▌</span>
		</div>
	);
};

const Chip: React.FC<{at: number; out?: number; x: number; y: number; text: string; color?: string; size?: number; solid?: boolean}> = ({at, out, x, y, text, color = CY, size = 40, solid}) => {
	const t = useT();
	if (t < at || (out !== undefined && t > out + 0.25)) return null;
	const k = easeOut((t - at) / 0.25);
	const o = out !== undefined && t > out ? 1 - clamp((t - out) / 0.25) : 1;
	return (
		<div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) scale(${0.8 + 0.2 * k})`, opacity: k * o, fontFamily: MONO, fontSize: size, color: solid ? '#05101f' : color, background: solid ? color : 'rgba(5,12,30,.82)', border: `3px solid ${color}`, padding: `${size * 0.18}px ${size * 0.45}px`, letterSpacing: 2, whiteSpace: 'nowrap', boxShadow: `0 0 18px ${color}66`}}>
			{text}
		</div>
	);
};

/** stylised crisp Moon disc */
const Moon: React.FC<{r: number}> = ({r}) => {
	const craters = (() => {
		const rnd = seeded(5);
		return Array.from({length: 22}, () => {
			const a = rnd() * Math.PI * 2;
			const d = Math.sqrt(rnd()) * r * 0.82;
			return [Math.cos(a) * d, Math.sin(a) * d, r * (0.04 + rnd() * 0.12)];
		});
	})();
	return (
		<svg width={r * 2} height={r * 2} viewBox={`${-r} ${-r} ${r * 2} ${r * 2}`} style={{overflow: 'visible', display: 'block'}}>
			<defs>
				<radialGradient id="mg" cx="35%" cy="35%" r="75%">
					<stop offset="0" stopColor="#f2f2ee" />
					<stop offset="0.6" stopColor="#b9b9b4" />
					<stop offset="1" stopColor="#6d6d6a" />
				</radialGradient>
			</defs>
			<circle r={r} fill="url(#mg)" />
			{craters.map(([x, y, cr], i) => (
				<g key={i}>
					<circle cx={x} cy={y} r={cr} fill="#8d8d88" opacity={0.55} />
					<circle cx={x - cr * 0.15} cy={y - cr * 0.15} r={cr * 0.75} fill="#a6a6a1" opacity={0.6} />
				</g>
			))}
			<circle r={r} fill="none" stroke="#ffffff" strokeOpacity={0.25} strokeWidth={4} />
		</svg>
	);
};

/** Apollo command/service module icon (nose to the right) */
const Ship: React.FC<{s?: number; flame?: number}> = ({s = 1, flame = 0}) => (
	<svg width={120 * s} height={50 * s} viewBox="0 0 120 50" style={{overflow: 'visible', display: 'block'}}>
		{flame > 0 && <path d={`M10 18 L ${-30 - 40 * flame} 25 L 10 32 Z`} fill="#ffb020" opacity={0.9} />}
		{flame > 0 && <path d={`M10 21 L ${-12 - 22 * flame} 25 L 10 29 Z`} fill="#fff4c2" />}
		<path d="M4 16 L 14 20 L 14 30 L 4 34 Z" fill="#7f8796" />
		<rect x="14" y="12" width="58" height="26" fill="#e6e9ef" stroke="#2a3245" strokeWidth="2" />
		<rect x="30" y="12" width="6" height="26" fill="#c2c8d3" />
		<path d="M72 12 L 108 22 L 108 28 L 72 38 Z" fill="#f4f6fa" stroke="#2a3245" strokeWidth="2" />
	</svg>
);

/** photo with slow push-in / pan (Ken Burns) — sources are ≥1080 px wide so they stay sharp */
const Photo: React.FC<{src: string; a: number; b: number; from: [number, number, number]; to: [number, number, number]; filter?: string}> = ({src, a, b, from, to, filter}) => {
	const t = useT();
	const k = ease(clamp((t - a) / (b - a)));
	const [s, x, y] = from.map((v, i) => lerp(v, to[i], k));
	return (
		<AbsoluteFill style={{overflow: 'hidden', background: '#000'}}>
			<Img src={staticFile(`img/${src}`)} style={{position: 'absolute', left: '50%', top: '50%', height: 1920, transform: `translate(-50%,-50%) translate(${x}px,${y}px) scale(${s})`, filter}} />
		</AbsoluteFill>
	);
};

// ======================= SCENES =======================
const HookScene: React.FC = () => {
	const t = useT();
	const warp = t < 1.6 ? 1 - ease(t / 1.6) : 0;
	const moonR = lerp(160, 280, ease(t / 5));
	// ship travels from lower left and slips behind the moon's limb
	const k = clamp((t - c1.three) / (c1.behind + 0.4 - c1.three));
	const sx = lerp(120, 560, ease(k));
	const sy = lerp(1100, 900, ease(k));
	const lost = t > c1.behind + 0.2;
	const timerS = lost ? Math.min(34 * 60 + 12, ((t - c1.behind - 0.2) / (c1.alive - c1.behind)) * 34 * 60) : 0;
	const mm = String(Math.floor(timerS / 60)).padStart(2, '0');
	const ss = String(Math.floor(timerS % 60)).padStart(2, '0');
	const glitch = lost && t < c1.behind + 0.6 ? Math.sin(t * 90) * 8 : 0;
	return (
		<AbsoluteFill style={{background: SPACE}}>
			<Stars warp={warp} />
			<div style={{position: 'absolute', left: 640, top: 870, transform: `translate(-50%,-50%)`}}>
				<Moon r={moonR} />
			</div>
			{t > c1.three - 0.1 && k < 1 && (
				<div style={{position: 'absolute', left: sx, top: sy, transform: `translate(-50%,-50%) rotate(-28deg)`, opacity: k > 0.85 ? 1 - (k - 0.85) / 0.15 : 1}}>
					<Ship s={1.1} />
				</div>
			)}
			<HudFrame status={lost ? 'SIGNAL LOST' : 'APOLLO 8 · TRACKING'} color={lost ? RED : CY} />
			<Typed at={0.15} text="DEC 24, 1968" x={0} y={400} size={70} center out={c1.behind + 0.1} />
			<Typed at={0.8} text="CHRISTMAS EVE" x={0} y={490} size={44} center color={AMBER} out={c1.behind + 0.1} />
			{lost && (
				<>
					<div style={{position: 'absolute', left: 0, right: 0, top: 380, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 10, transform: `translateX(${glitch}px)`}}>
						<div style={{fontFamily: MONO, fontSize: 84, color: RED, background: 'rgba(5,8,20,.85)', border: `4px solid ${RED}`, padding: '4px 26px', textShadow: `0 0 18px ${RED}`}}>SIGNAL LOST</div>
						<div style={{fontFamily: MONO, fontSize: 60, color: '#fff', background: 'rgba(5,8,20,.85)', padding: '2px 22px'}}>00:{mm}:{ss}</div>
					</div>
				</>
			)}
			{t > c1.alive - 0.1 && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 980, textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 150, color: '#fff', transform: `scale(${0.85 + 0.15 * easeOut((t - c1.alive + 0.1) / 0.3)})`, textShadow: `0 0 30px ${RED}`}}>ALIVE?</div>
			)}
		</AbsoluteFill>
	);
};

const LaunchScene: React.FC = () => {
	const t = useT();
	const crew = t >= c2.frank - 0.1 && t < c2.launched - 0.15;
	const launch = t >= c2.launched - 0.15;
	const shake = launch ? Math.sin(t * 70) * 6 * (1 - clamp((t - c2.launched) / 3)) : 0;
	return (
		<AbsoluteFill style={{background: '#000'}}>
			{!crew && !launch && <Photo src="launchpad.jpg" a={P[2] - 0.2} b={c2.frank} from={[1.15, 0, 60]} to={[1.25, 0, -40]} />}
			{crew && (
				<AbsoluteFill style={{background: SPACE}}>
					<Stars />
					<div style={{position: 'absolute', left: 540, top: 720, transform: `translate(-50%,-50%) rotate(-2deg) scale(${0.95 + 0.05 * ease(clamp((t - c2.frank) / 2))})`, background: '#f7f4ec', padding: 16, paddingBottom: 60, boxShadow: '0 20px 40px rgba(0,0,0,.6)'}}>
						<Img src={staticFile('img/crew.jpg')} style={{width: 920, display: 'block', filter: 'contrast(1.1)'}} />
					</div>
				</AbsoluteFill>
			)}
			{launch && (
				<div style={{position: 'absolute', inset: 0, transform: `translate(${shake}px,${shake * 0.6}px)`}}>
					<Photo src="launch.jpg" a={c2.launched - 0.15} b={PE[2]} from={[1.2, 0, 80]} to={[1.35, 0, 160]} filter="saturate(1.25)" />
				</div>
			)}
			<HudFrame status={launch ? 'LIFTOFF · DEC 21, 1968' : crew ? 'CREW · APOLLO 8' : 'KENNEDY SPACE CENTER'} />
			<Chip at={c2.earlier} out={c2.frank - 0.2} x={540} y={420} text="3 DAYS EARLIER" color={AMBER} size={48} />
			<Chip at={c2.frank} out={c2.launched - 0.2} x={540} y={1100} text="BORMAN · LOVELL · ANDERS" size={40} />
			<Chip at={c2.first} x={540} y={420} text="FIRST HUMANS TO LEAVE EARTH ORBIT" color={AMBER} size={32} solid />
		</AbsoluteFill>
	);
};

const EARTH_P: [number, number] = [230, 900];
const MOON_P: [number, number] = [790, 600];
const TrajectoryScene: React.FC = () => {
	const t = useT();
	const k = ease(clamp((t - c3.mission) / (c3.slip + 0.8 - c3.mission)));
	const path = `M${EARTH_P[0] + 70} ${EARTH_P[1] - 30} C 420 820, 620 520, ${MOON_P[0] - 40} ${MOON_P[1] - 150} C ${MOON_P[0] + 150} ${MOON_P[1] - 160}, ${MOON_P[0] + 180} ${MOON_P[1] + 120}, ${MOON_P[0] + 40} ${MOON_P[1] + 150}`;
	const miles = Math.round(240000 * clamp((t - c3.quarter) / 1.2));
	return (
		<AbsoluteFill style={{background: SPACE}}>
			<Stars />
			<div style={{position: 'absolute', left: EARTH_P[0], top: EARTH_P[1], width: 190, height: 190, transform: 'translate(-50%,-50%)', borderRadius: '50%', overflow: 'hidden', boxShadow: `0 0 40px #3a86ff88`}}>
				<Img src={staticFile('img/earth_disc.jpg')} style={{width: '100%', height: '100%', display: 'block'}} />
			</div>
			<div style={{position: 'absolute', left: MOON_P[0], top: MOON_P[1], transform: 'translate(-50%,-50%)'}}>
				<Moon r={110} />
			</div>
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				<path d={path} stroke={CY} strokeWidth={6} fill="none" strokeDasharray="18 12" pathLength={1} style={{strokeDasharray: `${k} 2`}} opacity={0.95} />
			</svg>
			<HudFrame status="TRANS-LUNAR COAST" />
			<Chip at={c3.mission} x={540} y={420} text="MISSION: ORBIT THE MOON" size={40} />
			{t > c3.quarter - 0.1 && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 1050, textAlign: 'center', fontFamily: MONO, color: '#fff', fontSize: 72, textShadow: `0 0 14px ${CY}`}}>
					{miles.toLocaleString('en-US')} <span style={{fontSize: 40, color: CY}}>MILES</span>
				</div>
			)}
		</AbsoluteFill>
	);
};

const FarSideScene: React.FC = () => {
	const t = useT();
	const mc: [number, number] = [540, 720];
	const R = 190;
	const ship = clamp((t - c4.fire) / 1.2);
	const sxy: [number, number] = [mc[0] + lerp(-260, 0, ease(ship)), mc[1] - R - 70];
	const flame = t > c4.far && t < c4.short ? 0.6 + 0.4 * Math.sin(t * 40) : 0;
	return (
		<AbsoluteFill style={{background: SPACE}}>
			<Stars />
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				{/* radio waves from Earth (bottom), blocked by the Moon */}
				{[0, 1, 2, 3].map((i) => {
					const ph = ((t * 0.9 + i * 0.25) % 1) * 1;
					return <path key={i} d={`M ${540 - 260 * ph - 80} ${1110 - 230 * ph} Q 540 ${1040 - 330 * ph} ${540 + 260 * ph + 80} ${1110 - 230 * ph}`} stroke={CY} strokeWidth={5} fill="none" opacity={(1 - ph) * 0.8} />;
				})}
				{/* radio shadow behind the moon */}
				{t > c4.radio && <path d={`M ${mc[0] - R} ${mc[1]} L ${mc[0] - R - 40} 360 L ${mc[0] + R + 40} 360 L ${mc[0] + R} ${mc[1]} Z`} fill={RED} opacity={0.16 * clamp((t - c4.radio) / 0.4)} />}
				{t > c4.short && <path d={`M ${mc[0]} ${mc[1] - R - 70} Q ${mc[0] + 260} ${mc[1] - R - 90} ${mc[0] + 470} ${mc[1] - R - 210}`} stroke={AMBER} strokeWidth={7} fill="none" strokeDasharray="20 14" pathLength={1} style={{strokeDasharray: `${ease(clamp((t - c4.short) / 0.7))} 2`}} />}
				{t > c4.long && <path d={`M ${mc[0]} ${mc[1] - R - 70} Q ${mc[0] + 150} ${mc[1] - R - 40} ${mc[0] + 150} ${mc[1] - R + 30}`} stroke={RED} strokeWidth={7} fill="none" pathLength={1} style={{strokeDasharray: `${ease(clamp((t - c4.long) / 0.6))} 2`}} />}
			</svg>
			<div style={{position: 'absolute', left: mc[0], top: mc[1], transform: 'translate(-50%,-50%)'}}>
				<Moon r={R} />
			</div>
			{t > c4.crash && <div style={{position: 'absolute', left: mc[0] + 150, top: mc[1] - R + 30, width: 70, height: 70, borderRadius: 35, background: `radial-gradient(circle, #fff 0%, ${AMBER} 40%, ${RED} 70%, transparent 72%)`, transform: `translate(-50%,-50%) scale(${easeOut((t - c4.crash) / 0.3) * 1.4})`}} />}
			<div style={{position: 'absolute', left: sxy[0], top: sxy[1], transform: 'translate(-50%,-50%)'}}>
				<Ship s={1} flame={flame} />
			</div>
			<HudFrame status={t > c4.radio ? 'NO RADIO CONTACT' : 'LUNAR ORBIT INSERTION'} color={t > c4.radio ? RED : CY} />
			<Chip at={c4.far} out={c4.short - 0.1} x={540} y={420} text="FAR SIDE OF THE MOON" color={AMBER} size={40} />
			<Chip at={c4.short} x={790} y={420} text="TOO SHORT → FLY PAST" color={AMBER} size={30} />
			<Chip at={c4.long} x={300} y={1080} text="TOO LONG → CRASH" color={RED} size={34} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 1000, textAlign: 'center', fontFamily: MONO, fontSize: 34, color: CY, opacity: t < c4.long ? 1 : 0}}>▲ EARTH</div>
		</AbsoluteFill>
	);
};

const HoustonScene: React.FC = () => {
	const t = useT();
	const back = t > c5.voice - 0.1;
	return (
		<AbsoluteFill style={{background: '#000'}}>
			<Photo src="mcc.jpg" a={P[5] - 0.2} b={PE[5]} from={[1.6, 120, 0]} to={[1.75, -60, 0]} filter={back ? 'grayscale(0.4) contrast(1.1)' : 'grayscale(1) contrast(1.15) brightness(0.85)'} />
			{!back && <AbsoluteFill style={{background: `rgba(255,40,60,${0.08 + 0.06 * Math.sin(t * 5)})`}} />}
			{back && <AbsoluteFill style={{background: `rgba(40,255,140,${0.18 * (1 - clamp((t - c5.voice) / 1.2))})`}} />}
			<HudFrame status={back ? 'SIGNAL ACQUIRED' : 'HOUSTON · WAITING'} color={back ? GREEN : RED} />
			<Chip at={c5.silent} out={c5.voice - 0.15} x={540} y={420} text="SILENCE" color={RED} size={60} />
			{back && (
				<>
					<Chip at={c5.voice} x={540} y={420} text="SIGNAL ACQUIRED" color={GREEN} size={56} solid />
					<svg width={1080} height={1920} style={{position: 'absolute'}}>
						{Array.from({length: 30}).map((_, i) => {
							const h = 20 + Math.abs(Math.sin(t * 9 + i * 0.7)) * 110 * (0.5 + 0.5 * Math.sin(i * 0.4));
							return <rect key={i} x={150 + i * 26} y={1040 - h / 2} width={14} height={h} rx={7} fill={GREEN} opacity={0.9} />;
						})}
					</svg>
				</>
			)}
		</AbsoluteFill>
	);
};

const EarthriseScene: React.FC = () => {
	const t = useT();
	const inOrbit = t < c6.hours;
	const flash = clamp(1 - Math.abs(t - c6.camera - 0.35) / 0.18);
	const framed = t > c6.camera + 0.35;
	if (inOrbit) {
		return (
			<AbsoluteFill style={{background: SPACE}}>
				<Stars />
				<div style={{position: 'absolute', left: 540, top: 760, transform: 'translate(-50%,-50%)'}}>
					<Moon r={200} />
				</div>
				<svg width={1080} height={1920} style={{position: 'absolute'}}>
					<ellipse cx={540} cy={760} rx={300} ry={110} fill="none" stroke={GREEN} strokeWidth={6} strokeDasharray="16 12" transform="rotate(-18 540 760)" />
				</svg>
				<div style={{position: 'absolute', left: 540 + Math.cos(t * 1.6) * 300, top: 760 + Math.sin(t * 1.6) * 110 - Math.cos(t * 1.6) * 90, transform: 'translate(-50%,-50%)'}}>
					<Ship s={0.8} />
				</div>
				<HudFrame status="LUNAR ORBIT" color={GREEN} />
				<Chip at={c6.made} x={540} y={420} text="IN ORBIT AROUND THE MOON" color={GREEN} size={40} solid />
			</AbsoluteFill>
		);
	}
	return (
		<AbsoluteFill style={{background: '#000'}}>
			{/* camera tilts up from the lunar surface to the rising Earth */}
			<Photo src="earthrise.jpg" a={c6.hours} b={c6.camera + 0.3} from={[1.25, -40, -340]} to={[1.05, -60, 60]} />
			{framed && (
				<AbsoluteFill style={{background: 'rgba(0,0,0,.35)'}}>
					<div style={{position: 'absolute', left: 540, top: 700, transform: `translate(-50%,-50%) rotate(-3deg) scale(${0.9 + 0.1 * easeOut((t - c6.camera - 0.35) / 0.4)})`, background: '#f7f4ec', padding: '18px 18px 70px', boxShadow: '0 20px 40px rgba(0,0,0,.5)'}}>
						<Img src={staticFile('img/earthrise.jpg')} style={{width: 720, height: 600, objectFit: 'cover', objectPosition: '50% 30%', display: 'block'}} />
						<div style={{position: 'absolute', left: 0, right: 0, bottom: 14, textAlign: 'center', fontFamily: 'Caveat', fontSize: 52, color: '#14213d'}}>Earthrise · Dec 24, 1968</div>
					</div>
				</AbsoluteFill>
			)}
			{flash > 0 && <AbsoluteFill style={{background: '#fff', opacity: flash}} />}
			<HudFrame status={framed ? 'PHOTO: BILL ANDERS' : 'EARTHRISE'} color={AMBER} />
			<Chip at={c6.rising} out={c6.camera} x={540} y={420} text="FIRST HUMANS TO SEE EARTHRISE" color={AMBER} size={34} solid />
			<Chip at={c6.earthrise} x={540} y={1100} text="EARTHRISE" color={AMBER} size={56} solid />
		</AbsoluteFill>
	);
};

const SNOW = (() => {
	const r = seeded(23);
	return Array.from({length: 90}, () => [r() * 1080, r() * 1920, 2 + r() * 5, 30 + r() * 60, r() * 6] as [number, number, number, number, number]);
})();
const ChristmasScene: React.FC = () => {
	const t = useT();
	return (
		<AbsoluteFill style={{background: SPACE}}>
			<Stars />
			<div style={{position: 'absolute', left: 540, top: 700, width: 560, height: 560, transform: `translate(-50%,-50%) rotate(${t * 2}deg)`, borderRadius: '50%', overflow: 'hidden', boxShadow: '0 0 80px #3a86ffaa'}}>
				<Img src={staticFile('img/earth_disc.jpg')} style={{width: '100%', height: '100%', display: 'block'}} />
			</div>
			<svg width={1080} height={1920} style={{position: 'absolute'}}>
				{SNOW.map(([x, y, r, sp, ph], i) => (
					<circle key={i} cx={x + Math.sin(t + ph) * 20} cy={(y + t * sp) % 1920} r={r} fill="#fff" opacity={0.8} />
				))}
			</svg>
			<HudFrame status="DEC 25, 1968 · HEADING HOME" color={GREEN} />
			{t > c7.please - 0.2 && (
				<div style={{position: 'absolute', left: 90, right: 90, top: 930, background: 'rgba(5,12,30,.85)', border: `3px solid ${GREEN}`, padding: '20px 28px', boxShadow: `0 0 22px ${GREEN}55`}}>
					<div style={{fontFamily: MONO, fontSize: 26, color: GREEN, marginBottom: 6}}>LOVELL → HOUSTON</div>
					<Typed at={c7.please} text={'"Please be informed… there is a Santa Claus."'} x={0} y={44} size={34} color="#fff" cps={22} />
					<div style={{height: 100}} />
				</div>
			)}
		</AbsoluteFill>
	);
};

type Scene = {a: number; b: number; el: React.ReactNode};
const SCENES: Scene[] = [
	{a: 0, b: P[2] - 0.2, el: <HookScene />},
	{a: P[2] - 0.2, b: P[3] - 0.2, el: <LaunchScene />},
	{a: P[3] - 0.2, b: c4.fire - 0.3, el: <TrajectoryScene />},
	{a: c4.fire - 0.3, b: P[5] - 0.2, el: <FarSideScene />},
	{a: P[5] - 0.2, b: P[6] - 0.2, el: <HoustonScene />},
	{a: P[6] - 0.2, b: P[7] - 0.3, el: <EarthriseScene />},
	{a: P[7] - 0.3, b: 999, el: <ChristmasScene />},
];

/** HUD-terminal captions */
const Captions: React.FC = () => {
	const t = useT();
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center', opacity: clamp((t - c.s) / 0.1)}}>
			<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 50, color: '#fff', background: 'rgba(4,10,26,.78)', padding: '6px 22px', borderLeft: `8px solid ${CY}`, borderRadius: 4}}>{c.t}</div>
		</div>
	);
};

/** quick white flash between scenes */
const Cuts: React.FC = () => {
	const t = useT();
	const d = Math.min(...SCENES.slice(1).map((s) => Math.abs(t - s.a)));
	if (d > 0.12) return null;
	return <AbsoluteFill style={{background: '#fff', opacity: 0.5 * (1 - d / 0.12)}} />;
};

export const Apollo8: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const sc = SCENES.find((s) => t >= s.a && t < s.b) ?? SCENES[SCENES.length - 1];
	const fadeOut = 1 - clamp((t - END - 1.0) / 0.6);
	return (
		<TCtx.Provider value={t}>
			<AbsoluteFill style={{background: '#000'}}>
				<AbsoluteFill style={{opacity: fadeOut}}>
					{sc.el}
					<Cuts />
					<Captions />
				</AbsoluteFill>
			</AbsoluteFill>
			<Audio src={staticFile('voiceover.mp3')} />
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.14 * (1 - clamp((f / fps - END) / 1.6))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(5 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</TCtx.Provider>
	);
};
