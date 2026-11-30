// Full timeline: every visual and sound effect is cued to a spoken word (see kit.w()).
import React from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import captions from '../captions.json';
import {
	Check, Circle, clamp, Draw, ease, easeOut, END, Hand, lerp, P, PE, Poof, Pop, prog, Serif, Spr, Svg, Tag, TCtx, track, useT, w, Win, XMark,
} from './kit';
import {Cellhouse, Hair, Bars, Bulb, Calendar, cellCenter, CellPlan, Fence, FileFolder, Moon, Newspaper, Progress, Ruler, Thermo, Wall, ventPos, bedPos, CELL} from './props';
import {A, ANGEL, MapWorld, SF_CITY, SF_SHORE, TIBURON} from './world';

// ======================= SOUND EFFECTS =======================
const SFX: [number, string, number][] = [];
const sfx = (t: number, name: string, vol = 0.6) => {
	SFX.push([t, name, vol]);
	return t;
};

// ======================= CUES (word times) =======================
const c1 = {inmates: w('Three inmates', 1), vanished: w('vanished', 1), secure: w('most secure', 1)};
const c2 = {doors: w('No doors', 2), broken: w('broken', 2), guard: w('single guard', 2), heard: w('heard', 2), searched: w('searched', 2), heads: w('fake heads', 2)};
const c3 = {how: w('how did', 3), question: w('bigger question', 3), across: w('across the water', 3), freedom: w('freedom', 3)};
const c4 = {june: w('June', 4), men: w('three men', 4), alcatraz: w('infamous Alcatraz', 4), plan: w('A plan', 4), stunned: w('stunned', 4)};
const c5 = {tiny: w('tiny island', 5), bay: w('middle of the bay', 5), sf: w('San Francisco', 5), toughest: w('toughest', 5), secure: w('most secure', 5), sent: w('they sent', 5), handle: w('could handle', 5)};
const c6 = {wasnt: w("wasn't", 6), bars: w('iron bars', 6), walls: w('high walls', 6), water: w('It was the water', 6), freezing: w('Freezing', 6), currents: w('brutal currents', 6), even: w('Even if', 6), cross: w('cross the bay', 6), mainland: w('mainland', 6), impossible: w('next to impossible', 6)};
const c7 = {determined: w('determined', 7), impossible: w('do the impossible', 7)};
const c8 = {morris: w('Frank Morris', 8), brothers: w('two brothers', 8), john: w('John', 8), clarence: w('Clarence', 8), fourth: w('fourth man', 8), west: w('Allen West', 8)};
const c9 = {months: w('For months', 9), little: w('Little by little', 9), vents: w('air vents', 9), carving: w('carving a path', 9), corridor: w('utility corridor', 9)};
const c10 = {tools: w('small tools', 10), fbi: w('According to the FBI', 10), drill: w('homemade drill', 10), motor: w('motor', 10), vacuum: w('vacuum cleaner', 10)};
const c11 = {half: w('only half', 11), real: w('real challenge', 11), crossing: w('crossing the water', 11)};
const c12 = {fifty: w('more than fifty', 12), raft: w('makeshift raft', 12), fbi: w('According to the FBI', 12), six: w('six feet wide', 12), fourteen: w('fourteen feet long', 12), paddles: w('paddles', 12), vests: w('life vests', 12)};
const c13 = {problem: w('one more problem', 13), guards: w('guards regularly', 13), empty: w('empty cell', 13), over: w('whole plan', 13)};
const c14 = {genius: w('genius', 14)};
const c15 = {plaster: w('plaster', 15), paint: w('skin-colored paint', 15), hair: w('real human hair', 15), heads: w('fake heads', 15), tucked: w('tucked them', 15), asleep: w('sound asleep', 15)};
const c16 = {night: w('on the night', 16), june: w('June', 16), time: w('it was time', 16)};
const c17 = {slipped: w('slipped out', 17), passage: w('passage', 17), west: w('Allen West', 17), couldnt: w("couldn't get out", 17), left: w('left him behind', 17)};
const c18 = {climbed: w('climbed to the top', 18), roof: w('onto the roof', 18), down: w('down the back', 18), fence: w('security fence', 18)};
const c19 = {edge: w('edge of the island', 19), raft: w('raincoat raft', 19), standing: w('only thing standing', 19), bay: w('was the bay', 19)};
const c20 = {angel: w('Angel Island', 20), mainland: w('make it to the mainland', 20), happened: w('what happened next', 20), mystery: w('mystery', 20)};
const c21 = {morning: w('next morning', 21), checked: w('guards checked', 21), gone: w('three inmates were gone', 21), heads: w('fake heads', 21), fooled: w('completely fooled', 21)};
const c22 = {lockdown: w('lockdown', 22), fbi: w('landed with the FBI', 22), manhunt: w('massive manhunt', 22), bay: w('San Francisco Bay', 22)};
const c23 = {paddles: w('pieces of paddles', 23), items: w('other items', 23), trace: w('no solid trace', 23)};
const c24 = {years: w('for years', 24), icy: w('icy water', 24), currents: w('strong currents', 24), unlikely: w('extremely unlikely', 24), proof: w('real proof', 24), drowned: w('drowned', 24)};
const c25 = {y1979: w('In 1979', 25), closed: w('closed its investigation', 25), handed: w('handed the case', 25), marshals: w('Marshals Service', 25)};
const c26 = {today: w('even today', 26), question: w('one question', 26), answer: w('no answer', 26)};
const c27 = {make: w('make it across', 27), lives: w('brand new lives', 27), or: w('Or were they', 27), swallowed: w('swallowed', 27)};
const c28 = {three: w('Three inmates', 28), months: w('Months of planning', 28), escapes: w('jaw-dropping escapes', 28)};
const c29 = {history: w('down in history', 29), where: w('where they actually', 29), mystery: w('mystery', 29)};

