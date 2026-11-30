// D.B. Cooper — full timeline. Every visual and sound is cued to a spoken word via w(phrase, paragraph).
// Layout rule: all text lives between y=300 and y=1140 (captions sit at y≈1200), and no two labels share space.
import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import captions from '../captions.json';
import {Check, Circle, clamp, Draw, ease, easeOut, END, Hand, lerp, P, PE, Poof, Pop, Serif, Spr, Svg, Tag, TCtx, track, useT, w, Win, XMark} from './kit';
import {BigQ, Bill, NewsCard, Note, PlaneSide, PlaneTop, Pin, Rain, Stamp, Stars, Ticket} from './props';
import {MapWorld, PT} from './world';

// ======================= CUES =======================
const c1 = {hijacked: w('hijacked', 1), took: w('took', 1), jumped: w('jumped out', 1), thousands: w('thousands of feet', 1)};
const c2 = {strange: w('strange part', 2), body: w('His body', 2), chute: w('Neither was', 2), money: w('most of the money', 2), where: w('where did he go', 2)};
const c3 = {nov: w('November', 3), portland: w('Portland International', 3), suit: w('dark suit', 3), shirt: w('white shirt', 3), tie: w('black tie', 3), name: w('Dan Cooper', 3), ticket: w('one-way ticket', 3), calm: w('calm and quiet', 3), drink: w('ordered a drink', 3)};
const c4 = {takeoff: w('Shortly after takeoff', 4), attendant: w('flight attendant', 4), note: w('a note', 4), bomb: w('bomb', 4), wires: w('wires', 4), demands: w('his demands', 4), four: w('four parachutes', 4), dollars: w('two hundred thousand', 4), bills: w('twenty-dollar bills', 4)};
const c5 = {landed: w('landed in Seattle', 5), handed: w('handed over', 5), fbi: w('But the FBI', 5), serial: w('serial number', 5), every: w('every single bill', 5), passengers: w('let all the passengers', 5), crew: w('kept a few crew', 5)};
const c6 = {again: w('took off again', 6), mexico: w('Mexico City', 6), never: w('probably never', 6)};
const c7 = {cold: w('cold rainy night', 7), ten: w('ten thousand feet', 7), eight: w('8 p.m.', 7), between: w('between Seattle and Reno', 7), lowered: w('lowered the rear stairs', 7), strapped: w('strapped on', 7), jumped: w('jumped into', 7), with: w('With two hundred', 7)};
const c8 = {hours: w('Hours later', 8), reno: w('in Reno', 8), officers: w('officers rushed', 8), gone: w('was gone', 8)};
const c9 = {fbi: w('The FBI launched', 9), searchers: w('Searchers combed', 9), hundreds: w('Hundreds of people', 9), leads: w('thousands of leads', 9), never: w('never found', 9)};
const c10 = {y1980: w('in 1980', 10), boy: w('eight-year-old boy', 10), buried: w('buried in the sand', 10), columbia: w('Columbia River', 10), five: w('Five thousand eight hundred', 10), serial: w('serial numbers matched', 10)};
const c11 = {deeper: w('mystery deeper', 11), how: w('how did those bills', 11), rest: w('the rest of it', 11)};
const c12 = {y2016: w('In 2016', 12), years: w('after 45 years', 12), stopped: w('stopped actively', 12), solved: w('mystery was solved', 12)};
const c13 = {twist: w('one more twist', 13), ticket: w('bought his ticket', 13), name: w('The name', 13), db: w('D.B. Cooper', 13), mixup: w('media mix-up', 13)};
const c14 = {survived: w('survived the jump', 14), died: w('died that very night', 14)};
const c15 = {man: w('One man', 15), dollars: w('two hundred thousand', 15), leap: w('one leap', 15), mysteries: w('greatest mysteries', 15)};

