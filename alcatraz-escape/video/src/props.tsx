// Drawn props (SVG/HTML) used by the stage scenes.
import React from 'react';
import {clamp} from './kit';

// ---------- top-down cell block ----------
export const CELL = {x0: 90, y0: 490, cw: 225, corridorH: 150, wallH: 34, cellH: 380};
export const cellCenter = (i: number) => ({
	x: CELL.x0 + CELL.cw * i + CELL.cw / 2,
	y: CELL.y0 + CELL.corridorH + CELL.wallH + CELL.cellH / 2,
});
export const ventPos = (i: number) => ({x: CELL.x0 + CELL.cw * i + CELL.cw / 2, y: CELL.y0 + CELL.corridorH + CELL.wallH / 2});
export const bedPos = (i: number) => ({x: CELL.x0 + CELL.cw * i + 66, y: CELL.y0 + CELL.corridorH + CELL.wallH + 150});

export const CellPlan: React.FC<{
	vent?: number; // 0..1 how far the vents are dug out
	dark?: number; // 0..1 night
	red?: number[]; // cell indexes glowing red (empty!)
	redAmt?: number;
	occupied?: boolean[]; // blanket lump visible
}> = ({vent = 0, red = [], redAmt = 0, occupied = [true, true, true, true]}) => {
	const {x0, y0, cw, corridorH, wallH, cellH} = CELL;
	const yc = y0 + corridorH + wallH;
	return (
		<svg width={1080} height={1920} style={{position: 'absolute', left: 0, top: 0}}>
			<defs>
				<pattern id="pipes" width="900" height={corridorH} patternUnits="userSpaceOnUse">
					<rect width="900" height={corridorH} fill="#5e6266" />
					<rect y="22" width="900" height="14" fill="#8a8f93" />
					<rect y="48" width="900" height="9" fill="#a7744d" />
					<rect y="104" width="900" height="18" fill="#7b8084" />
				</pattern>
				<filter id="soft" x="-20%" y="-20%" width="140%" height="140%">
					<feDropShadow dx="10" dy="16" stdDeviation="10" floodColor="#2b1c0e" floodOpacity="0.45" />
				</filter>
			</defs>
			<g filter="url(#soft)">
				{/* utility corridor */}
				<rect x={x0} y={y0} width={cw * 4} height={corridorH} fill="url(#pipes)" rx="6" />
				{/* back wall */}
				<rect x={x0} y={y0 + corridorH} width={cw * 4} height={wallH} fill="#cbc3b4" />
				{/* cells */}
				{[0, 1, 2, 3].map((i) => {
					const x = x0 + cw * i;
					const isRed = red.includes(i);
					return (
						<g key={i}>
							<rect x={x} y={yc} width={cw} height={cellH} fill="#ece5d6" stroke="#9c9486" strokeWidth="8" />
							{isRed && <rect x={x} y={yc} width={cw} height={cellH} fill="#e8352b" opacity={0.45 * redAmt} />}
							{/* bed */}
							<rect x={x + 22} y={yc + 40} width={88} height={250} rx="10" fill="#f6f3ec" stroke="#8b8478" strokeWidth="4" />
							<rect x={x + 26} y={yc + 48} width={80} height={44} rx="10" fill="#fff" stroke="#b9b2a5" strokeWidth="3" />
							<rect x={x + 24} y={yc + 100} width={84} height={186} rx="8" fill="#7d8790" />
							{occupied[i] && <ellipse cx={x + 66} cy={yc + 190} rx={30} ry={70} fill="#6b747d" />}
							{/* sink + toilet */}
							<rect x={x + cw - 70} y={yc + 18} width={48} height={34} rx="8" fill="#fff" stroke="#9c9486" strokeWidth="3" />
							<ellipse cx={x + cw - 46} cy={yc + 92} rx={20} ry={24} fill="#fff" stroke="#9c9486" strokeWidth="3" />
							{/* vent in back wall */}
							{(() => {
								const v = clamp(vent);
								const vw = 44 + v * 40;
								const vh = 22 + v * (wallH + 18);
								const vx = x + cw / 2 - vw / 2 + 18;
								return (
									<g>
										<rect x={vx} y={y0 + corridorH + wallH / 2 - vh / 2} width={vw} height={vh} rx={v > 0.5 ? 10 : 2} fill={v > 0.05 ? '#2b2a28' : '#8d8679'} />
										{v < 0.4 && [0, 1, 2, 3].map((k) => <line key={k} x1={vx + 6 + k * 10} x2={vx + 6 + k * 10} y1={y0 + corridorH + 8} y2={y0 + corridorH + wallH - 8} stroke="#5a554d" strokeWidth="3" opacity={1 - v * 2.5} />)}
									</g>
								);
							})()}
							{/* bars at the front */}
							{Array.from({length: 9}).map((_, k) => (
								<rect key={k} x={x + 10 + k * 25} y={yc + cellH - 6} width={7} height={22} fill="#4a4c50" />
							))}
						</g>
					);
				})}
				<rect x={x0} y={yc + cellH + 14} width={cw * 4} height={10} fill="#4a4c50" />
				{/* hallway */}
				<rect x={x0} y={yc + cellH + 24} width={cw * 4} height={150} fill="#d9d1c0" />
			</g>
		</svg>
	);
};

