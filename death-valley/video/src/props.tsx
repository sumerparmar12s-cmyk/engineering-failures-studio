// Crisp drawn (SVG/HTML) props for the D.B. Cooper video.
import React from 'react';
import {clamp, useT, useZ} from './kit';

const SH = 'drop-shadow(8px 12px 0px rgba(20,30,60,.25))';

/** Boeing 727-style airliner, side view. stairs: 0..1 lowers the rear airstair */
export const PlaneSide: React.FC<{w?: number; stairs?: number; tilt?: number}> = ({w = 760, stairs = 0, tilt = 0}) => (
	<svg width={w} height={w * 0.42} viewBox="0 0 400 168" style={{overflow: 'visible', transform: `rotate(${tilt}deg)`, filter: SH}}>
		{/* rear airstair (hinges down from the belly under the tail) */}
		<g transform={`rotate(${stairs * 38} 318 112)`}>
			<rect x="318" y="106" width="58" height="10" rx="3" fill="#8b93a1" />
			{[0, 1, 2, 3, 4].map((i) => (
				<rect key={i} x={324 + i * 10} y="104" width="4" height="14" fill="#5d6573" />
			))}
		</g>
		{/* fuselage */}
		<path d="M30 92 C 30 70 60 62 90 62 L 330 62 C 360 62 380 70 392 86 L 392 96 C 380 108 360 114 330 114 L 70 114 C 40 114 30 106 30 92 Z" fill="#ffffff" stroke="#c9d2de" strokeWidth="2" />
		<path d="M30 92 C 30 84 34 78 40 74 L 60 74 L 60 86 Z" fill="#2b3a55" />
		<rect x="40" y="94" width="352" height="9" fill="#e23b3b" />
		<rect x="40" y="103" width="352" height="4" fill="#1f4fa8" />
		{Array.from({length: 22}).map((_, i) => (
			<rect key={i} x={78 + i * 11} y="76" width="6" height="8" rx="2" fill="#2b3a55" />
		))}
		{/* wing */}
		<path d="M170 100 L 250 100 L 200 140 L 168 140 Z" fill="#d7dde6" stroke="#b3bccb" strokeWidth="2" />
		{/* three tail engines */}
		<rect x="300" y="66" width="56" height="16" rx="8" fill="#d7dde6" stroke="#b3bccb" strokeWidth="2" />
		<rect x="304" y="44" width="50" height="14" rx="7" fill="#d7dde6" stroke="#b3bccb" strokeWidth="2" />
		{/* T-tail */}
		<path d="M330 62 L 352 8 L 378 8 L 372 62 Z" fill="#e23b3b" />
		<path d="M336 10 L 396 4 L 396 14 L 340 18 Z" fill="#c42f2f" />
		<rect x="78" y="84" width="10" height="20" rx="2" fill="#2b3a55" />
	</svg>
);

/** airliner seen from above, nose pointing up (rotate it to follow a route) */
export const PlaneTop: React.FC<{size?: number}> = ({size = 90}) => (
	<svg width={size} height={size} viewBox="0 0 100 100" style={{display: 'block', filter: 'drop-shadow(4px 6px 0 rgba(20,30,60,.3))'}}>
		<path d="M50 4 C 54 4 56 10 56 18 L 56 40 L 94 60 L 94 66 L 56 56 L 56 80 L 68 90 L 68 95 L 50 91 L 32 95 L 32 90 L 44 80 L 44 56 L 6 66 L 6 60 L 44 40 L 44 18 C 44 10 46 4 50 4 Z" fill="#fff" stroke="#1f2b44" strokeWidth="3" strokeLinejoin="round" />
		<rect x="47" y="12" width="6" height="8" rx="2" fill="#1f4fa8" />
		<path d="M44 82 L 56 82 L 56 88 L 44 88 Z" fill="#e23b3b" />
	</svg>
);

/** map pin with a coloured label; lives in world space (counter-scales with zoom) */
export const Pin: React.FC<{x: number; y: number; at: number; label: string; color?: string; side?: 'left' | 'right'; out?: number}> = ({x, y, at, label, color = '#e8352b', side = 'right', out}) => {
	const t = useT();
	const z = useZ();
	if (t < at || (out !== undefined && t > out + 0.3)) return null;
	const k = clamp((t - at) / 0.35);
	const s = k < 1 ? 1 - Math.pow(1 - k, 3) * Math.cos(k * 9) : 1;
	const o = out !== undefined && t > out ? 1 - clamp((t - out) / 0.3) : 1;
	return (
		<div style={{position: 'absolute', left: x, top: y, transform: `scale(${1 / z})`, transformOrigin: '0 0', opacity: o}}>
			<svg width={60} height={80} viewBox="0 0 60 80" style={{position: 'absolute', left: -30, top: -78 * s, overflow: 'visible', filter: 'drop-shadow(3px 5px 0 rgba(20,30,60,.3))'}}>
				<path d="M30 78 C 30 78 4 46 4 28 A 26 26 0 1 1 56 28 C 56 46 30 78 30 78 Z" fill={color} stroke="#fff" strokeWidth="4" />
				<circle cx="30" cy="28" r="10" fill="#fff" />
			</svg>
			<div
				style={{
					position: 'absolute',
					top: -64,
					[side === 'right' ? 'left' : 'right']: 40,
					background: '#fff',
					color: '#14213d',
					fontFamily: 'Inter',
					fontWeight: 800,
					fontSize: 40,
					padding: '4px 16px',
					borderRadius: 12,
					whiteSpace: 'nowrap',
					boxShadow: '0 6px 0 rgba(20,30,60,.25)',
					opacity: clamp((t - at - 0.15) / 0.2),
				}}
			>
				{label}
			</div>
		</div>
	);
};