// ======================= SOUND =======================
const SFX: [number, string, number][] = [];
(
	[
		[0, 'engine', 0.45], [c1.hijacked, 'hit', 0.55], [c1.took, 'pop', 0.5], [c1.jumped, 'whoosh', 0.55], [c1.jumped + 0.5, 'pop2', 0.5], [c1.thousands, 'pop', 0.45],
		[P[2] - 0.1, 'whoosh', 0.45], [c2.body, 'pop', 0.5], [c2.body + 0.4, 'stamp', 0.6], [c2.chute, 'pop', 0.5], [c2.chute + 0.4, 'stamp', 0.6], [c2.money, 'pop', 0.5], [c2.money + 0.4, 'stamp', 0.6], [c2.where, 'boom', 0.7],
		[P[3] - 0.1, 'whoosh', 0.45], [c3.nov, 'hit', 0.55], [c3.portland - 0.5, 'whoosh', 0.45], [c3.portland + 0.3, 'pop', 0.5], [c3.suit - 0.3, 'whoosh', 0.4], [c3.suit, 'pop', 0.45], [c3.shirt, 'pop2', 0.4], [c3.tie, 'pop2', 0.4], [c3.name, 'pencil', 0.45], [c3.ticket, 'pop', 0.5], [c3.calm, 'ding', 0.3], [c3.drink, 'pop', 0.45],
		[c4.takeoff - 0.2, 'engine', 0.45], [c4.attendant, 'pop', 0.5], [c4.note, 'page', 0.6], [c4.bomb, 'hit', 0.6], [c4.wires, 'pencil', 0.4], [c4.demands - 0.2, 'whoosh', 0.45], ...Array.from({length: 4}, (_, i) => [c4.four + i * 0.15, 'pop2', 0.4]), [c4.dollars, 'pop', 0.55], [c4.bills, 'pop', 0.55], [c4.bills + 0.2, 'ding', 0.35],
		[P[5] - 0.1, 'engine', 0.4], [c5.landed, 'pop', 0.5], [c5.handed, 'pop', 0.45], [c5.fbi - 0.2, 'whoosh', 0.45], [c5.serial, 'scrape', 0.35], [c5.every, 'ding', 0.4], [c5.passengers - 0.2, 'whoosh', 0.4], [c5.passengers + 0.2, 'steps', 0.5], [c5.crew, 'pop', 0.45],
		[P[6] - 0.1, 'engine', 0.45], [c6.mexico, 'swipe', 0.45], [c6.never, 'buzz', 0.35],
		[P[7], 'waves', 0.3], [c7.cold, 'pop2', 0.4], [c7.ten, 'pop2', 0.4], [c7.eight, 'tick', 0.5], [c7.between, 'swipe', 0.4], [c7.lowered - 0.2, 'whoosh', 0.45], [c7.lowered + 0.2, 'scrape', 0.45], [c7.strapped, 'pop', 0.45], [c7.jumped, 'whoosh', 0.6], [c7.jumped + 0.6, 'pop2', 0.5], [c7.with, 'ding', 0.35],
		[P[8] - 0.1, 'engine', 0.35], [c8.reno, 'pop', 0.5], [c8.officers, 'steps', 0.5], [c8.gone, 'swipe', 0.55], [c8.gone + 0.1, 'hit', 0.55],
		[P[9] - 0.1, 'whoosh', 0.45], [c9.fbi, 'pop', 0.5], [c9.searchers, 'ping', 0.35], [c9.searchers + 1, 'ping', 0.3], [c9.hundreds, 'pop', 0.45], [c9.leads, 'pop', 0.45], [c9.never, 'buzz', 0.35],
		[c10.y1980 - 0.2, 'whoosh', 0.5], [c10.y1980, 'hit', 0.6], [c10.boy, 'pop', 0.5], [c10.five - 0.2, 'whoosh', 0.4], [c10.five, 'sparkle', 0.5], [c10.serial, 'ding', 0.45],
		[P[11] - 0.1, 'whoosh', 0.45], [c11.how, 'pop', 0.45], [c11.rest, 'boom', 0.6],
		[P[12] - 0.1, 'whoosh', 0.45], [c12.y2016, 'hit', 0.6], [c12.stopped, 'stamp', 0.75], [c12.solved, 'buzz', 0.35],
		[P[13] - 0.1, 'whoosh', 0.45], [c13.ticket, 'pop', 0.5], [c13.name, 'page', 0.55], [c13.mixup, 'pop', 0.5],
		[P[14] - 0.1, 'whoosh', 0.45], [c14.survived, 'ding', 0.35], [c14.died, 'heartbeat', 0.55],
		[P[15] - 0.1, 'whoosh', 0.45], [c15.man, 'pop', 0.45], [c15.leap, 'whoosh', 0.45], [c15.mysteries, 'boom', 0.75],
	] as [number, string, number][]
).forEach(([t, n, v]) => SFX.push([t, n, v]));

// ======================= MAP CAMERA =======================
const [PDX, SEA, RNO, JMP, TEN, MEX] = [PT.portland, PT.seattle, PT.reno, PT.jump, PT.tena, PT.mexico_dir];
const CAM: number[][] = [
	[0, 2400, 2500, 0.22, 0],
	[P[3], 2400, 2500, 0.22, 0],
	[c3.portland - 0.6, 2250, 3000, 0.45, 0],
	[c3.portland + 0.6, PDX[0], PDX[1] - 60, 1.6, 0],
	[c3.suit, PDX[0], PDX[1] - 60, 1.7, 0],
	[P[5], 2220, 2260, 0.55, 0],
	[c5.handed - 0.4, 2240, 2000, 0.6, 0],
	[c5.fbi, SEA[0], SEA[1] + 40, 0.9, 0],
	[P[6], SEA[0], SEA[1] + 40, 0.9, 0],
	[c6.mexico, 2950, 5400, 0.13, 0],
	[PE[6], 3000, 5500, 0.12, 0],
	[c7.between + 1.2, 3050, 5400, 0.125, 0],
	[P[8], 3500, 7400, 0.15, 0],
	[c8.reno, RNO[0], RNO[1] - 300, 0.24, 0],
	[PE[8], RNO[0], RNO[1] - 300, 0.25, 0],
	[P[9], JMP[0], JMP[1] + 60, 1.3, 0],
	[PE[9], JMP[0], JMP[1] + 60, 1.7, 0],
	[c10.columbia - 0.8, 2060, 2980, 1.8, 0],
	[c10.columbia + 0.4, TEN[0] + 20, TEN[1] - 30, 3.4, 0],
	[c10.five, TEN[0] + 20, TEN[1] - 30, 3.5, 0],
	[P[11], 2080, 2975, 1.4, 0],
	[PE[11], 2085, 2975, 1.55, 0],
	[END + 2, 2085, 2975, 1.55, 0],
];
const NIGHT: number[][] = [[0, 0], [P[6], 0], [P[6] + 1.5, 1], [PE[8], 1], [P[9] + 0.5, 0]];