// ---- sound design ----
[
	[0, 'whoosh', 0.5], [c1.inmates + 0.1, 'pop', 0.5], [c1.inmates + 0.25, 'pop', 0.5], [c1.inmates + 0.4, 'pop', 0.5], [c1.vanished + 0.15, 'swipe', 0.6], [c1.secure, 'hit', 0.6],
	[P[2] - 0.1, 'whoosh', 0.45], [c2.doors, 'pop2', 0.5], [c2.broken, 'ding', 0.35], [c2.guard, 'pop', 0.5], [c2.searched - 0.2, 'whoosh', 0.45], [c2.searched + 0.3, 'click', 0.7], [c2.heads, 'boom', 0.8],
	[P[3] - 0.1, 'whoosh', 0.45], [c3.how, 'pop', 0.45], [c3.question, 'pop', 0.45], [c3.across, 'swipe', 0.4], [c3.freedom, 'pop2', 0.5],
	[P[4], 'whoosh', 0.5], [c4.june, 'hit', 0.6], [c4.alcatraz, 'pencil', 0.5], [c4.stunned, 'stamp', 0.8],
	[P[5], 'whoosh', 0.45], [c5.sf, 'pencil', 0.4], [c5.tiny, 'pencil', 0.4], [c5.toughest - 0.3, 'whoosh', 0.4], [c5.toughest, 'hit', 0.6], [c5.secure, 'pop', 0.4], [c5.secure + 0.25, 'pop', 0.4], [c5.sent, 'whoosh', 0.4],
	[P[6], 'whoosh', 0.45], [c6.bars, 'pop', 0.5], [c6.walls, 'pop', 0.5], [c6.water - 0.3, 'swipe', 0.5], [c6.water, 'whoosh', 0.5], [c6.water, 'waves', 0.35], [c6.freezing, 'pop', 0.45], [c6.cross, 'swipe', 0.4], [c6.impossible, 'buzz', 0.4],
	[c6.impossible + 0.3, 'hit', 0.7], [c7.determined, 'swipe', 0.5], [c7.impossible, 'ding', 0.4],
	[P[8] - 0.1, 'whoosh', 0.45], [c8.morris, 'pop', 0.55], [c8.john, 'pop', 0.55], [c8.clarence, 'pop', 0.55], [c8.west, 'pop', 0.55],
	[P[9] - 0.1, 'whoosh', 0.45], [c9.months + 0.2, 'page', 0.6], [c9.months + 0.7, 'page', 0.6], [c9.months + 1.2, 'page', 0.6], [c9.months + 1.7, 'page', 0.6], [c9.little - 0.2, 'whoosh', 0.4], [c9.vents, 'scrape', 0.5], [c9.carving, 'scrape', 0.45], [c9.corridor, 'riser', 0.35],
	[P[10] - 0.1, 'whoosh', 0.45], [c10.tools, 'pop', 0.5], [c10.tools + 0.3, 'pop', 0.5], [c10.fbi, 'pop2', 0.5], [c10.drill, 'pop', 0.55], [c10.vacuum, 'pop', 0.55], [c10.vacuum + 0.6, 'drill', 0.5],
	[P[11] - 0.1, 'whoosh', 0.45], [c11.half, 'ding', 0.35], [c11.crossing - 0.3, 'whoosh', 0.45], [c11.crossing, 'waves', 0.4],
	[P[12] - 0.1, 'whoosh', 0.45], ...Array.from({length: 10}, (_, i) => [c12.fifty + i * 0.12, 'pop2', 0.3]), [c12.raft, 'sparkle', 0.45], [c12.fbi, 'pop2', 0.4], [c12.six - 0.3, 'swipe', 0.4], [c12.six, 'pencil', 0.45], [c12.fourteen, 'pencil', 0.45], [c12.paddles, 'pop', 0.5], [c12.vests, 'pop', 0.5],
	[P[13] - 0.1, 'whoosh', 0.45], [c13.guards, 'steps', 0.55], [c13.guards + 1.6, 'steps', 0.55], [c13.empty, 'hit', 0.55], [c13.over, 'buzz', 0.4],
	[c14.genius - 0.4, 'whoosh', 0.4], [c14.genius, 'ding', 0.5],
	[P[15] - 0.1, 'whoosh', 0.45], [c15.plaster, 'pop', 0.5], [c15.paint, 'pop', 0.5], [c15.hair, 'pop', 0.5], [c15.heads, 'sparkle', 0.5], [c15.tucked - 0.2, 'whoosh', 0.4],
	[P[16] - 0.1, 'whoosh', 0.45], [c16.june, 'hit', 0.6], ...Array.from({length: 8}, (_, i) => [c16.night + i * 0.5, 'tick', 0.45]), [c16.time, 'boom', 0.7],
	[P[17] - 0.1, 'whoosh', 0.45], [c17.slipped, 'steps', 0.5], [c17.passage, 'steps', 0.45], [c17.west, 'pop', 0.5], [c17.left, 'heartbeat', 0.6],
	[P[18] - 0.1, 'whoosh', 0.45], [c18.climbed, 'riser', 0.35], [c18.roof, 'pop', 0.45], [c18.down, 'swipe', 0.4], [c18.fence, 'scrape', 0.4],
	[P[19] - 0.1, 'whoosh', 0.45], [c19.edge, 'waves', 0.45], [c19.raft, 'splash', 0.5], [c19.standing, 'riser', 0.3], [c19.bay, 'hit', 0.6],
	[c20.angel, 'pencil', 0.45], [c20.mainland, 'swipe', 0.4], [c20.happened, 'riser', 0.35], [c20.mystery, 'boom', 0.75],
	[P[21] - 0.1, 'whoosh', 0.45], [c21.checked, 'steps', 0.5], [c21.gone, 'hit', 0.65], [c21.heads, 'pop', 0.5], [c21.fooled, 'stamp', 0.8],
	[P[22] - 0.1, 'siren', 0.35], [c22.fbi, 'pop', 0.5], [c22.manhunt - 0.3, 'whoosh', 0.45], [c22.manhunt + 0.3, 'ping', 0.35], [c22.bay, 'ping', 0.35], [c22.bay + 1.2, 'ping', 0.3],
	[c23.paddles, 'pop', 0.5], [c23.items, 'pop', 0.45], [c23.trace, 'buzz', 0.35],
	[P[24] - 0.1, 'whoosh', 0.45], [c24.years, 'page', 0.5], [c24.icy, 'pop', 0.45], [c24.proof, 'pop', 0.45], [c24.drowned, 'buzz', 0.35],
	[c25.y1979, 'hit', 0.65], [c25.closed, 'stamp', 0.85], [c25.handed, 'swipe', 0.5], [c25.marshals, 'pop', 0.5],
	[P[26] - 0.1, 'whoosh', 0.45], [c26.question, 'boom', 0.7],
	[P[27] - 0.1, 'whoosh', 0.45], [c27.lives, 'ding', 0.4], [c27.or, 'swipe', 0.4], [c27.swallowed, 'heartbeat', 0.6],
	[P[28] - 0.1, 'whoosh', 0.45], [c28.three, 'pop', 0.5], [c28.months, 'pop', 0.5], [c28.months + 0.3, 'pop', 0.5], [c28.escapes, 'pop', 0.5], [c28.escapes + 0.3, 'hit', 0.6],
	[P[29] - 0.1, 'whoosh', 0.5], [c29.mystery, 'boom', 0.8],
].forEach(([t, n, v]) => sfx(t as number, n as string, v as number));

// ======================= MAP CAMERA =======================
// [time, cx, cy, zoom, rotation]
const CAM: number[][] = [
	[0, 1125, 1490, 3, 0],
	[c1.vanished, 1125, 1485, 4.5, -4],
	[c1.secure + 0.4, 1125, 1480, 13, -8],
	[P[3], 1125, 1482, 8, -6],
	[c3.across, 1122, 1590, 3.6, -3],
	[PE[3], 1118, 1610, 2.6, 0],
	[P[4] + 0.2, 1118, 1600, 2.4, 0],
	[c4.alcatraz, 1110, 1520, 2.9, 4],
	[PE[4], 1100, 1520, 2.2, 2],
	[c5.tiny, 1110, 1520, 2.6, 0],
	[c5.sf, 1050, 1760, 1.5, 0],
	[c5.toughest - 0.4, 1125, 1480, 13, -6],
	[c5.sent, 1125, 1480, 9, -4],
	[PE[5], 1125, 1500, 3.4, 0],
	[c6.water, 1125, 1480, 7, 6],
	[c6.even, 1125, 1490, 5, 3],
	[c6.cross + 0.5, 1122, 1610, 3.2, 0],
	[PE[7], 1122, 1610, 2.9, 0],
	[c11.crossing - 0.3, 1125, 1480, 9, 0],
	[PE[11], 1110, 1560, 3, -4],
	[P[16], 1125, 1480, 4.2, 0],
	[PE[16], 1125, 1480, 7, 4],
	[P[19], 1125, 1480, 14, -6],
	[c19.standing, 1125, 1490, 11, -4],
	[c19.bay, 1120, 1520, 3.6, 0],
	[c20.angel, 1080, 1250, 2.2, 0],
	[c20.mainland, 1030, 1080, 1.8, 0],
	[PE[20] + 0.5, 1030, 1080, 1.6, 0],
	[P[22] + 5.5, 1100, 1350, 1.15, 0],
	[PE[22], 1100, 1350, 1.0, 0],
	[P[23], 1080, 1250, 2.2, 0],
	[PE[23], 1100, 1300, 1.8, -3],
	[P[26], 1125, 1480, 4, 0],
	[PE[26], 1125, 1480, 2.6, 0],
	[P[29], 1125, 1480, 12, -8],
	[END + 2, 1110, 1500, 1.1, 0],
];
const PARCH: number[][] = [
	[0, 0], [P[4] + 0.2, 0], [P[4] + 1.4, 1], [PE[20] + 1, 1], [P[22] + 4, 0], [P[29] + 0.1, 0],
];
const NIGHT: number[][] = [
	[0, 0], [P[16], 0], [c16.june, 1], [PE[20] + 0.4, 1], [PE[20] + 0.6, 0],
];

// ======================= STAGE SCENES (paper background) =======================
const Paper: React.FC<{night?: number; children: React.ReactNode; a: number; b: number; bg?: string}> = ({night = 0, children, a, b, bg}) => {
	const t = useT();
	const s = lerp(1.0, 1.06, ease((t - a) / (b - a)));
	return (
		<AbsoluteFill style={{overflow: 'hidden'}}>
			{bg ? <AbsoluteFill style={{background: bg}} /> : <Img src={staticFile('img/paper.jpg')} style={{position: 'absolute', width: 1080, height: 1920}} />}
			<AbsoluteFill style={{transform: `scale(${s})`}}>{children}</AbsoluteFill>
			{night > 0 && <AbsoluteFill style={{background: '#2b4282', mixBlendMode: 'multiply', opacity: night * 0.75}} />}
		</AbsoluteFill>
	);
};