export const Note: React.FC = () => (
	<div style={{width: 430, background: '#fffbe6', padding: '34px 36px', transform: 'rotate(-4deg)', boxShadow: '10px 14px 0 rgba(20,30,60,.22)', backgroundImage: 'repeating-linear-gradient(#fffbe6 0 46px, #b9d3f0 46px 48px)', borderLeft: '6px solid #f28b82'}}>
		<div style={{fontFamily: 'Caveat', fontSize: 58, color: '#1f2b44', lineHeight: '48px'}}>I have a bomb in my briefcase…</div>
	</div>
);

export const Ticket: React.FC = () => (
	<div style={{width: 640, height: 250, display: 'flex', borderRadius: 22, overflow: 'hidden', boxShadow: '10px 14px 0 rgba(20,30,60,.22)', fontFamily: 'Inter'}}>
		<div style={{flex: 1, background: '#fff', padding: '22px 30px', color: '#14213d'}}>
			<div style={{fontWeight: 800, fontSize: 26, color: '#e23b3b', letterSpacing: 3}}>BOARDING PASS</div>
			<div style={{fontWeight: 800, fontSize: 64, marginTop: 6}}>PDX ✈ SEA</div>
			<div style={{fontWeight: 600, fontSize: 28, marginTop: 8}}>FLIGHT 305 · NOV 24, 1971</div>
			<div style={{fontWeight: 800, fontSize: 34, marginTop: 8}}>
				NAME: <span style={{color: '#1f4fa8'}}>DAN COOPER</span>
			</div>
		</div>
		<div style={{width: 150, background: '#1f4fa8', color: '#fff', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: 30, borderLeft: '6px dashed #fff'}}>
			<div>ONE</div>
			<div>WAY</div>
		</div>
	</div>
);

/** $20 bill with a serial number; hl = 0..1 highlights the serial */
export const Bill: React.FC<{serial?: string; hl?: number; w?: number}> = ({serial = 'L 67 607 288 A', hl = 0, w = 600}) => (
	<div style={{width: w, height: w * 0.43, background: '#cfe8c6', border: '10px solid #6a9a5b', borderRadius: 12, position: 'relative', boxShadow: '10px 14px 0 rgba(20,30,60,.22)', fontFamily: 'Inter'}}>
		<div style={{position: 'absolute', inset: 14, border: '3px solid #7fae70', borderRadius: 8}} />
		<div style={{position: 'absolute', left: '50%', top: '50%', width: w * 0.26, height: w * 0.26, borderRadius: '50%', background: '#a9d39a', border: '4px solid #6a9a5b', transform: 'translate(-50%,-50%)'}} />
		<div style={{position: 'absolute', left: 28, top: 20, fontWeight: 800, fontSize: w * 0.1, color: '#3d6b33'}}>20</div>
		<div style={{position: 'absolute', right: 28, bottom: 18, fontWeight: 800, fontSize: w * 0.1, color: '#3d6b33'}}>20</div>
		<div style={{position: 'absolute', right: 24, top: 24, fontWeight: 800, fontSize: w * 0.05, color: '#1f2b44', padding: '2px 10px', borderRadius: 8, background: hl > 0 ? `rgba(255,210,31,${hl})` : 'transparent'}}>{serial}</div>
	</div>
);

export const NewsCard: React.FC = () => (
	<div style={{width: 600, background: '#f7f3ea', padding: '24px 28px', boxShadow: '10px 14px 0 rgba(20,30,60,.22)', fontFamily: 'Tiro', color: '#1d1a16', border: '2px solid #d8cfbd'}}>
		<div style={{textAlign: 'center', fontSize: 24, letterSpacing: 5, borderBottom: '3px double #1d1a16', paddingBottom: 6}}>THE EVENING NEWS · 1971</div>
		<div style={{textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 70, lineHeight: 1.05, margin: '14px 0 8px'}}>
			HIJACKER <span style={{color: '#e23b3b'}}>“D.B.”</span> COOPER
		</div>
		<div style={{display: 'flex', gap: 14, marginTop: 10}}>
			{[0, 1, 2].map((i) => (
				<div key={i} style={{flex: 1}}>
					{Array.from({length: 4}).map((_, k) => (
						<div key={k} style={{height: 8, background: '#c4bba9', margin: '7px 0', width: `${78 + ((k * 7 + i * 11) % 22)}%`}} />
					))}
				</div>
			))}
		</div>
	</div>
);