// route helpers
type Pt = [number, number];
const along = (pts: Pt[], k: number): [number, number, number] => {
	const L: number[] = [0];
	for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
	const d = clamp(k) * L[L.length - 1];
	let i = 1;
	while (i < pts.length - 1 && L[i] < d) i++;
	const u = (d - L[i - 1]) / (L[i] - L[i - 1] || 1);
	const x = lerp(pts[i - 1][0], pts[i][0], u);
	const y = lerp(pts[i - 1][1], pts[i][1], u);
	const ang = (Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]) * 180) / Math.PI + 90;
	return [x, y, ang];
};
const dpath = (pts: Pt[]) => pts.map((p, i) => `${i ? 'L' : 'M'}${p[0]} ${p[1]}`).join(' ');
const R_PDX_SEA: Pt[] = [PDX, [2200, 2600], [2280, 1900], SEA];
const R_SEA_RNO: Pt[] = [SEA, [2230, 2100], JMP, [2350, 4300], [3300, 7000], RNO];
const R_MEX: Pt[] = [SEA, [2230, 2100], JMP, [2350, 4300], [3300, 7000], MEX];

const PlaneOnRoute: React.FC<{pts: Pt[]; a: number; b: number; size?: number; out?: number}> = ({pts, a, b, size = 90, out}) => {
	const t = useT();
	if (t < a - 0.1 || (out !== undefined && t > out)) return null;
	const [x, y, ang] = along(pts, ease((t - a) / (b - a)));
	return (
		<Pop at={a - 0.1} x={x} y={y} rot={ang}>
			<PlaneTop size={size} />
		</Pop>
	);
};

// ======================= WORLD ITEMS =======================
const WorldItems: React.FC = () => {
	const t = useT();
	return (
		<>
			<Win a={P[3]} b={c3.suit}>
				<Pin x={PDX[0]} y={PDX[1]} at={c3.portland + 0.3} label="Portland Airport" color="#1f6fe0" />
			</Win>
			<Win a={P[5]} b={c5.fbi}>
				<Svg w={10} h={10}>
					<Draw d={dpath(R_PDX_SEA)} at={P[5]} dur={1.6} color="#ff3d6e" w={8} dash="18 12" />
				</Svg>
				<Pin x={PDX[0]} y={PDX[1]} at={P[5]} label="Portland" color="#1f6fe0" side="left" />
				<Pin x={SEA[0]} y={SEA[1]} at={c5.landed} label="Seattle" color="#ff3d6e" />
				<PlaneOnRoute pts={R_PDX_SEA} a={P[5]} b={c5.landed + 0.2} />
				<Pop at={c5.handed} x={SEA[0] - 80} y={SEA[1] + 110} bob={4}>
					<Spr src="moneybag" h={150} />
				</Pop>
				<Pop at={c5.handed + 0.2} x={SEA[0] + 90} y={SEA[1] + 120} bob={4}>
					<Spr src="parachute" h={150} />
				</Pop>
			</Win>
			<Win a={P[6]} b={PE[8]}>
				<Svg w={10} h={10}>
					<Draw d={dpath(R_MEX)} at={c6.mexico - 0.6} dur={1.6} out={P[7]} color="#ffb020" w={12} dash="30 20" />
					<XMark at={c6.never + 0.3} out={P[7]} cx={MEX[0]} cy={MEX[1] - 250} r={260} w={22} />
					<Draw d={dpath(R_SEA_RNO)} at={c7.between} dur={1.6} color="#ff3d6e" w={12} dash="30 20" />
				</Svg>
				<Pin x={SEA[0]} y={SEA[1]} at={P[6]} label="Seattle" color="#ff3d6e" />
				<Tag at={c6.mexico + 0.6} out={P[7]} x={MEX[0] - 300} y={MEX[1] - 900} text="↓ MEXICO CITY" size={44} bg="#ffb020" color="#14213d" />
				<Pin x={RNO[0]} y={RNO[1]} at={c7.between + 0.4} label="Reno" color="#24b47e" side="left" />
				<PlaneOnRoute pts={R_SEA_RNO.slice(0, 3)} a={P[6] + 0.3} b={c7.lowered} size={80} out={c7.lowered + 0.2} />
				<PlaneOnRoute pts={[JMP, [2350, 4300], [3300, 7000], RNO]} a={P[8]} b={c8.reno} size={80} />
				<Pop at={c8.officers} x={RNO[0] + 520} y={RNO[1] - 80} anchor="bottom" scale={0.8}>
					<Spr src="fbi" h={260} />
				</Pop>
				<Pop at={c8.gone - 0.6} out={c8.gone + 0.1} x={RNO[0] - 520} y={RNO[1] - 80} anchor="bottom" scale={0.8}>
					<Spr src="cooper" h={260} />
				</Pop>
				<Poof at={c8.gone + 0.1} x={RNO[0] - 520} y={RNO[1] - 400} size={220} />
				<Tag at={c8.gone + 0.25} x={RNO[0] - 520} y={RNO[1] - 300} text="GONE!" size={56} bg="#e8352b" color="#fff" />
			</Win>
			<Win a={P[9]} b={PE[9]}>
				<Svg w={10} h={10}>
					{[0, 1, 2].map((i) => {
						const k = ((t - c9.searchers - i * 0.7) % 2.1) / 2.1;
						if (t < c9.searchers + i * 0.7) return null;
						return <circle key={i} cx={JMP[0]} cy={JMP[1]} r={20 + k * 260} fill="none" stroke="#ffffff" strokeWidth={5 / 1.5} opacity={(1 - k) * 0.9} />;
					})}
				</Svg>
				<Pin x={JMP[0]} y={JMP[1]} at={P[9] + 0.2} label="Jump zone" color="#ff3d6e" />
				{[
					[-170, -60], [150, 40], [-110, 130], [190, -150], [-220, 200],
				].map(([dx, dy], i) => (
					<Pop key={i} at={c9.searchers + i * 0.12} x={JMP[0] + dx} y={JMP[1] + dy} scale={0.55}>
						<Spr src="forest" h={200} />
					</Pop>
				))}
				<Pop at={c9.searchers + 0.4} x={JMP[0] - 40} y={JMP[1] + 190} anchor="bottom" scale={0.6}>
					<Spr src="searcher" h={250} />
				</Pop>
				<Pop at={c9.searchers + 0.6} x={JMP[0] + 90} y={JMP[1] + 210} anchor="bottom" scale={0.6}>
					<Spr src="searcher" h={250} flip />
				</Pop>
			</Win>
			<Win a={P[10]} b={c10.five}>
				<Pin x={TEN[0]} y={TEN[1]} at={c10.columbia} label="Columbia River" color="#1f6fe0" />
				<Pop at={c10.boy} x={TEN[0] + 34} y={TEN[1] + 34} anchor="bottom" scale={0.7}>
					<Spr src="boy" h={260} />
				</Pop>
			</Win>
			<Win a={P[11]} b={PE[11]}>
				<Svg w={10} h={10}>
					<Draw d={`M${JMP[0]} ${JMP[1]} Q ${JMP[0] - 160} ${JMP[1] + 90} ${TEN[0]} ${TEN[1]}`} at={P[11] + 0.2} dur={1.2} color="#ffd21f" w={8} dash="16 12" />
				</Svg>
				<Pin x={JMP[0]} y={JMP[1]} at={P[11]} label="Jump zone" color="#ff3d6e" />
				<Pin x={TEN[0]} y={TEN[1]} at={P[11] + 0.2} label="$5,800 found" color="#24b47e" />
			</Win>
		</>
	);
};