const Flashlight: React.FC<{x: number; y: number; ang: number; on: number}> = ({x, y, ang, on}) => (
	<div
		style={{
			position: 'absolute',
			left: x,
			top: y,
			width: 0,
			height: 0,
			transform: `rotate(${ang}deg)`,
			opacity: on,
		}}
	>
		<div style={{position: 'absolute', left: 0, top: -170, width: 520, height: 340, background: 'radial-gradient(ellipse at 0% 50%, rgba(255,246,190,.75), rgba(255,246,190,0) 70%)', clipPath: 'polygon(0 45%, 100% 0, 100% 100%, 0 55%)', mixBlendMode: 'screen'}} />
	</div>
);

const InmateRow = ['morris', 'clarence', 'john', 'west'];

type Stage = {a: number; b: number; el: React.ReactNode};
const STAGES: Stage[] = [
	// P2 — no doors broken, no guard heard, fake heads
	{
		a: P[2],
		b: c2.searched,
		el: (
			<Paper a={P[2]} b={c2.searched}>
				<Pop at={c2.doors} x={330} y={760}>
					<Bars size={300} />
				</Pop>
				<Tag at={c2.doors + 0.2} x={330} y={980} text="DOORS" size={40} />
				<Svg>
					<Check at={c2.broken} cx={420} cy={640} r={55} />
				</Svg>
				<Pop at={c2.guard} x={760} y={1040} anchor="bottom" bob={4}>
					<Spr src="guard" h={330} />
				</Pop>
				<Hand at={c2.heard} x={870} y={700} text="Zzz…" size={110} rot={-10} />
			</Paper>
		),
	},
	{
		a: c2.searched,
		b: PE[2],
		el: (
			<Paper a={c2.searched} b={PE[2]}>
				<StageCells heads={c2.heads} flashFrom={c2.searched + 0.3} />
			</Paper>
		),
	},
	// P6a — not the bars, not the walls
	{
		a: P[6],
		b: c6.water,
		el: (
			<Paper a={P[6]} b={c6.water}>
				<Pop at={c6.bars} x={300} y={800}>
					<Bars size={300} />
				</Pop>
				<Tag at={c6.bars + 0.15} x={300} y={1010} text="IRON BARS" size={40} />
				<Pop at={c6.walls} x={780} y={800}>
					<Wall size={320} />
				</Pop>
				<Tag at={c6.walls + 0.15} x={780} y={1010} text="HIGH WALLS" size={40} />
				<Svg>
					<XMark at={c6.bars + 0.6} cx={300} cy={800} r={120} />
					<XMark at={c6.walls + 0.5} cx={780} cy={800} r={120} />
				</Svg>
			</Paper>
		),
	},
	// P8 — the four men
	{
		a: P[8],
		b: PE[8] + 0.2,
		el: (
			<Paper a={P[8]} b={PE[8]}>
				<Pop at={c8.morris} x={220} y={1080} anchor="bottom" bob={4}>
					<Spr src="morris" h={330} />
				</Pop>
				<Hand at={c8.morris + 0.2} x={220} y={1125} text="Frank Morris" size={46} rot={-4} />
				<Pop at={c8.john} x={470} y={1080} anchor="bottom" bob={4}>
					<Spr src="john" h={330} />
				</Pop>
				<Hand at={c8.john + 0.1} x={470} y={1125} text="John Anglin" size={46} rot={-4} />
				<Pop at={c8.clarence} x={710} y={1080} anchor="bottom" bob={4}>
					<Spr src="clarence" h={330} />
				</Pop>
				<Hand at={c8.clarence + 0.1} x={730} y={1125} text="Clarence Anglin" size={44} rot={-4} />
				<Svg>
					<Draw d="M400 700 Q 590 600 780 700" at={c8.brothers} dur={0.6} color="#fff" w={7} />
				</Svg>
				<Hand at={c8.brothers + 0.3} x={590} y={590} text="brothers" size={70} rot={0} />
				<Pop at={c8.west} x={920} y={700} anchor="bottom" bob={4} scale={0.7}>
					<Spr src="west" h={330} />
				</Pop>
				<Tag at={c8.fourth} x={920} y={420} text="#4" size={52} bg="#ffd21f" />
				<Hand at={c8.west + 0.2} x={900} y={745} text="Allen West" size={60} rot={-4} />
			</Paper>
		),
	},
	// P9 — months of planning, digging the vents
	{
		a: P[9],
		b: c9.little,
		el: (
			<Paper a={P[9]} b={c9.little}>
				<CalendarFlip at={c9.months} />
			</Paper>
		),
	},
	{
		a: c9.little,
		b: PE[9] + 0.2,
		el: (
			<Paper a={c9.little} b={PE[9]}>
				<StageDig />
			</Paper>
		),
	},
	// P10 — tools + drill
	{
		a: P[10],
		b: PE[10] + 0.2,
		el: (
			<Paper a={P[10]} b={PE[10]}>
				<Pop at={c10.tools} x={260} y={620} rot={-20} bob={5}>
					<Spr src="spoon" h={260} />
				</Pop>
				<Pop at={c10.tools + 0.3} x={460} y={560} rot={15} bob={5}>
					<Spr src="spoon" h={200} flip />
				</Pop>
				<Tag at={c10.tools + 0.5} x={360} y={800} text="HOMEMADE TOOLS" size={40} />
				<Pop at={c10.fbi} x={830} y={480} rot={8} scale={0.55}>
					<FileFolder title="FBI · FILE" />
				</Pop>
				<Pop at={c10.drill} x={330} y={1040} bob={4}>
					<Spr src="drill" h={300} />
				</Pop>
				<Pop at={c10.vacuum} x={780} y={1020} bob={4}>
					<Spr src="vacuum" h={330} />
				</Pop>
				<Svg>
					<Draw d="M690 1000 Q 560 850 430 990" at={c10.vacuum + 0.4} dur={0.6} color="#ff4a3d" w={10} neon />
				</Svg>
				<Hand at={c10.vacuum + 0.6} x={560} y={830} text="motor" size={70} rot={-6} />
				<DrillShake at={c10.vacuum + 0.6} />
			</Paper>
		),
	},
	// P11a — half the plan
	{
		a: P[11],
		b: c11.crossing - 0.2,
		el: (
			<Paper a={P[11]} b={c11.crossing}>
				<ProgressHalf />
				<Pop at={c11.real} x={540} y={900}>
					<div style={{fontSize: 200}}>
						<Spr src="raft" h={240} />
					</div>
				</Pop>
				<Hand at={c11.real + 0.2} x={540} y={1080} text="the real challenge" size={78} rot={-4} />
			</Paper>
		),
	},
	// P12 — raincoats -> raft, measured
	{
		a: P[12],
		b: PE[12] + 0.2,
		el: (
			<Paper a={P[12]} b={PE[12]}>
				<StageRaft />
			</Paper>
		),
	},
	// P13 — the bed checks
	{
		a: P[13],
		b: PE[13] + 0.2,
		el: (
			<Paper a={P[13]} b={PE[13]}>
				<StageGuardCheck />
			</Paper>
		),
	},
	// P14 — genius
	{
		a: P[14] - 0.1,
		b: PE[14] + 0.2,
		el: (
			<Paper a={P[14]} b={PE[14]}>
				<GeniusBulb />
			</Paper>
		),
	},
	// P15 — fake heads recipe, then in the beds
	{
		a: P[15],
		b: c15.tucked,
		el: (
			<Paper a={P[15]} b={c15.tucked}>
				<Pop at={c15.plaster} x={200} y={660} bob={4}>
					<Spr src="plaster" h={220} />
				</Pop>
				<Tag at={c15.plaster + 0.15} x={200} y={820} text="PLASTER" size={34} />
				<Serif at={c15.paint - 0.2} x={350} y={660} text="+" size={110} font="Inter" weight={800} />
				<Pop at={c15.paint} x={500} y={660} bob={4}>
					<Spr src="paint" h={220} />
				</Pop>
				<Tag at={c15.paint + 0.15} x={500} y={820} text="PAINT" size={34} />
				<Serif at={c15.hair - 0.2} x={650} y={660} text="+" size={110} font="Inter" weight={800} />
				<Pop at={c15.hair} x={810} y={660} bob={4}>
					<Hair h={220} />
				</Pop>
				<Tag at={c15.hair + 0.15} x={810} y={820} text="REAL HAIR" size={34} />
				<Serif at={c15.heads - 0.2} x={540} y={920} text="=" size={130} font="Inter" weight={800} />
				<Pop at={c15.heads} x={540} y={1060} bob={5}>
					<Spr src="fakehead" h={260} />
				</Pop>
			</Paper>
		),
	},
	{
		a: c15.tucked,
		b: PE[15] + 0.2,
		el: (
			<Paper a={c15.tucked} b={PE[15]}>
				<CellPlan />
				{[0, 1, 2].map((i) => (
					<Pop key={i} at={c15.tucked + 0.3 + i * 0.2} x={bedPos(i).x} y={bedPos(i).y - 70} scale={0.9}>
						<Spr src="fakehead" h={95} shadow={false} />
					</Pop>
				))}
				<Hand at={c15.asleep} x={300} y={400} text="sound asleep…" size={78} rot={-6} />
				<Hand at={c15.asleep + 0.3} x={820} y={400} text="Zzz" size={90} rot={-8} />
			</Paper>
		),
	},
	// P17 — the escape through the vents (night)
	{
		a: P[17],
		b: PE[17] + 0.2,
		el: (
			<Paper a={P[17]} b={PE[17]} night={1}>
				<StageEscape />
			</Paper>
		),
	},
	// P18 — roof, down the back, over the fence (night)
	{
		a: P[18],
		b: PE[18] + 0.2,
		el: (
			<Paper a={P[18]} b={PE[18]} night={1}>
				<StageRoof />
			</Paper>
		),
	},
	// P21 — the morning check
	{
		a: P[21],
		b: PE[21] + 0.2,
		el: (
			<Paper a={P[21]} b={PE[21]}>
				<StageMorning />
			</Paper>
		),
	},
	// P22a — lockdown + FBI
	{
		a: P[22],
		b: c22.manhunt - 0.2,
		el: (
			<Paper a={P[22]} b={c22.manhunt}>
				<Siren a={P[22]} b={c22.manhunt} />
				<Pop at={c22.lockdown} x={540} y={480}>
					<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 120, color: '#fff', background: '#c62d22', padding: '6px 34px', borderRadius: 16, letterSpacing: 4, boxShadow: '0 12px 26px rgba(0,0,0,.4)'}}>LOCKDOWN</div>
				</Pop>
				<Pop at={c22.fbi} x={380} y={1150} anchor="bottom" bob={4}>
					<Spr src="fbi" h={360} />
				</Pop>
				<Pop at={c22.fbi + 0.3} x={760} y={950} rot={6} scale={0.75}>
					<FileFolder title="FBI · ESCAPE CASE" />
				</Pop>
			</Paper>
		),
	},
	// P24 — years of investigation
	{
		a: P[24],
		b: PE[24] + 0.2,
		el: (
			<Paper a={P[24]} b={PE[24]}>
				<YearCounter at={c24.years} />
				<Pop at={c24.icy} x={260} y={860}>
					<Thermo level={0.22} label="50°F" />
				</Pop>
				<Pop at={c24.currents} x={740} y={860} bob={4}>
					<svg width={360} height={260} viewBox="0 0 360 260">
						{[0, 1, 2, 3].map((i) => (
							<path key={i} d={`M10 ${40 + i * 60} Q 100 ${10 + i * 60} 180 ${40 + i * 60} T 350 ${40 + i * 60}`} stroke="#fff" strokeWidth="12" fill="none" strokeLinecap="round" strokeDasharray="60 30" strokeDashoffset={-0} />
						))}
					</svg>
				</Pop>
				<Hand at={c24.currents + 0.2} x={740} y={1040} text="strong currents" size={64} rot={-4} />
				<Tag at={c24.unlikely} x={540} y={1130} text="SURVIVAL: UNLIKELY" size={46} bg="#c62d22" color="#fff" />
				<Serif at={c24.proof} x={540} y={600} text="PROOF?" size={150} font="Inter" weight={800} />
				<Svg>
					<XMark at={c24.drowned} cx={540} cy={600} r={110} />
				</Svg>
			</Paper>
		),
	},
	// P25 — 1979: case closed, handed to US Marshals
	{
		a: P[25],
		b: PE[25] + 0.2,
		el: (
			<Paper a={P[25]} b={PE[25]}>
				<Serif at={c25.y1979} x={540} y={450} text="1979" size={210} />
				<CaseHandOff />
			</Paper>
		),
	},
	// P27 — two endings
	{
		a: P[27],
		b: PE[27] + 0.2,
		el: (
			<Paper a={P[27]} b={PE[27]}>
				<TwoEndings />
			</Paper>
		),
	},
	// P28 — montage
	{
		a: P[28],
		b: PE[28] + 0.2,
		el: (
			<Paper a={P[28]} b={PE[28]}>
				{['morris', 'john', 'clarence'].map((s, i) => (
					<Pop key={s} at={c28.three + i * 0.15} x={300 + i * 240} y={640} anchor="bottom" bob={4}>
						<Spr src={s} h={280} />
					</Pop>
				))}
				<Pop at={c28.months} x={200} y={780} rot={-12} bob={5}>
					<Spr src="drill" h={180} />
				</Pop>
				<Pop at={c28.months + 0.2} x={420} y={820} rot={8} bob={5}>
					<Spr src="raincoat" h={190} />
				</Pop>
				<Pop at={c28.months + 0.4} x={650} y={790} rot={-6} bob={5}>
					<Spr src="fakehead" h={180} />
				</Pop>
				<Pop at={c28.months + 0.6} x={870} y={810} rot={10} bob={5}>
					<Spr src="paddle" h={220} />
				</Pop>
				<Pop at={c28.escapes} x={540} y={1040} scale={0.5} rot={-4}>
					<Newspaper />
				</Pop>
			</Paper>
		),
	},
];