/** crisp diagonal rain streaks (no blur) */
export const Rain: React.FC<{amt: number}> = ({amt}) => {
	const t = useT();
	if (amt <= 0) return null;
	return (
		<svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0, opacity: amt}}>
			{Array.from({length: 90}).map((_, i) => {
				const x0 = (i * 137) % 1180;
				const sp = 1400 + ((i * 53) % 600);
				const y = ((t * sp + i * 211) % 2100) - 100;
				const x = x0 - ((t * sp * 0.25 + i * 50) % 1180) * 0.0 - y * 0.25;
				return <line key={i} x1={x} y1={y} x2={x - 14} y2={y + 56} stroke="#cfe6ff" strokeWidth={3} strokeLinecap="round" opacity={0.7} />;
			})}
		</svg>
	);
};

export const Stars: React.FC = () => (
	<svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
		{Array.from({length: 70}).map((_, i) => (
			<circle key={i} cx={(i * 197) % 1080} cy={(i * 331) % 1300} r={i % 5 === 0 ? 3.5 : 2} fill="#fff" opacity={0.5 + (i % 3) * 0.2} />
		))}
	</svg>
);

export const BigQ: React.FC<{size?: number; color?: string}> = ({size = 300, color = '#ffd21f'}) => (
	<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: size, color, lineHeight: 1, textShadow: '8px 10px 0 rgba(20,30,60,.25)', WebkitTextStroke: `${size / 40}px #14213d`}}>?</div>
);

export const Stamp: React.FC<{text: string; k: number; color?: string; size?: number}> = ({text, k, color = '#e23b3b', size = 90}) => (
	<div style={{border: `${size / 9}px solid ${color}`, color, fontFamily: 'Inter', fontWeight: 800, fontSize: size, padding: `0 ${size / 4}px`, borderRadius: size / 8, transform: `rotate(-12deg) scale(${1 + (1 - k) * 1.3})`, opacity: k, background: 'rgba(255,255,255,.85)', whiteSpace: 'nowrap'}}>{text}</div>
);

/** colorful striped parachute canopy with a harness point (crisp SVG) */
export const Chute: React.FC<{h: number}> = ({h}) => (
	<svg width={h * 1.1} height={h} viewBox="0 0 110 100" style={{display: 'block', overflow: 'visible', filter: SH}}>
		{['#ff3d6e', '#fff', '#ffd21f', '#fff', '#1f6fe0', '#fff', '#ff3d6e'].map((c, i) => {
			const a0 = Math.PI + (i / 7) * Math.PI;
			const a1 = Math.PI + ((i + 1) / 7) * Math.PI;
			return <path key={i} d={`M55 48 L ${55 + Math.cos(a0) * 52} ${48 + Math.sin(a0) * 42} A 52 42 0 0 1 ${55 + Math.cos(a1) * 52} ${48 + Math.sin(a1) * 42} Z`} fill={c} stroke="#14213d" strokeWidth="1.5" />;
		})}
		<path d="M3 48 Q 55 62 107 48" fill="#e9eef7" stroke="#14213d" strokeWidth="1.5" />
		{[3, 22, 40, 55, 70, 88, 107].map((x, i) => (
			<line key={i} x1={x} y1={50} x2={55} y2={98} stroke="#14213d" strokeWidth="1" opacity={0.7} />
		))}
	</svg>
);

/** cluster of simple pine trees */
export const Pines: React.FC<{h: number}> = ({h}) => (
	<svg width={h * 1.4} height={h} viewBox="0 0 140 100" style={{display: 'block', filter: SH}}>
		{[
			[30, 1], [70, 1.25], [110, 0.95], [50, 0.8], [92, 0.85],
		].map(([x, s], i) => (
			<g key={i} transform={`translate(${x} ${100 - 4}) scale(${s})`}>
				<rect x={-3} y={-12} width={6} height={12} fill="#7a4a24" />
				<path d="M0 -78 L 20 -40 L 10 -40 L 26 -12 L -26 -12 L -10 -40 L -20 -40 Z" fill={i % 2 ? '#1f9d55' : '#16a34a'} stroke="#0f5132" strokeWidth="2" strokeLinejoin="round" />
			</g>
		))}
	</svg>
);

export const Photo: React.FC<{src: string; w: number; h: number; rot?: number}> = ({src, w, h, rot = -3}) => (
	<div style={{background: '#fff', padding: 14, paddingBottom: 40, transform: `rotate(${rot}deg)`, boxShadow: '10px 14px 0 rgba(20,30,60,.22)'}}>
		<img src={src} style={{width: w, height: h, objectFit: 'cover', display: 'block'}} />
	</div>
);