// ======================= HUD (screen space over the map) =======================
const Hud: React.FC = () => (
	<>
		<Win a={P[3]} b={c3.suit}>
			<Tag at={c3.nov} out={c3.suit - 0.2} x={540} y={420} text="NOV 24, 1971" size={70} bg="#1f6fe0" color="#fff" />
		</Win>
		<Win a={P[7]} b={c7.lowered}>
			<Tag at={c7.cold} out={c7.ten - 0.1} x={540} y={420} text="🌧 COLD & RAINY" size={60} bg="#3b5bdb" color="#fff" />
			<Tag at={c7.ten} out={c7.eight - 0.1} x={540} y={420} text="10,000 FEET" size={60} bg="#ff8c1a" color="#fff" />
			<Tag at={c7.eight} out={c7.lowered} x={540} y={420} text="8:00 PM" size={60} bg="#7048e8" color="#fff" />
		</Win>
		<Win a={P[9]} b={PE[9]}>
			<Tag at={c9.fbi} out={c9.hundreds - 0.1} x={540} y={420} text="FBI MANHUNT" size={64} bg="#1f6fe0" color="#fff" />
			<Tag at={c9.hundreds} out={c9.leads - 0.1} x={540} y={420} text="HUNDREDS QUESTIONED" size={56} bg="#7048e8" color="#fff" />
			<Tag at={c9.leads} out={c9.never - 0.1} x={540} y={420} text="THOUSANDS OF LEADS" size={56} bg="#ff8c1a" color="#fff" />
			<Tag at={c9.never} out={PE[9] + 0.2} x={540} y={420} text="IDENTITY: UNKNOWN" size={56} bg="#e8352b" color="#fff" />
		</Win>
		<Win a={P[10]} b={c10.five}>
			<Serif at={c10.y1980} x={540} y={420} text="1980" size={170} font="Inter" weight={800} />
		</Win>
		<Win a={P[11]} b={PE[11]}>
			<Pop at={c11.how} x={250} y={560} rot={-10}>
				<BigQ size={220} />
			</Pop>
			<Tag at={c11.rest} x={540} y={400} text="$194,200 STILL MISSING" size={52} bg="#e8352b" color="#fff" />
		</Win>
	</>
);