// ---------- stage sub-scenes ----------
function StageCells({heads, flashFrom}: {heads: number; flashFrom: number}) {
	const t = useT();
	const sweep = (t - flashFrom) / 2.4;
	return (
		<>
			<CellPlan occupied={[true, true, true, false]} />
			{[0, 1, 2].map((i) => (
				<Pop key={i} at={heads + i * 0.12} x={bedPos(i).x} y={bedPos(i).y - 70} scale={0.9}>
					<Spr src="fakehead" h={95} shadow={false} />
				</Pop>
			))}
			<Svg>
				{[0, 1, 2].map((i) => (
					<Circle key={i} at={heads + 0.3 + i * 0.12} cx={bedPos(i).x} cy={bedPos(i).y - 70} rx={70} ry={58} />
				))}
			</Svg>
			<Flashlight x={540} y={1100} ang={-90 + Math.sin(clamp(sweep, 0, 1) * Math.PI * 1.5) * 50} on={clamp(sweep * 4) * (t < heads ? 1 : 0.6)} />
			<Serif at={heads + 0.2} x={540} y={380} text="FAKE HEADS" size={110} font="Inter" weight={800} />
		</>
	);
}

function CalendarFlip({at}: {at: number}) {
	const t = useT();
	const months = ['DEC', 'JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN'];
	const k = clamp((t - at - 0.2) / 2.6) * (months.length - 1);
	const i = Math.min(months.length - 1, Math.floor(k));
	return (
		<>
			<Pop at={at} x={540} y={640}>
				<Calendar month={months[i]} size={420} flip={i < months.length - 1 ? k - i : 0} />
			</Pop>
			<Hand at={at + 0.4} x={540} y={980} text="months of planning" size={86} rot={-4} />
			{['morris', 'john', 'clarence', 'west'].map((s, n) => (
				<Pop key={s} at={at + 1.2 + n * 0.12} x={210 + n * 220} y={1170} anchor="bottom" scale={0.55}>
					<Spr src={s} h={260} />
				</Pop>
			))}
		</>
	);
}