// ---------- small drawn icons ----------
export const Bars: React.FC<{size?: number}> = ({size = 220}) => (
	<svg width={size} height={size} viewBox="0 0 100 100" style={{filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		<rect x="4" y="6" width="92" height="88" rx="6" fill="#3b3e44" />
		<rect x="10" y="12" width="80" height="76" fill="#1f2125" />
		{[0, 1, 2, 3, 4].map((i) => (
			<rect key={i} x={16 + i * 16} y="10" width="7" height="80" rx="3" fill="#9aa0a8" />
		))}
		<rect x="8" y="46" width="84" height="7" fill="#9aa0a8" />
	</svg>
);
export const Wall: React.FC<{size?: number}> = ({size = 240}) => (
	<svg width={size} height={size * 0.8} viewBox="0 0 120 96" style={{filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		{Array.from({length: 6}).map((_, r) =>
			Array.from({length: 5}).map((__, c) => <rect key={`${r}-${c}`} x={(r % 2 ? -12 : 0) + c * 25 + 1} y={r * 16 + 1} width={23} height={14} rx="2" fill={(r + c) % 3 ? '#b8afa0' : '#a59b8b'} />),
		)}
		{/* barbed wire */}
		<path d="M0 2 Q 10 -6 20 2 T 40 2 T 60 2 T 80 2 T 100 2 T 120 2" stroke="#555" strokeWidth="2" fill="none" />
	</svg>
);
export const Fence: React.FC<{w?: number}> = ({w = 420}) => (
	<svg width={w} height={w * 0.38} viewBox="0 0 200 76" style={{filter: 'drop-shadow(6px 10px 5px rgba(35,22,10,.45))'}}>
		{Array.from({length: 9}).map((_, i) => (
			<rect key={i} x={i * 24 + 2} y="10" width="5" height="64" fill="#6d7075" />
		))}
		{Array.from({length: 18}).map((_, i) => (
			<line key={`a${i}`} x1={i * 12} y1="14" x2={i * 12 + 30} y2="72" stroke="#9aa0a8" strokeWidth="1.5" />
		))}
		{Array.from({length: 18}).map((_, i) => (
			<line key={`b${i}`} x1={i * 12 + 30} y1="14" x2={i * 12} y2="72" stroke="#9aa0a8" strokeWidth="1.5" />
		))}
		<path d="M0 8 Q 6 0 12 8 T 24 8 T 36 8 T 48 8 T 60 8 T 72 8 T 84 8 T 96 8 T 108 8 T 120 8 T 132 8 T 144 8 T 156 8 T 168 8 T 180 8 T 192 8 T 204 8" stroke="#444" strokeWidth="2" fill="none" />
	</svg>
);

export const Calendar: React.FC<{month: string; size?: number; flip?: number}> = ({month, size = 300, flip = 0}) => (
	<div style={{width: size, height: size * 1.05, position: 'relative', filter: 'drop-shadow(10px 14px 8px rgba(35,22,10,.45))'}}>
		<div style={{position: 'absolute', inset: 0, background: '#fbf8f1', borderRadius: 18, overflow: 'hidden'}}>
			<div style={{height: size * 0.3, background: '#c0392b', color: '#fff', fontFamily: 'Inter', fontWeight: 800, fontSize: size * 0.17, display: 'flex', alignItems: 'center', justifyContent: 'center', letterSpacing: 2}}>
				{month}
			</div>
			<div style={{display: 'grid', gridTemplateColumns: 'repeat(7,1fr)', gap: size * 0.02, padding: size * 0.06}}>
				{Array.from({length: 28}).map((_, i) => (
					<div key={i} style={{height: size * 0.1, background: i % 7 === 3 ? '#e6dccb' : '#efe8da', borderRadius: 4}} />
				))}
			</div>
		</div>
		{flip > 0 && flip < 1 && (
			<div
				style={{
					position: 'absolute',
					left: 0,
					top: 0,
					width: size,
					height: size * 1.05,
					background: '#fbf8f1',
					borderRadius: 18,
					transformOrigin: '50% 0%',
					transform: `perspective(800px) rotateX(${flip * 180}deg)`,
					opacity: 1 - flip,
				}}
			/>
		)}
	</div>
);

export const Ruler: React.FC<{len: number; label?: string}> = ({len, label}) => (
	<div style={{position: 'relative', width: len, height: 70, filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		<svg width={len} height={70}>
			<rect width={len} height={70} rx="6" fill="#f7d417" stroke="#c9a80b" strokeWidth="3" />
			{Array.from({length: Math.floor(len / 12)}).map((_, i) => (
				<line key={i} x1={8 + i * 12} x2={8 + i * 12} y1={0} y2={i % 5 === 0 ? 30 : 16} stroke="#3a3000" strokeWidth="2" />
			))}
		</svg>
		{label && <div style={{position: 'absolute', left: 0, right: 0, top: 30, textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 30, color: '#3a3000'}}>{label}</div>}
	</div>
);

export const Thermo: React.FC<{level: number; label: string}> = ({level, label}) => (
	<div style={{position: 'relative', width: 120, height: 360, filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		<svg width={120} height={360}>
			<rect x="40" y="10" width="40" height="280" rx="20" fill="#fff" stroke="#9aa" strokeWidth="4" />
			<circle cx="60" cy="305" r="45" fill="#fff" stroke="#9aa" strokeWidth="4" />
			<circle cx="60" cy="305" r="34" fill="#3d8bd9" />
			<rect x="50" y={290 - 260 * level} width="20" height={260 * level + 20} rx="10" fill="#3d8bd9" />
		</svg>
		<div style={{position: 'absolute', left: 130, top: 290 - 260 * level - 30, fontFamily: 'Inter', fontWeight: 800, fontSize: 52, color: '#fff', whiteSpace: 'nowrap', textShadow: '0 3px 10px rgba(0,0,0,.5)'}}>{label}</div>
	</div>
);

export const Bulb: React.FC<{glow: number}> = ({glow}) => (
	<svg width={220} height={300} viewBox="0 0 100 136" style={{overflow: 'visible', filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		<circle cx="50" cy="48" r={60} fill="#fff3a0" opacity={0.5 * glow} style={{filter: 'blur(10px)'}} />
		<path d="M50 6 C 24 6 10 26 12 46 C 14 64 30 72 32 92 L 68 92 C 70 72 86 64 88 46 C 90 26 76 6 50 6 Z" fill={glow > 0.5 ? '#ffe45c' : '#f1ecd9'} stroke="#c8a400" strokeWidth="3" />
		<rect x="32" y="94" width="36" height="10" rx="3" fill="#9aa0a8" />
		<rect x="34" y="106" width="32" height="10" rx="3" fill="#7c828a" />
		<rect x="40" y="118" width="20" height="8" rx="3" fill="#5c626a" />
		{glow > 0.3 &&
			[0, 1, 2, 3, 4, 5, 6].map((i) => {
				const a = -Math.PI + (i / 6) * Math.PI;
				return <line key={i} x1={50 + Math.cos(a) * 66} y1={46 + Math.sin(a) * 66} x2={50 + Math.cos(a) * (80 + 10 * glow)} y2={46 + Math.sin(a) * (80 + 10 * glow)} stroke="#ffd21f" strokeWidth="6" strokeLinecap="round" />;
			})}
	</svg>
);

export const Newspaper: React.FC = () => (
	<div
		style={{
			width: 760,
			background: '#f3eee2',
			padding: '30px 36px',
			boxShadow: '0 20px 40px rgba(0,0,0,.45)',
			fontFamily: 'Tiro',
			color: '#1d1a16',
			border: '2px solid #cfc6b3',
		}}
	>
		<div style={{textAlign: 'center', fontSize: 30, letterSpacing: 6, borderBottom: '3px double #1d1a16', paddingBottom: 8}}>THE DAILY BULLETIN · JUNE 12, 1962</div>
		<div style={{textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 84, lineHeight: 1.02, margin: '18px 0 10px'}}>3 CONVICTS ESCAPE ALCATRAZ</div>
		<div style={{textAlign: 'center', fontSize: 34, fontStyle: 'italic'}}>“Escape-proof” island prison baffled</div>
		<div style={{display: 'flex', gap: 18, marginTop: 18}}>
			{[0, 1, 2].map((i) => (
				<div key={i} style={{flex: 1}}>
					{Array.from({length: 6}).map((_, k) => (
						<div key={k} style={{height: 9, background: '#bfb7a6', margin: '8px 0', width: `${80 + ((k * 7 + i * 13) % 20)}%`}} />
					))}
				</div>
			))}
		</div>
	</div>
);

export const FileFolder: React.FC<{stamp?: number; title?: string}> = ({stamp = 0, title = 'FBI · ESCAPE CASE'}) => (
	<div style={{position: 'relative', width: 520, height: 380, filter: 'drop-shadow(10px 16px 8px rgba(35,22,10,.45))'}}>
		<div style={{position: 'absolute', left: 0, top: 0, width: 200, height: 50, background: '#d9b56b', borderRadius: '14px 14px 0 0'}} />
		<div style={{position: 'absolute', left: 0, top: 36, width: 520, height: 344, background: '#e7c57c', borderRadius: '0 14px 14px 14px'}} />
		<div style={{position: 'absolute', left: 40, top: 80, fontFamily: 'Inter', fontWeight: 800, fontSize: 40, color: '#5a4520'}}>{title}</div>
		<div style={{position: 'absolute', left: 40, top: 140, width: 300, height: 14, background: '#c9a75f'}} />
		<div style={{position: 'absolute', left: 40, top: 170, width: 380, height: 14, background: '#c9a75f'}} />
		<div style={{position: 'absolute', left: 40, top: 200, width: 260, height: 14, background: '#c9a75f'}} />
		{stamp > 0 && (
			<div
				style={{
					position: 'absolute',
					left: 110,
					top: 220,
					border: '10px solid #c62d22',
					color: '#c62d22',
					fontFamily: 'Inter',
					fontWeight: 800,
					fontSize: 92,
					padding: '0 22px',
					transform: `rotate(-14deg) scale(${1 + (1 - stamp) * 1.4})`,
					opacity: stamp,
					borderRadius: 10,
				}}
			>
				CLOSED
			</div>
		)}
	</div>
);

export const Progress: React.FC<{v: number; label: string}> = ({v, label}) => (
	<div style={{width: 700, filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 46, color: '#fff', textShadow: '0 3px 10px rgba(0,0,0,.45)', marginBottom: 14}}>{label}</div>
		<div style={{height: 64, background: '#fbf8f1', borderRadius: 32, padding: 8}}>
			<div style={{height: 48, width: `${v * 100}%`, background: '#35c46a', borderRadius: 24, display: 'flex', alignItems: 'center', justifyContent: 'flex-end', paddingRight: 18, fontFamily: 'Inter', fontWeight: 800, fontSize: 34, color: '#fff', boxSizing: 'border-box'}}>
				{Math.round(v * 100)}%
			</div>
		</div>
	</div>
);

export const Moon: React.FC = () => (
	<svg width={180} height={180} viewBox="0 0 100 100" style={{overflow: 'visible'}}>
		<circle cx="50" cy="50" r="60" fill="#fff6c8" opacity="0.25" style={{filter: 'blur(12px)'}} />
		<mask id="crescent">
			<rect x="-20" y="-20" width="140" height="140" fill="#fff" />
			<circle cx="66" cy="38" r="36" fill="#000" />
		</mask>
		<circle cx="50" cy="50" r="40" fill="#fff6c8" mask="url(#crescent)" />
	</svg>
);

// ---------- prison cellhouse (drawn, 3/4 view) ----------
export const Cellhouse: React.FC<{h: number}> = ({h}) => (
	<svg width={h * 1.5} height={h} viewBox="0 0 300 200" style={{display: 'block', overflow: 'visible', filter: 'drop-shadow(10px 16px 8px rgba(35,22,10,.5))'}}>
		{/* water tower */}
		<g>
			<rect x="230" y="6" width="6" height="40" fill="#6d6a64" />
			<rect x="256" y="6" width="6" height="40" fill="#6d6a64" />
			<rect x="222" y="0" width="48" height="22" rx="4" fill="#9c958a" />
		</g>
		<polygon points="20,80 60,48 290,48 250,80" fill="#bdb6aa" />
		<polygon points="250,80 290,48 290,150 250,182" fill="#cfc8bc" />
		<polygon points="20,80 250,80 250,182 20,182" fill="#ece6da" />
		<rect x="20" y="174" width="230" height="8" fill="#a39b8d" />
		{[0, 1, 2].map((r) =>
			Array.from({length: 11}).map((_, c) => (
				<g key={`${r}-${c}`}>
					<rect x={30 + c * 20} y={92 + r * 28} width="11" height="18" rx="1.5" fill="#3a3c40" />
					<line x1={33.5 + c * 20} x2={33.5 + c * 20} y1={92 + r * 28} y2={110 + r * 28} stroke="#8b8f95" strokeWidth="1" />
					<line x1={37.5 + c * 20} x2={37.5 + c * 20} y1={92 + r * 28} y2={110 + r * 28} stroke="#8b8f95" strokeWidth="1" />
				</g>
			)),
		)}
		{[0, 1, 2].map((r) => (
			<polygon key={r} points={`${258},${84 + r * 28} ${282},${66 + r * 28} ${282},${80 + r * 28} ${258},${98 + r * 28}`} fill="#3a3c40" opacity="0.8" />
		))}
		<rect x="120" y="150" width="28" height="32" fill="#5a4a3a" />
	</svg>
);

export const Hair: React.FC<{h: number}> = ({h}) => (
	<svg width={h} height={h} viewBox="0 0 100 100" style={{display: 'block', filter: 'drop-shadow(8px 12px 6px rgba(35,22,10,.45))'}}>
		{Array.from({length: 14}).map((_, i) => (
			<path key={i} d={`M ${30 + i * 3} 90 C ${10 + i * 5} ${60 - i}, ${60 - i * 2} ${40 + i}, ${40 + i * 3} ${8 + (i % 4) * 3}`} stroke={i % 3 ? '#6b4423' : '#8a5a30'} strokeWidth="5" fill="none" strokeLinecap="round" />
		))}
		<rect x="34" y="70" width="34" height="12" rx="4" fill="#c0392b" />
	</svg>
);