// ======================= STAGE SCENES =======================
const BG = {
	sky: 'linear-gradient(180deg,#3fa9ff 0%,#9bd8ff 70%,#d9f1ff 100%)',
	purple: 'linear-gradient(180deg,#6b4dff 0%,#a07bff 100%)',
	teal: 'linear-gradient(180deg,#14b8a6 0%,#7ee0c3 100%)',
	cabin: 'linear-gradient(180deg,#ffb347 0%,#ffd98a 100%)',
	green: 'linear-gradient(180deg,#22c55e 0%,#8be3a5 100%)',
	night: 'linear-gradient(180deg,#0b1636 0%,#22356e 100%)',
	sand: 'linear-gradient(180deg,#ffd166 0%,#f4a259 100%)',
	pink: 'linear-gradient(180deg,#ff5d8f 0%,#ffa3b5 100%)',
	blue: 'linear-gradient(180deg,#2563eb 0%,#60a5fa 100%)',
};
const Stage: React.FC<{bg: string; a: number; b: number; children: React.ReactNode}> = ({bg, a, b, children}) => {
	const t = useT();
	const s = lerp(1.0, 1.04, ease((t - a) / (b - a)));
	return (
		<AbsoluteFill style={{background: bg, overflow: 'hidden'}}>
			<AbsoluteFill style={{transform: `scale(${s})`}}>{children}</AbsoluteFill>
		</AbsoluteFill>
	);
};
const Cloud: React.FC<{x: number; y: number; s?: number}> = ({x, y, s = 1}) => {
	const t = useT();
	const dx = ((t * 40 * s + x) % 1500) - 250;
	return (
		<svg width={260 * s} height={110 * s} viewBox="0 0 260 110" style={{position: 'absolute', left: dx, top: y}}>
			<path d="M30 100 C 0 100 0 60 30 58 C 30 30 70 18 95 38 C 110 8 170 6 182 42 C 220 34 250 60 236 100 Z" fill="#fff" opacity={0.95} />
		</svg>
	);
};