function StageDig() {
	const t = useT();
	const v = clamp((t - c9.vents) / 2.2);
	return (
		<>
			<CellPlan vent={v} />
			{InmateRow.map((s, i) => (
				<Pop key={s} at={c9.little + 0.1 + i * 0.1} x={cellCenter(i).x + 40} y={cellCenter(i).y + 120} anchor="bottom" scale={0.5} bob={3}>
					<Spr src={s} h={260} />
				</Pop>
			))}
			<Svg>
				{[0, 1, 2, 3].map((i) => (
					<Circle key={i} at={c9.vents + i * 0.1} cx={ventPos(i).x + 18} cy={ventPos(i).y} rx={60} ry={40} />
				))}
				{[0, 1, 2].map((i) => (
					<Draw key={i} d={`M${cellCenter(i).x + 18} ${cellCenter(i).y - 60} L ${ventPos(i).x + 18} ${ventPos(i).y} L ${ventPos(i).x + 18} ${CELL.y0 + 70} L ${CELL.x0 + CELL.cw * 4 - 40} ${CELL.y0 + 70}`} at={c9.carving + i * 0.15} dur={1.4} color="#ff4a3d" w={12} neon />
				))}
			</Svg>
			<Hand at={c9.corridor} x={540} y={400} text="utility corridor" size={84} rot={-3} />
			<Hand at={c9.vents + 0.2} out={c9.corridor - 0.1} x={540} y={400} text="air vents → widened" size={64} rot={-3} />
		</>
	);
}

function DrillShake({at}: {at: number}) {
	const t = useT();
	if (t < at || t > at + 1.6) return null;
	const j = Math.sin(t * 90) * 6;
	return <div style={{position: 'absolute', left: 120 + j, top: 1080, fontFamily: 'Caveat', fontSize: 80, color: '#fff', textShadow: '0 3px 10px rgba(0,0,0,.5)'}}>brrrr!</div>;
}

function ProgressHalf() {
	const t = useT();
	const v = 0.5 * easeOut((t - c11.half + 0.2) / 0.8);
	return (
		<Pop at={P[11]} x={540} y={580}>
			<Progress v={Math.max(0, v)} label="ESCAPE PLAN" />
		</Pop>
	);
}

function StageRaft() {
	const t = useT();
	const n = Math.floor(clamp((t - c12.fifty) / 1.6) * 50);
	const formed = t > c12.raft;
	return (
		<>
			{!formed &&
				Array.from({length: 14}).map((_, i) => {
					const at = c12.fifty + i * 0.1;
					const fall = easeOut((t - at) / 0.6);
					if (t < at) return null;
					return (
						<div key={i} style={{position: 'absolute', left: 160 + ((i * 137) % 760), top: lerp(-200, 650 + ((i * 53) % 260), fall), transform: `translate(-50%,-50%) rotate(${(i * 47) % 60 - 30}deg)`}}>
							<Spr src="raincoat" h={170} />
						</div>
					);
				})}
			{t > c12.fifty && !formed && (
				<div style={{position: 'absolute', left: 0, right: 0, top: 420, textAlign: 'center', fontFamily: 'Inter', fontWeight: 800, fontSize: 150, color: '#fff', textShadow: '0 5px 14px rgba(0,0,0,.45)'}}>
					{n >= 50 ? '50+' : n}
					<span style={{fontSize: 60}}> raincoats</span>
				</div>
			)}
			{formed && (
				<>
					<Pop at={c12.raft} x={540} y={860}>
						<Spr src="raft" h={420} />
					</Pop>
					<Pop at={c12.fbi} x={880} y={470} rot={8} scale={0.42}>
						<FileFolder title="FBI · FILE" />
					</Pop>
					<Pop at={c12.six - 0.2} x={540} y={1110}>
						<Ruler len={460} label="6 FEET WIDE" />
					</Pop>
					<Pop at={c12.fourteen - 0.2} x={180} y={860} rot={-90}>
						<Ruler len={520} label="14 FEET LONG" />
					</Pop>
					<Pop at={c12.paddles} x={890} y={880} rot={20} bob={4}>
						<Spr src="paddle" h={300} />
					</Pop>
					<Pop at={c12.vests} x={260} y={430} bob={4}>
						<Spr src="lifevest" h={220} />
					</Pop>
					<Pop at={c12.vests + 0.2} x={470} y={450} bob={4}>
						<Spr src="lifevest" h={200} flip />
					</Pop>
				</>
			)}
		</>
	);
}

function StageGuardCheck() {
	const t = useT();
	const walk = clamp((t - c13.guards) / 4.5);
	const gx = lerp(80, 1000, walk);
	const red = t > c13.empty ? clamp((t - c13.empty) / 0.4) : 0;
	return (
		<>
			<CellPlan red={[1]} redAmt={red} occupied={[true, t < c13.empty, true, true]} />
			<Flashlight x={gx} y={1180} ang={-90 + Math.sin(t * 2) * 25} on={t > c13.guards ? 1 : 0} />
			<Pop at={c13.guards} pos={() => [gx, 1215]} x={0} y={0} anchor="bottom" scale={0.62}>
				<Spr src="guard" h={300} />
			</Pop>
			<Hand at={c13.guards + 0.4} out={c13.over} x={540} y={400} text="bed checks every night" size={74} rot={-3} />
			<Tag at={c13.empty + 0.1} x={cellCenter(1).x} y={cellCenter(1).y} text="EMPTY!" size={44} bg="#c62d22" color="#fff" />
			<Svg>
				<XMark at={c13.over} cx={540} cy={850} r={330} w={26} />
			</Svg>
			<Tag at={c13.over + 0.3} x={540} y={400} text="PLAN OVER" size={56} bg="#c62d22" color="#fff" />
		</>
	);
}

function GeniusBulb() {
	const t = useT();
	return (
		<>
			<Pop at={P[14]} x={540} y={820}>
				<Bulb glow={clamp((t - c14.genius) / 0.2)} />
			</Pop>
			<Hand at={c14.genius} x={540} y={1080} text="something genius" size={96} rot={-4} />
		</>
	);
}

function StageEscape() {
	const t = useT();
	const path = (i: number) => [
		[cellCenter(i).x + 18, cellCenter(i).y],
		[ventPos(i).x + 18, ventPos(i).y],
		[ventPos(i).x + 18, CELL.y0 + 70],
		[CELL.x0 + CELL.cw * 4 - 40, CELL.y0 + 70],
		[1040, CELL.y0 - 120],
	];
	const along = (pts: number[][], k: number): [number, number] => {
		const seg = pts.length - 1;
		const f = clamp(k) * seg;
		const s = Math.min(seg - 1, Math.floor(f));
		const u = f - s;
		return [lerp(pts[s][0], pts[s + 1][0], u), lerp(pts[s][1], pts[s + 1][1], u)];
	};
	const names = ['morris', 'clarence', 'john'];
	return (
		<>
			<CellPlan vent={1} occupied={[true, true, true, true]} />
			{[0, 1, 2].map((i) => (
				<Pop key={`h${i}`} at={P[17]} x={bedPos(i).x} y={bedPos(i).y - 70} scale={0.9} fade>
					<Spr src="fakehead" h={95} shadow={false} />
				</Pop>
			))}
			<Svg>
				{[0, 1, 2].map((i) => (
					<Draw key={i} d={path(i).map((p, k) => `${k ? 'L' : 'M'}${p[0]} ${p[1]}`).join(' ')} at={c17.slipped + i * 0.2} dur={3.2} color="#ff4a3d" w={11} neon />
				))}
			</Svg>
			{names.map((s, i) => (
				<Pop key={s} at={c17.slipped - 0.3} x={0} y={0} pos={(tt) => along(path(i), (tt - c17.slipped - i * 0.2) / 3.6)} out={c17.west + 0.8} scale={0.4}>
					<Spr src={s} h={260} />
				</Pop>
			))}
			<Pop at={c17.west} x={cellCenter(3).x} y={cellCenter(3).y + 40} scale={0.55} bob={6}>
				<Spr src="west" h={260} />
			</Pop>
			<Hand at={c17.west + 0.2} x={cellCenter(3).x - 40} y={1140} text="Allen West" size={64} rot={-4} />
			<Tag at={c17.couldnt} x={cellCenter(3).x - 60} y={cellCenter(3).y - 170} text="STUCK!" size={44} bg="#ffd21f" />
			<Hand at={c17.left} x={480} y={390} text="left behind…" size={90} rot={-4} />
		</>
	);
}

function StageRoof() {
	const t = useT();
	const route = 'M300 1100 L 300 690 L 520 610 L 760 690 L 800 1100 L 900 1100 L 960 1170';
	const pts = [
		[300, 1100], [300, 690], [520, 610], [760, 690], [800, 1100], [900, 1100], [960, 1170],
	];
	const along = (k: number): [number, number] => {
		const seg = pts.length - 1;
		const f = clamp(k) * seg;
		const s = Math.min(seg - 1, Math.floor(f));
		const u = f - s;
		return [lerp(pts[s][0], pts[s + 1][0], u), lerp(pts[s][1], pts[s + 1][1], u)];
	};
	const k = (tt: number) => {
		// pace the climb to the narration
		if (tt < c18.roof) return 0.33 * clamp((tt - c18.climbed) / (c18.roof - c18.climbed));
		if (tt < c18.down) return 0.33 + 0.17 * clamp((tt - c18.roof) / (c18.down - c18.roof));
		return 0.5 + 0.5 * clamp((tt - c18.down) / (c18.fence + 0.8 - c18.down));
	};
	return (
		<>
			<Pop at={P[18]} x={540} y={1150} anchor="bottom">
				<Cellhouse h={700} />
			</Pop>
			<Pop at={c18.fence - 0.4} x={930} y={1150}>
				<Fence w={300} />
			</Pop>
			<Svg>
				<Draw d={route} at={c18.climbed} dur={c18.fence - c18.climbed + 0.6} color="#ff4a3d" w={12} neon />
			</Svg>
			{['morris', 'john', 'clarence'].map((s, i) => (
				<Pop key={s} at={c18.climbed} x={0} y={0} pos={(tt) => along(k(tt - i * 0.25))} anchor="bottom" scale={0.42}>
					<Spr src={s} h={260} />
				</Pop>
			))}
			<Hand at={c18.roof} out={c18.down} x={520} y={440} text="the roof" size={84} rot={-4} />
			<Hand at={c18.fence} x={540} y={440} text="over the fence" size={70} rot={-4} />
			<div style={{position: 'absolute', left: 820, top: 260}}>
				<Moon />
			</div>
		</>
	);
}

function StageMorning() {
	const t = useT();
	const lift = clamp((t - c21.checked - 0.4) / 0.6);
	return (
		<>
			<CellPlan occupied={[t < c21.gone, t < c21.gone, t < c21.gone, true]} red={[0, 1, 2]} redAmt={t > c21.gone ? clamp((t - c21.gone) / 0.4) : 0} />
			{[0, 1, 2].map((i) => {
				const roll = t > c21.heads ? easeOut((t - c21.heads - i * 0.1) / 0.8) : 0;
				return (
					<div key={i} style={{position: 'absolute', left: bedPos(i).x + roll * 70, top: bedPos(i).y - 70 + roll * 230, transform: `translate(-50%,-50%) rotate(${roll * 200}deg)`}}>
						<Spr src="fakehead" h={95} shadow={false} />
					</div>
				);
			})}
			<Pop at={c21.checked} x={540} y={1215} anchor="bottom" scale={0.62} bob={3}>
				<Spr src="guard" h={300} />
			</Pop>
			<Hand at={c21.morning} x={540} y={390} text="June 12, 1962 — morning" size={70} rot={-3} />
			<Tag at={c21.gone + 0.1} x={540} y={cellCenter(1).y - 40} text="3 INMATES GONE" size={52} bg="#c62d22" color="#fff" />
			<Pop at={c21.fooled} x={540} y={880} rot={-8}>
				<div style={{border: '12px solid #c62d22', color: '#c62d22', fontFamily: 'Inter', fontWeight: 800, fontSize: 130, padding: '0 30px', borderRadius: 14, background: 'rgba(255,255,255,.75)'}}>FOOLED!</div>
			</Pop>
			{lift > 0 && null}
		</>
	);
}

function Siren({a, b}: {a: number; b: number}) {
	const t = useT();
	if (t < a || t > b) return null;
	const ph = Math.floor((t - a) * 3) % 2;
	return <AbsoluteFill style={{background: ph ? 'rgba(220,40,40,.28)' : 'rgba(40,90,230,.28)'}} />;
}

function YearCounter({at}: {at: number}) {
	const t = useT();
	const y = Math.round(lerp(1962, 1979, clamp((t - at) / 6)));
	if (t < at) return null;
	return (
		<Pop at={at} x={540} y={420}>
			<div style={{fontFamily: 'Tiro', fontSize: 170, color: '#fff', textShadow: '0 5px 14px rgba(0,0,0,.45)'}}>{y}</div>
		</Pop>
	);
}

function CaseHandOff() {
	const t = useT();
	const st = t > c25.closed ? easeOut((t - c25.closed) / 0.25) : 0;
	const slide = easeOut((t - c25.handed) / 1.0);
	return (
		<>
			<Pop at={c25.y1979 + 0.4} x={0} y={0} pos={() => [lerp(540, 330, slide), lerp(820, 880, slide)]} scale={lerp(1, 0.6, slide)}>
				<FileFolder stamp={st} />
			</Pop>
			<Pop at={c25.handed + 0.4} x={800} y={1110} anchor="bottom" bob={3}>
				<Spr src="marshal" h={380} />
			</Pop>
			<Tag at={c25.marshals} x={780} y={1150} text="U.S. MARSHALS" size={50} bg="#1f3a68" color="#fff" />
			<Svg>
				<Draw d="M470 900 Q 600 840 680 940" at={c25.handed + 0.1} dur={0.6} color="#fff" w={8} />
			</Svg>
		</>
	);
}

function TwoEndings() {
	const t = useT();
	return (
		<>
			<div style={{position: 'absolute', left: 540, top: 0, width: 540, height: 1920, background: '#7f97a4'}} />
			<div style={{position: 'absolute', left: 536, top: 0, width: 8, height: 1920, background: '#fff', opacity: 0.8}} />
			{['morris', 'john', 'clarence'].map((s, i) => (
				<Pop key={s} at={c27.make + i * 0.15} x={150 + i * 130} y={1050} anchor="bottom" scale={0.62} bob={3}>
					<Spr src={s} h={300} />
				</Pop>
			))}
			<Tag at={c27.lives} x={270} y={1150} text="NEW LIVES?" size={50} bg="#35c46a" color="#fff" />
			<Pop at={c27.or} x={810} y={950} bob={8} rot={Math.sin(t * 2) * 6}>
				<Spr src="raft" h={260} />
			</Pop>
			<Tag at={c27.swallowed} x={810} y={1150} text="LOST AT SEA?" size={50} bg="#c62d22" color="#fff" />
			<Serif at={c27.swallowed + 0.6} x={540} y={600} text="?" size={260} font="Inter" weight={800} />
		</>
	);
}

// ======================= MAP-SCENE ELEMENTS (world space) =======================
const ax = A.x;
const ay = A.y;
const currents = (at: number, out: number) =>
	[0, 1, 2, 3, 4].map((i) => {
		const r = 34 + i * 16;
		const d = `M ${ax - r} ${ay} A ${r} ${r * 0.7} 0 1 1 ${ax + r} ${ay} A ${r} ${r * 0.7} 0 1 1 ${ax - r} ${ay}`;
		return <Draw key={i} d={d} at={at + i * 0.1} dur={0.8} out={out} color="#e9f6ff" w={6} dash="26 22" flow={60 + i * 12} opacity={0.75} />;
	});