type StageDef = {a: number; b: number; el: React.ReactNode};
const STAGES: StageDef[] = [
	// P1 hook — plane, money, the jump
	{
		a: 0,
		b: PE[1] + 0.2,
		el: (
			<Stage bg={BG.sky} a={0} b={PE[1]}>
				<Cloud x={100} y={330} s={1.2} />
				<Cloud x={800} y={880} s={0.9} />
				<Cloud x={500} y={1040} s={1.1} />
				<HookPlane />
				<Pop at={c1.took} x={830} y={760} bob={4}>
					<Spr src="moneybag" h={200} />
				</Pop>
				<Tag at={c1.took + 0.2} x={830} y={900} text="$200,000" size={52} bg="#24b47e" color="#fff" />
				<HookJumper />
				<Tag at={c1.thousands} x={300} y={1000} text="THOUSANDS OF FEET UP" size={40} bg="#14213d" color="#fff" />
			</Stage>
		),
	},
	// P2 — never found
	{
		a: P[2],
		b: PE[2] + 0.2,
		el: (
			<Stage bg={BG.purple} a={P[2]} b={PE[2]}>
				<Hand at={c2.strange} x={540} y={380} text="the strange part…" size={92} rot={-4} />
				{(
					[
						['cooper', c2.body, 200],
						['parachute', c2.chute, 540],
						['moneybag', c2.money, 880],
					] as [string, number, number][]
				).map(([s, at, x]) => (
					<React.Fragment key={s}>
						<Pop at={at} out={c2.where - 0.1} x={x} y={790} anchor="bottom" bob={3}>
							<Spr src={s} h={250} />
						</Pop>
						<Pop at={at + 0.4} out={c2.where - 0.1} x={x} y={880}>
							<Stamp text="NOT FOUND" k={1} size={36} />
						</Pop>
					</React.Fragment>
				))}
				<Pop at={c2.where} x={540} y={780}>
					<BigQ size={360} />
				</Pop>
			</Stage>
		),
	},
	// P3b — meet "Dan Cooper"
	{
		a: c3.suit - 0.3,
		b: PE[3] + 0.2,
		el: (
			<Stage bg={BG.teal} a={c3.suit} b={PE[3]}>
				<Hand at={c3.name} x={540} y={360} text="“Dan Cooper”" size={100} rot={-4} />
				<Pop at={c3.suit - 0.3} x={540} y={900} anchor="bottom" bob={3}>
					<Spr src="cooper" h={440} />
				</Pop>
				<Tag at={c3.suit} x={220} y={620} text="DARK SUIT" size={40} bg="#14213d" color="#fff" />
				<Tag at={c3.shirt} x={870} y={560} text="WHITE SHIRT" size={40} bg="#fff" color="#14213d" />
				<Tag at={c3.tie} x={870} y={680} text="BLACK TIE" size={40} bg="#14213d" color="#fff" />
				<Tag at={c3.calm} x={220} y={760} text="CALM & QUIET" size={40} bg="#ffd21f" color="#14213d" />
				<Pop at={c3.drink} x={880} y={850} bob={4}>
					<Spr src="drink" h={150} />
				</Pop>
				<Pop at={c3.ticket} x={540} y={1035} scale={0.78}>
					<Ticket />
				</Pop>
			</Stage>
		),
	},
	// P4a — the note and the briefcase
	{
		a: P[4],
		b: c4.demands - 0.2,
		el: (
			<Stage bg={BG.cabin} a={P[4]} b={c4.demands}>
				<TakeoffPlane />
				<Pop at={c4.attendant} x={250} y={960} anchor="bottom" bob={3}>
					<Spr src="attendant" h={380} />
				</Pop>
				<Pop at={c4.attendant - 0.2} x={830} y={960} anchor="bottom" bob={3}>
					<Spr src="cooper" h={380} />
				</Pop>
				<Pop at={c4.note} out={c4.bomb + 1.2} x={540} y={560}>
					<Note />
				</Pop>
				<Pop at={c4.bomb + 1.0} x={540} y={640}>
					<Spr src="briefcase" h={300} />
				</Pop>
				<Svg>
					<Circle at={c4.wires} cx={540} cy={640} rx={190} ry={120} color="#e8352b" />
				</Svg>
				<Tag at={c4.wires + 0.3} x={540} y={1060} text="WIRES & RED STICKS" size={44} bg="#e8352b" color="#fff" />
			</Stage>
		),
	},
	// P4b — the demands
	{
		a: c4.demands - 0.2,
		b: PE[4] + 0.2,
		el: (
			<Stage bg={BG.green} a={c4.demands} b={PE[4]}>
				<Hand at={c4.demands} x={540} y={360} text="his demands:" size={96} rot={-4} />
				{[0, 1, 2, 3].map((i) => (
					<Pop key={i} at={c4.four + i * 0.15} x={180 + i * 240} y={570} bob={4}>
						<Spr src="parachute" h={190} />
					</Pop>
				))}
				<Tag at={c4.four + 0.6} x={540} y={720} text="4 PARACHUTES" size={48} bg="#fff" color="#14213d" />
				<Pop at={c4.dollars} x={320} y={930} bob={4}>
					<Spr src="moneybag" h={220} />
				</Pop>
				<Tag at={c4.dollars + 0.3} x={320} y={1100} text="$200,000" size={48} bg="#14213d" color="#fff" />
				<Pop at={c4.bills} x={770} y={930} bob={4}>
					<Spr src="cash" h={200} />
				</Pop>
				<Tag at={c4.bills + 0.2} x={770} y={1100} text="ALL IN $20 BILLS" size={42} bg="#14213d" color="#fff" />
			</Stage>
		),
	},
	// P5b — FBI recorded every serial number
	{
		a: c5.fbi - 0.2,
		b: c5.passengers - 0.2,
		el: (
			<Stage bg={BG.blue} a={c5.fbi} b={c5.passengers}>
				<Tag at={c5.fbi} x={540} y={400} text="FBI" size={80} bg="#fff" color="#1f4fa8" />
				<Pop at={c5.fbi + 0.2} x={540} y={720}>
					<SerialBill />
				</Pop>
				<SerialLens />
				<Tag at={c5.every} x={540} y={1040} text="EVERY SERIAL NUMBER RECORDED" size={42} bg="#ffd21f" color="#14213d" />
			</Stage>
		),
	},
	// P5c — passengers released, crew kept
	{
		a: c5.passengers - 0.2,
		b: PE[5] + 0.2,
		el: (
			<Stage bg={BG.sky} a={c5.passengers} b={PE[5]}>
				<Cloud x={200} y={320} />
				<div style={{position: 'absolute', left: 0, top: 930, width: 1080, height: 300, background: '#6b7280'}} />
				<div style={{position: 'absolute', left: 0, top: 1010, width: 1080, height: 10, background: 'repeating-linear-gradient(90deg,#fff 0 60px,transparent 60px 110px)'}} />
				<Pop at={c5.passengers - 0.2} x={560} y={790}>
					<PlaneSide w={720} />
				</Pop>
				<Walkers at={c5.passengers + 0.2} />
				<Tag at={c5.passengers + 0.2} x={540} y={420} text="PASSENGERS RELEASED" size={50} bg="#24b47e" color="#fff" />
				<Pop at={c5.crew} x={860} y={1130} anchor="bottom" scale={0.85}>
					<Spr src="pilot" h={230} />
				</Pop>
				<Pop at={c5.crew + 0.15} x={980} y={1130} anchor="bottom" scale={0.85}>
					<Spr src="attendant" h={230} />
				</Pop>
				<Tag at={c5.crew + 0.3} x={540} y={530} text="CREW KEPT ON BOARD" size={50} bg="#ff8c1a" color="#fff" />
			</Stage>
		),
	},
	// P7b — rear stairs + the jump
	{
		a: c7.lowered - 0.2,
		b: PE[7] + 0.2,
		el: (
			<Stage bg={BG.night} a={c7.lowered} b={PE[7]}>
				<Stars />
				<JumpScene />
				<Rain amt={1} />
			</Stage>
		),
	},
	// P10b — the money in the sand
	{
		a: c10.five - 0.2,
		b: PE[10] + 0.2,
		el: (
			<Stage bg={BG.sand} a={c10.five} b={PE[10]}>
				<Pop at={c10.five - 0.2} x={360} y={600} bob={3}>
					<Spr src="sandmoney" h={300} />
				</Pop>
				<Tag at={c10.five + 0.3} x={360} y={800} text="$5,800" size={70} bg="#24b47e" color="#fff" />
				<Pop at={c10.five - 0.1} x={850} y={880} anchor="bottom" bob={3}>
					<Spr src="boy" h={360} />
				</Pop>
				<Pop at={c10.serial} x={460} y={1010} scale={0.85}>
					<Bill hl={1} w={540} />
				</Pop>
				<Svg>
					<Check at={c10.serial + 0.6} cx={900} cy={1010} r={60} />
				</Svg>
				<Tag at={c10.serial + 0.6} x={540} y={400} text="SERIAL NUMBERS MATCH" size={52} bg="#14213d" color="#fff" />
			</Stage>
		),
	},
	// P12 — 2016, case no longer active
	{
		a: P[12],
		b: PE[12] + 0.2,
		el: (
			<Stage bg={BG.purple} a={P[12]} b={PE[12]}>
				<Serif at={c12.y2016} x={540} y={400} text="2016" size={170} font="Inter" weight={800} />
				<Tag at={c12.years} x={540} y={540} text="AFTER 45 YEARS" size={48} bg="#fff" color="#14213d" />
				<Pop at={c12.years + 0.2} x={230} y={990} anchor="bottom" bob={3}>
					<Spr src="fbi" h={320} />
				</Pop>
				<StampPop at={c12.stopped} x={640} y={760} text="NO LONGER ACTIVE" size={56} />
				<Serif at={c12.solved} x={660} y={1030} text="SOLVED?" size={110} font="Inter" weight={800} />
				<Svg>
					<XMark at={c12.solved + 0.5} cx={660} cy={1030} r={70} w={18} />
				</Svg>
			</Stage>
		),
	},
	// P13 — Dan vs "D.B."
	{
		a: P[13],
		b: PE[13] + 0.2,
		el: (
			<Stage bg={BG.cabin} a={P[13]} b={PE[13]}>
				<Hand at={c13.twist} x={540} y={350} text="one more twist…" size={92} rot={-4} color="#14213d" />
				<Pop at={c13.ticket} x={540} y={560} scale={0.75}>
					<Ticket />
				</Pop>
				<Pop at={c13.name} x={540} y={880} scale={0.8} rot={2}>
					<NewsCard />
				</Pop>
				<Tag at={c13.mixup} x={540} y={1100} text="A MEDIA MIX-UP" size={50} bg="#e8352b" color="#fff" />
			</Stage>
		),
	},
	// P14 — two endings
	{
		a: P[14],
		b: PE[14] + 0.2,
		el: (
			<Stage bg={BG.night} a={P[14]} b={PE[14]}>
				<div style={{position: 'absolute', left: 0, top: 0, width: 540, height: 1920, background: BG.green}} />
				<div style={{position: 'absolute', left: 536, top: 0, width: 8, height: 1920, background: '#fff'}} />
				<Pop at={P[14]} x={270} y={620} bob={6}>
					<Spr src="parachute" h={230} />
				</Pop>
				<Pop at={c14.survived - 0.2} x={270} y={900} anchor="bottom" scale={0.8}>
					<Spr src="cooper" h={300} />
				</Pop>
				<Tag at={c14.survived} x={270} y={1000} text="SURVIVED?" size={52} bg="#fff" color="#24b47e" />
				<Pop at={c14.died - 0.2} x={810} y={720} bob={6}>
					<Spr src="parachute" h={200} />
				</Pop>
				<Pop at={c14.died} x={810} y={940} scale={0.7}>
					<Spr src="forest" h={240} />
				</Pop>
				<Tag at={c14.died + 0.2} x={810} y={1080} text="LOST THAT NIGHT?" size={42} bg="#e8352b" color="#fff" />
			</Stage>
		),
	},
	// P15 — ending
	{
		a: P[15],
		b: END + 2,
		el: (
			<Stage bg={BG.night} a={P[15]} b={END + 1}>
				<Stars />
				<EndPlane />
				<Pop at={c15.leap} out={c15.mysteries - 0.1} x={540} y={720} bob={8}>
					<Spr src="parachute" h={260} />
				</Pop>
				<Pop at={c15.mysteries} x={540} y={700}>
					<BigQ size={340} />
				</Pop>
				<Serif at={c15.man} x={540} y={980} text="D.B. COOPER" size={120} font="Inter" weight={800} />
				<Tag at={c15.dollars} x={540} y={1100} text="NOV 24, 1971 · $200,000" size={42} bg="#ffd21f" color="#14213d" />
			</Stage>
		),
	},
];