const WorldItems: React.FC = () => {
	const t = useT();
	const boatPos = (i: number, tt: number): [number, number] => {
		const base = [
			[1000, 1300], [1250, 1250], [1150, 1100], [900, 1500], [1350, 1550],
		][i];
		return [base[0] + Math.sin(tt * 0.4 + i) * 60, base[1] + Math.cos(tt * 0.35 + i * 2) * 40];
	};
	return (
		<>
			{/* P1 three inmates vanish */}
			<Win a={0} b={P[2]}>
				{['morris', 'john', 'clarence'].map((s, i) => (
					<Pop key={s} at={c1.inmates + 0.1 + i * 0.15} out={c1.vanished + 0.15 + i * 0.08} x={ax - 40 + i * 40} y={ay + 4} anchor="bottom" bob={3}>
						<Spr src={s} h={190} />
					</Pop>
				))}
				{[0, 1, 2].map((i) => (
					<Poof key={i} at={c1.vanished + 0.15 + i * 0.08} x={ax - 40 + i * 40} y={ay - 14} />
				))}
			</Win>
			{/* P3 across the water to freedom? */}
			<Win a={P[3]} b={PE[3]}>
				<Svg w={2048} h={2560}>
					<Draw d={`M${ax} ${ay + 8} C ${ax + 30} ${ay + 90}, ${ax - 30} ${ay + 170}, ${SF_SHORE.x} ${SF_SHORE.y}`} at={c3.across} dur={1} color="#fff" w={9} dash="24 18" />
				</Svg>
				<Tag at={c3.freedom} x={SF_SHORE.x + 60} y={SF_SHORE.y - 40} text="FREEDOM?" size={52} bg="#35c46a" color="#fff" />
			</Win>
			{/* P4 Alcatraz label */}
			<Win a={P[4]} b={PE[4]}>
				<Hand at={c4.alcatraz} x={ax - 80} y={ay - 80} text="Alcatraz" size={110} rot={-8} />
				<Svg w={2048} h={2560}>
					<Draw d={`M${ax - 60} ${ay - 55} Q ${ax - 40} ${ay - 25} ${ax - 12} ${ay - 8}`} at={c4.alcatraz + 0.4} dur={0.4} color="#fff" w={6} />
				</Svg>
			</Win>
			{/* P5 bay + city + the prison */}
			<Win a={P[5]} b={PE[5]}>
				<Svg w={2048} h={2560}>
					<Circle at={c5.tiny} out={c5.toughest - 0.8} cx={ax} cy={ay} rx={60} ry={40} />
					{[
						[620, 1250], [1650, 1250], [1500, 2000],
					].map(([sx, sy], i) => (
						<Draw key={i} d={`M${sx} ${sy} L ${ax + (sx - ax) * 0.12} ${ay + (sy - ay) * 0.12}`} at={c5.sent + i * 0.2} dur={1.4} color="#ff4a3d" w={10} neon />
					))}
				</Svg>
				<Hand at={c5.sf} x={SF_CITY.x} y={SF_CITY.y - 220} text="San Francisco" size={120} rot={-6} />
				<Pop at={c5.toughest} x={ax + 2} y={ay + 10} anchor="bottom">
					<Cellhouse h={460} />
				</Pop>
				<Pop at={c5.secure} x={ax - 22} y={ay - 4} anchor="bottom">
					<Spr src="lighthouse" h={240} />
				</Pop>
				<Pop at={c5.secure + 0.25} x={ax + 24} y={ay + 12} anchor="bottom">
					<Spr src="watchtower" h={230} />
				</Pop>
				{[
					[620, 1250], [1650, 1250], [1500, 2000],
				].map(([sx, sy], i) => (
					<Pop key={i} at={c5.sent + i * 0.2} x={0} y={0} pos={(tt) => { const k = easeOut((tt - c5.sent - i * 0.2) / 1.6); return [lerp(sx, ax + (sx - ax) * 0.15, k), lerp(sy, ay + (sy - ay) * 0.15, k)]; }} anchor="bottom" scale={0.5}>
						<Spr src={['west', 'john', 'morris'][i]} h={260} />
					</Pop>
				))}
			</Win>
			{/* P6-7 the water */}
			<Win a={c6.water} b={PE[7]}>
				<Svg w={2048} h={2560}>
					{currents(c6.currents - 0.4, PE[7])}
					<Draw d={`M${ax} ${ay + 8} C ${ax + 30} ${ay + 90}, ${ax - 30} ${ay + 170}, ${SF_SHORE.x} ${SF_SHORE.y}`} at={c6.cross} dur={1.2} color="#fff" w={9} dash="24 18" />
					<XMark at={c6.impossible} cx={ax + 2} cy={ay + 130} r={26} w={16} />
				</Svg>
				<Tag at={c6.mainland} x={SF_SHORE.x + 70} y={ay + 150} text="1.25 MILES" size={44} />
				<Hand at={c6.mainland} x={SF_SHORE.x - 90} y={SF_SHORE.y - 30} text="mainland" size={90} rot={-6} />
			</Win>
			{/* P11b the water is the real challenge */}
			<Win a={c11.crossing - 0.3} b={PE[11]}>
				<Svg w={2048} h={2560}>{currents(c11.crossing - 0.2, PE[11] + 0.2)}</Svg>
			</Win>
			{/* P16 the night: prison on the island */}
			<Win a={P[16]} b={PE[16]}>
				<Pop at={P[16]} x={ax + 2} y={ay + 10} anchor="bottom" fade>
					<Cellhouse h={260} />
				</Pop>
			</Win>
			{/* P19 edge of the island, raft, the bay */}
			<Win a={P[19]} b={PE[19]}>
				<Pop at={P[19]} x={ax - 6} y={ay - 6} anchor="bottom" fade>
					<Cellhouse h={380} />
				</Pop>
				{['morris', 'john', 'clarence'].map((s, i) => (
					<Pop key={s} at={c19.edge + i * 0.12} x={ax + 18 + i * 3} y={ay + 14 + i * 2} anchor="bottom" scale={0.45}>
						<Spr src={s} h={260} />
					</Pop>
				))}
				<Pop at={c19.raft} x={ax + 30} y={ay + 24} rot={-20} scale={0.5} bob={4}>
					<Spr src="raft" h={260} />
				</Pop>
				<Svg w={2048} h={2560}>{currents(c19.standing, PE[19] + 0.2)}</Svg>
				<Serif at={c19.bay} x={ax + 40} y={ay + 90} text="THE BAY" size={110} font="Inter" weight={800} out={PE[19]} />
			</Win>
			{/* P20 route to Angel Island and the mainland */}
			<Win a={P[20]} b={PE[20]}>
				<Svg w={2048} h={2560}>
					<Draw d={`M${ax} ${ay} C ${ax - 10} ${ay - 200}, ${ANGEL.x + 60} ${ANGEL.y + 220}, ${ANGEL.x + 30} ${ANGEL.y + 70}`} at={P[20] + 0.3} dur={2.2} color="#ff4a3d" w={10} dash="22 16" />
					<Draw d={`M${ANGEL.x - 10} ${ANGEL.y - 40} C ${ANGEL.x - 30} ${ANGEL.y - 120}, ${TIBURON.x + 30} ${TIBURON.y + 120}, ${TIBURON.x} ${TIBURON.y}`} at={c20.mainland} dur={1.4} color="#ff4a3d" w={10} dash="22 16" />
				</Svg>
				<Hand at={c20.angel} x={ANGEL.x} y={ANGEL.y - 90} text="Angel Island" size={110} rot={-6} />
				<Hand at={c20.mainland + 0.3} x={TIBURON.x + 40} y={TIBURON.y - 60} text="mainland" size={110} rot={-6} />
				<Pop at={P[20] + 0.3} x={0} y={0} pos={(tt) => { const k = easeOut((tt - P[20] - 0.3) / 3); return [lerp(ax, ANGEL.x + 40, k), lerp(ay, ANGEL.y + 120, k)]; }} rot={-30} scale={0.38}>
					<Spr src="raft" h={260} />
				</Pop>
			</Win>
			{/* P22-23 manhunt across the bay */}
			<Win a={c22.manhunt - 0.3} b={PE[23]}>
				{[0, 1, 2, 3, 4].map((i) => (
					<Pop key={i} at={c22.manhunt + i * 0.2} x={0} y={0} pos={(tt) => boatPos(i, tt)} scale={0.6}>
						<Spr src="boat" h={200} />
					</Pop>
				))}
				<Svg w={2048} h={2560}>
					{[0, 1, 2, 3, 4].map((i) => {
						const k = ((t - c22.manhunt - i * 0.5) % 2.2) / 2.2;
						if (t < c22.manhunt + i * 0.5) return null;
						const [bx, by] = boatPos(i, t);
						return <circle key={i} cx={bx} cy={by} r={20 + k * 160} fill="none" stroke="#fff" strokeWidth={4} opacity={(1 - k) * 0.8} />;
					})}
				</Svg>
				<Hand at={c22.bay} x={1150} y={1020} text="San Francisco Bay" size={84} rot={-4} />
				<Pop at={c23.paddles} x={ANGEL.x + 90} y={ANGEL.y + 170} rot={30} scale={0.5} bob={4}>
					<Spr src="paddle" h={260} />
				</Pop>
				<Svg w={2048} h={2560}>
					<Circle at={c23.paddles + 0.2} cx={ANGEL.x + 90} cy={ANGEL.y + 170} rx={70} ry={50} />
				</Svg>
				<Tag at={c23.paddles + 0.4} x={ANGEL.x + 90} y={ANGEL.y + 260} text="PADDLE PIECES FOUND" size={40} />
			</Win>
		</>
	);
};

// ======================= HUD (screen space over the map) =======================
const Hud: React.FC = () => {
	const t = useT();
	const impStrike = clamp((t - c7.determined) / 0.4);
	return (
		<>
			<Win a={0} b={P[2]}>
				<Serif at={c1.secure - 0.4} out={P[2] - 0.2} x={540} y={420} text="ALCATRAZ" size={150} font="Inter" weight={800} spacing={6} />
				<Hand at={c1.secure} out={P[2] - 0.2} x={540} y={560} text="America's most secure prison" size={70} rot={-3} />
			</Win>
			<Win a={P[3]} b={PE[3]}>
				<Serif at={c3.how} out={PE[3]} x={300} y={520} text="?" size={220} font="Inter" weight={800} rot={-12} color="#ffd21f" />
				<Serif at={c3.question} out={PE[3]} x={790} y={430} text="?" size={260} font="Inter" weight={800} rot={10} color="#ffd21f" />
			</Win>
			<Win a={P[4]} b={PE[4]}>
				<Serif at={c4.june} out={c4.alcatraz - 0.3} x={540} y={520} text="June 11, 1962" size={140} />
				<Pop at={c4.stunned} out={PE[4] + 0.1} x={540} y={900} rot={-4} scale={1.1}>
					<Newspaper />
				</Pop>
			</Win>
			<Win a={c6.water} b={PE[7]}>
				<Pop at={c6.freezing} out={c6.even} x={180} y={720}>
					<Thermo level={0.2} label="FREEZING" />
				</Pop>
				<Tag at={c6.currents} out={c6.even} x={760} y={480} text="FAST CURRENTS" size={46} bg="#1f5f8f" color="#fff" />
				{t > c6.impossible + 0.3 && (
					<Pop at={c6.impossible + 0.3} out={PE[7] + 0.1} x={540} y={520}>
						<div style={{position: 'relative', fontFamily: 'Inter', fontWeight: 800, fontSize: 150, color: '#fff', textShadow: '0 6px 16px rgba(0,0,0,.5)', letterSpacing: 2}}>
							<span style={{opacity: 1 - impStrike * 0.6}}>IM</span>
							<span>POSSIBLE</span>
							{t > c7.impossible && <span style={{color: '#ffd21f'}}>?</span>}
							<div style={{position: 'absolute', left: -8, top: 78, height: 18, width: impStrike * 230, background: '#e8352b', borderRadius: 9}} />
						</div>
					</Pop>
				)}
			</Win>
			<Win a={c11.crossing - 0.3} b={PE[11]}>
				<Tag at={c11.crossing} out={PE[11]} x={540} y={520} text="CROSSING THE WATER" size={58} bg="#1f5f8f" color="#fff" />
			</Win>
			<Win a={P[16]} b={PE[16]}>
				<Pop at={P[16] + 0.4} x={860} y={300} fade>
					<Moon />
				</Pop>
				<Serif at={c16.june} out={PE[16]} x={540} y={520} text="June 11, 1962" size={140} />
				<Hand at={c16.time} out={PE[16] + 0.1} x={540} y={680} text="it was time." size={100} rot={-4} />
			</Win>
			<Win a={P[19]} b={PE[20]}>
				<Pop at={P[19]} x={860} y={300} fade>
					<Moon />
				</Pop>
			</Win>
			<Win a={c20.happened} b={PE[20]}>
				<Fog from={c20.happened} to={PE[20] + 0.5} />
				<Serif at={c20.mystery} out={PE[20] + 0.3} x={540} y={760} text="?" size={420} font="Inter" weight={800} color="#fff" />
			</Win>
			<Win a={c23.trace} b={PE[23]}>
				<Tag at={c23.trace} out={PE[23] + 0.1} x={540} y={520} text="NO TRACE OF THE 3 MEN" size={52} bg="#c62d22" color="#fff" />
			</Win>
			<Win a={P[26]} b={PE[26]}>
				<Fog from={P[26]} to={PE[26] + 0.4} />
				<Serif at={c26.question} out={PE[26] + 0.2} x={540} y={820} text="?" size={460} font="Inter" weight={800} color="#ffd21f" />
			</Win>
			<Win a={P[29]} b={END + 3}>
				<Fog from={P[29] + 1} to={END + 3} />
				<Serif at={P[29] + 0.3} x={540} y={430} text="ALCATRAZ" size={150} font="Inter" weight={800} spacing={6} />
				<Hand at={c29.history} x={540} y={570} text="June 11, 1962" size={84} rot={-3} />
				<Serif at={c29.mystery} x={540} y={900} text="?" size={320} font="Inter" weight={800} color="#ffd21f" />
			</Win>
		</>
	);
};

const Fog: React.FC<{from: number; to: number}> = ({from, to}) => {
	const t = useT();
	const o = clamp((t - from) / 1.2) * (1 - clamp((t - to) / 0.6));
	return <AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 55%, rgba(235,238,240,0) 20%, rgba(235,238,240,.85) 100%)', opacity: o * 0.9}} />;
};

// ======================= CAPTIONS =======================
const Captions: React.FC = () => {
	const t = useT();
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	const k = clamp((t - c.s) / 0.12);
	return (
		<div style={{position: 'absolute', left: 60, right: 60, top: 1200, textAlign: 'center', fontFamily: 'Inter', fontWeight: 600, fontSize: 50, color: '#fff', opacity: k, transform: `translateY(${(1 - k) * 8}px)`, textShadow: '0 2px 8px rgba(0,0,0,.75), 0 0 2px rgba(0,0,0,.9)'}}>
			{c.t}
		</div>
	);
};

// ======================= ROOT =======================
const stageOpacity = (i: number, t: number) => {
	const s = STAGES[i];
	const next = STAGES[i + 1];
	const fin = clamp((t - s.a) / 0.3);
	if (t <= s.b) return fin;
	const nextIsAdjacent = next && Math.abs(next.a - s.b) < 0.35;
	if (nextIsAdjacent) return t < next.a + 0.35 ? 1 : 0;
	return 1 - clamp((t - s.b) / 0.3);
};

export const AlcatrazVideo: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const ops = STAGES.map((_, i) => stageOpacity(i, t));
	const covered = ops.some((o) => o >= 1);
	const fadeIn = clamp(t / 0.4);
	const fadeOut = 1 - clamp((t - END - 1.2) / 1.2);
	return (
		<TCtx.Provider value={t}>
			<AbsoluteFill style={{background: '#000'}}>
				<AbsoluteFill style={{opacity: fadeIn * fadeOut}}>
					{!covered && (
						<>
							<MapWorld cam={track(t, CAM)} parch={track(t, PARCH)[0]} night={track(t, NIGHT)[0]}>
								<WorldItems />
							</MapWorld>
							<Hud />
						</>
					)}
					{STAGES.map((s, i) =>
						ops[i] > 0 ? (
							<AbsoluteFill key={i} style={{opacity: ops[i]}}>
								{s.el}
							</AbsoluteFill>
						) : null,
					)}
					<Captions />
				</AbsoluteFill>
			</AbsoluteFill>
			<Audio src={staticFile('voiceover.mp3')} />
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.16 * (1 - clamp((f / fps - END - 0.5) / 2.5))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(9 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</TCtx.Provider>
	);
};