// ---------- stage sub-components ----------
function HookPlane() {
	const t = useT();
	const x = lerp(-500, 520, easeOut(t / 1.4));
	return (
		<div style={{position: 'absolute', left: x - 380, top: 430, transform: `translateY(${Math.sin(t * 2) * 6}px)`}}>
			<PlaneSide w={760} stairs={clamp((t - c1.jumped + 0.6) / 0.5)} />
		</div>
	);
}
function HookJumper() {
	const t = useT();
	const a = c1.jumped;
	if (t < a) return null;
	const k = clamp((t - a) / 3.5);
	const x = lerp(760, 620, k) + Math.sin(t * 2.2) * 18;
	const y = lerp(640, 980, easeOut(k));
	const chute = clamp((t - a - 0.5) / 0.35);
	return (
		<>
			{chute > 0 && (
				<div style={{position: 'absolute', left: x, top: y - 150, transform: `translate(-50%,-50%) scale(${chute})`}}>
					<Spr src="parachute" h={210} />
				</div>
			)}
			<div style={{position: 'absolute', left: x, top: y, transform: 'translate(-50%,-50%)'}}>
				<Spr src="cooper" h={140} />
			</div>
		</>
	);
}
function TakeoffPlane() {
	const t = useT();
	const k = clamp((t - c4.takeoff + 0.3) / 3);
	return (
		<div style={{position: 'absolute', left: lerp(-120, 380, ease(k)), top: lerp(330, 250, k)}}>
			<PlaneSide w={420} tilt={-8} />
		</div>
	);
}
function SerialBill() {
	const t = useT();
	return <Bill hl={clamp((t - c5.serial) / 0.4)} w={640} />;
}
function SerialLens() {
	const t = useT();
	if (t < c5.serial) return null;
	const k = easeOut((t - c5.serial) / 0.8);
	return (
		<div style={{position: 'absolute', left: lerp(1000, 720, k), top: lerp(900, 560, k), transform: 'translate(-50%,-50%) rotate(-20deg)'}}>
			<Spr src="magnifier" h={240} />
		</div>
	);
}
function Walkers({at}: {at: number}) {
	const t = useT();
	if (t < at) return null;
	const cols = ['#ff3d6e', '#ffd21f', '#24b47e', '#7048e8', '#ff8c1a', '#1f6fe0', '#14b8a6', '#e8352b'];
	return (
		<>
			{cols.map((c, i) => {
				const k = (t - at - i * 0.25) / 3;
				if (k < 0) return null;
				const x = lerp(300, -80, clamp(k));
				return (
					<svg key={i} width={50} height={90} viewBox="0 0 50 90" style={{position: 'absolute', left: x, top: 960 + (i % 2) * 30 + Math.abs(Math.sin(t * 8 + i)) * -6}}>
						<circle cx="25" cy="18" r="14" fill="#f2c9a0" />
						<rect x="8" y="34" width="34" height="52" rx="14" fill={c} />
					</svg>
				);
			})}
		</>
	);
}
function JumpScene() {
	const t = useT();
	const stairs = clamp((t - c7.lowered - 0.2) / 0.8);
	const a = c7.jumped;
	const k = clamp((t - a) / 4);
	const sx = 760;
	const sy = 640;
	const x = t < a ? sx : lerp(sx, 560, k) + Math.sin(t * 2) * 16;
	const y = t < a ? sy : lerp(sy, 1000, easeOut(k));
	const chute = clamp((t - a - 0.6) / 0.35);
	return (
		<>
			<div style={{position: 'absolute', left: 80, top: 380}}>
				<PlaneSide w={760} stairs={stairs} />
			</div>
			<Hand at={c7.lowered + 0.4} out={c7.jumped} x={540} y={330} text="the rear stairs" size={84} rot={-4} />
			{t > c7.strapped && (
				<>
					{chute > 0 && (
						<div style={{position: 'absolute', left: x, top: y - 150, transform: `translate(-50%,-50%) scale(${chute})`}}>
							<Spr src="parachute" h={220} />
						</div>
					)}
					<div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) scale(${clamp((t - c7.strapped) / 0.3)})`}}>
						<Spr src="cooper" h={150} />
					</div>
				</>
			)}
			<Tag at={c7.with} x={300} y={1080} text="+ $200,000" size={52} bg="#24b47e" color="#fff" />
		</>
	);
}
function EndPlane() {
	const t = useT();
	const x = lerp(200, 1300, (t - P[15]) / 9);
	return (
		<div style={{position: 'absolute', left: x - 200, top: 380}}>
			<PlaneSide w={400} />
		</div>
	);
}
function StampPop({at, x, y, text, size}: {at: number; x: number; y: number; text: string; size: number}) {
	const t = useT();
	if (t < at) return null;
	return (
		<div style={{position: 'absolute', left: x, top: y, transform: 'translate(-50%,-50%)'}}>
			<Stamp text={text} k={easeOut((t - at) / 0.25)} size={size} />
		</div>
	);
}

// ======================= CAPTIONS =======================
const Captions: React.FC = () => {
	const t = useT();
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	const k = clamp((t - c.s) / 0.12);
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center', opacity: k}}>
			<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 52, color: '#fff', background: 'rgba(15,20,40,.55)', padding: '6px 22px', borderRadius: 16, transform: `translateY(${(1 - k) * 8}px)`}}>{c.t}</div>
		</div>
	);
};

// ======================= ROOT =======================
const stageOpacity = (i: number, t: number) => {
	const s = STAGES[i];
	const next = STAGES[i + 1];
	const fin = s.a <= 0 ? 1 : clamp((t - s.a) / 0.3);
	if (t <= s.b) return fin;
	if (next && Math.abs(next.a - s.b) < 0.35) return t < next.a + 0.35 ? 1 : 0;
	return 1 - clamp((t - s.b) / 0.3);
};

export const DBCooperVideo: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const ops = STAGES.map((_, i) => (t < STAGES[i].a ? 0 : stageOpacity(i, t)));
	const covered = ops.some((o) => o >= 1);
	const night = track(t, NIGHT)[0];
	const rain = t > P[7] && t < c7.lowered ? 1 : 0;
	const fadeOut = 1 - clamp((t - END - 0.4) / 0.9);
	return (
		<TCtx.Provider value={t}>
			<AbsoluteFill style={{background: '#000'}}>
				<AbsoluteFill style={{opacity: fadeOut}}>
					{!covered && (
						<>
							<MapWorld cam={track(t, CAM)} night={night}>
								<WorldItems />
							</MapWorld>
							<Rain amt={rain} />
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
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.14 * (1 - clamp((f / fps - END) / 1.4))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(9 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</TCtx.Provider>
	);
};
