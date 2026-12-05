// How Las Vegas Grew · EP 1 — 3D city-growth timelapse (three.js via @remotion/three).
// Every beat is cued to a spoken word via w(phrase, paragraph). Overlay text lives between y≈300 and y≈1140.
import React, {useMemo, useRef} from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import captions from '../captions.json';
import {clamp, ease, easeOut, END, lerp, P, track, w} from './kit';

// ======================= CUES =======================
const c1 = {years: w('a hundred and twenty-one', 1), how: w('So how', 1), this: w('turn into this', 1)};
const c2 = {water: w('started with water', 2), springs: w('Springs', 2), meadows: w('green meadows', 2), named: w('the Spanish named', 2)};
const c3 = {y1855: w('In 1855', 3), fort: w('adobe fort', 3), left: w('they left', 3)};
const c4 = {y1905: w('in 1905', 4), rail: w('the railroad arrived', 4), day: w('In a single day', 4), auction: w('auctioned off land', 4), born: w('a town was born', 4)};
const c5 = {y1931: w('In 1931', 5), gambling: w('legalized gambling', 5), thirty: w('thirty miles away', 5), dam: w('building the Hoover Dam', 5)};
const c6 = {y1941: w('In 1941', 6), resort: w('first resort', 6), limits: w('city limits', 6), strip: w('became the Strip', 6)};
const c7 = {y1910: w('In 1910', 7), y1960: w('By 1960', 7), today: w('Today', 7), visitors: w('forty million visitors', 7)};
const c8 = {twist: w("here's the twist", 8), strip: w('famous Strip', 8), city: w('the city of Las Vegas', 8)};

// ======================= SOUND =======================
const SFX: [number, string, number][] = [
	[0, 'whoosh', 0.45], [c1.years, 'hit', 0.6], [c1.how, 'pop', 0.45], [P[2] - 0.5, 'riser', 0.4], [P[2] - 0.1, 'whoosh', 0.55],
	[c2.springs, 'splash', 0.45], [c2.meadows, 'sparkle', 0.45], [c2.named, 'pop', 0.45],
	[c3.y1855, 'hit', 0.55], [c3.fort, 'pop', 0.5], [c3.left, 'swipe', 0.4],
	[c4.y1905, 'hit', 0.55], [c4.rail, 'engine', 0.5], [c4.auction, 'stamp', 0.6], [c4.born, 'sparkle', 0.45],
	[c5.y1931, 'hit', 0.55], [c5.gambling, 'ding', 0.45], [c5.thirty - 0.2, 'whoosh', 0.5], [c5.dam, 'rumble', 0.5],
	[c6.y1941, 'hit', 0.55], [c6.resort, 'pop', 0.5], [c6.limits, 'pencil', 0.45], [c6.strip, 'riser', 0.4],
	[c7.y1910, 'tick', 0.5], [c7.y1960, 'pop', 0.5], [c7.today, 'boom', 0.6], [c7.visitors, 'ding', 0.4],
	[c8.twist, 'riser', 0.4], [c8.strip, 'pop', 0.5], [c8.city, 'hit', 0.6],
];

// ======================= WORLD LAYOUT (world units; -z = north, +z = south toward camera) =======================
const rnd = (seed: number) => {
	let s = seed;
	return () => (s = (s * 9301 + 49297) % 233280) / 233280;
};
const stripX = (z: number) => 2 - (z - 25) * 0.09; // the Strip runs south-southwest from downtown
const SPRINGS = new THREE.Vector3(-26, 0, -6);
const FORT = new THREE.Vector3(8, 0, -14);
const RAIL_X = 9;

/** city radius over the story (drives which houses exist) */
const cityR = (t: number) => {
	if (t < P[2] - 0.5) return 110;
	if (t < P[2] + 0.4) return lerp(110, 0, ease((t - (P[2] - 0.5)) / 0.9));
	return track(t, [
		[0, 0], [c4.born - 0.2, 0], [c4.born + 1.2, 9], [c5.gambling, 12], [c6.y1941, 17], [c7.y1910, 18], [c7.y1960 + 0.6, 42], [c7.today, 50], [c7.today + 2.2, 110],
	])[0];
};
/** strip development 0..1 */
const stripK = (t: number) => {
	if (t < P[2] - 0.5) return 1;
	if (t < P[2] + 0.4) return 1 - ease((t - (P[2] - 0.5)) / 0.9);
	return track(t, [[0, 0], [c6.strip - 0.4, 0], [c6.strip + 1.5, 0.45], [c7.y1960 + 0.5, 0.6], [c7.today + 1.5, 1]])[0];
};

type House = {x: number; z: number; w: number; d: number; h: number; dist: number; col: THREE.Color};
const HOUSES: House[] = (() => {
	const r = rnd(42);
	const out: House[] = [];
	const cols = ['#f1e4cc', '#e8d2ad', '#d9b98c', '#f6efe2', '#c98f62', '#e6c9a0'].map((c) => new THREE.Color(c));
	for (let i = 0; i < 6000; i++) {
		const x = -72 + r() * 140;
		const z = -95 + r() * 235;
		if (Math.abs(x - RAIL_X) < 2.2) continue;
		if (z > 22 && Math.abs(x - stripX(z)) < 9) continue; // keep the Strip corridor clear
		if (Math.hypot(x - SPRINGS.x, z - SPRINGS.z) < 9) continue;
		// streets: snap to a loose grid so it reads like blocks
		const gx = Math.round(x / 2.6) * 2.6 + (r() - 0.5) * 0.4;
		const gz = Math.round(z / 2.6) * 2.6 + (r() - 0.5) * 0.4;
		if (Math.round(gx / 2.6) % 6 === 0 || Math.round(gz / 2.6) % 6 === 0) continue;
		const dist = Math.hypot(gx * 1.0, (gz + 4) * 0.85) + r() * 6;
		out.push({x: gx, z: gz, w: 1.4 + r() * 0.8, d: 1.4 + r() * 0.8, h: 0.6 + r() * 0.7, dist, col: cols[Math.floor(r() * cols.length)]});
	}
	return out;
})();

type Tower = {x: number; z: number; w: number; d: number; h: number; k: number; col: string; glow: string};
const TOWERS: Tower[] = (() => {
	const r = rnd(7);
	const out: Tower[] = [];
	const cols = ['#f3d98b', '#ffffff', '#9fc9e8', '#e9b36a', '#c9d6e3', '#f1c6a6'];
	const glows = ['#ff3d6e', '#3ff4ff', '#ffd21f', '#b26bff', '#3dff8c'];
	for (let i = 0; i < 34; i++) {
		const z = 34 + i * 2.6 + r() * 1.5;
		const side = i % 2 ? 1 : -1;
		const x = stripX(z) + side * (4.5 + r() * 2.5);
		out.push({x, z, w: 3 + r() * 3, d: 3 + r() * 3, h: 5 + r() * 22, k: i / 34, col: cols[i % cols.length], glow: glows[i % glows.length]});
	}
	return out;
})();

// ======================= 3D PIECES =======================
const useT3 = () => {
	const f = useCurrentFrame();
	const {fps} = useVideoConfig();
	return f / fps;
};

const sandTexture = () => {
	const c = document.createElement('canvas');
	c.width = c.height = 1024;
	const g = c.getContext('2d')!;
	g.fillStyle = '#d9b98a';
	g.fillRect(0, 0, 1024, 1024);
	const r = rnd(3);
	for (let i = 0; i < 26000; i++) {
		const v = r();
		g.fillStyle = v < 0.5 ? `rgba(160,120,80,${0.05 + r() * 0.08})` : `rgba(255,240,210,${0.05 + r() * 0.08})`;
		g.fillRect(r() * 1024, r() * 1024, 1 + r() * 3, 1 + r() * 3);
	}
	for (let i = 0; i < 700; i++) {
		g.fillStyle = `rgba(110,120,60,${0.25 + r() * 0.3})`;
		g.beginPath();
		g.arc(r() * 1024, r() * 1024, 1.5 + r() * 2.5, 0, Math.PI * 2);
		g.fill();
	}
	const tex = new THREE.CanvasTexture(c);
	tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
	tex.repeat.set(14, 14);
	tex.anisotropy = 8;
	tex.colorSpace = THREE.SRGBColorSpace;
	return tex;
};

const Ground: React.FC = () => {
	const tex = useMemo(sandTexture, []);
	return (
		<mesh rotation-x={-Math.PI / 2} receiveShadow>
			<planeGeometry args={[700, 700]} />
			<meshStandardMaterial map={tex} roughness={1} />
		</mesh>
	);
};

const Mountains: React.FC = () => {
	const peaks = useMemo(() => {
		const r = rnd(9);
		const out: [number, number, number, number, number][] = [];
		for (let i = 0; i < 46; i++) out.push([-115 - r() * 60, -150 + i * 7 + r() * 4, 10 + r() * 22, 14 + r() * 18, r()]);
		for (let i = 0; i < 34; i++) out.push([92 + r() * 50, -130 + i * 7 + r() * 4, 6 + r() * 14, 12 + r() * 14, r()]);
		for (let i = 0; i < 26; i++) out.push([-110 + i * 9 + r() * 4, -160 - r() * 40, 8 + r() * 16, 14 + r() * 14, r()]);
		return out;
	}, []);
	return (
		<>
			{peaks.map(([x, z, h, rad, v], i) => (
				<mesh key={i} position={[x, h / 2 - 0.5, z]} rotation-y={v * 6} castShadow receiveShadow>
					<coneGeometry args={[rad, h, 6, 1]} />
					<meshStandardMaterial color={v > 0.5 ? '#a8754a' : '#946542'} flatShading roughness={1} />
				</mesh>
			))}
		</>
	);
};

const Springs: React.FC<{t: number}> = ({t}) => {
	const g = clamp((t - c2.meadows + 0.3) / 1.2);
	const vis = t > c2.water - 0.3 || t < P[2] - 0.5;
	const r = useMemo(() => {
		const q = rnd(5);
		return Array.from({length: 14}, () => [SPRINGS.x + (q() - 0.5) * 18, SPRINGS.z + (q() - 0.5) * 12, 2 + q() * 3] as [number, number, number]);
	}, []);
	if (!vis) return null;
	const k = t < P[2] - 0.5 ? 1 : g;
	return (
		<group>
			{r.map(([x, z, s], i) => (
				<mesh key={i} position={[x, 0.03, z]} rotation-x={-Math.PI / 2} scale={k}>
					<circleGeometry args={[s, 18]} />
					<meshStandardMaterial color={i % 3 ? '#6fae4a' : '#88c25a'} />
				</mesh>
			))}
			<mesh position={[SPRINGS.x, 0.06, SPRINGS.z]} rotation-x={-Math.PI / 2} scale={clamp((t - c2.springs + 0.2) / 0.6) || (t < P[2] - 0.5 ? 1 : 0)}>
				<circleGeometry args={[3.2, 24]} />
				<meshStandardMaterial color="#3fa4e0" roughness={0.2} metalness={0.1} />
			</mesh>
			{/* creek flowing east past the fort */}
			<mesh position={[(SPRINGS.x + FORT.x + 6) / 2, 0.05, (SPRINGS.z + FORT.z) / 2 - 2]} rotation-x={-Math.PI / 2} rotation-z={0.22} scale={[clamp((t - c2.springs) / 1.2) || (t < P[2] - 0.5 ? 1 : 0), 1, 1]}>
				<planeGeometry args={[44, 0.9]} />
				<meshStandardMaterial color="#3fa4e0" />
			</mesh>
		</group>
	);
};

const Fort: React.FC<{t: number}> = ({t}) => {
	const k = easeOut(clamp((t - c3.fort + 0.4) / 1.0));
	if (k <= 0) return null;
	const wallMat = <meshStandardMaterial color="#c58a5a" roughness={1} />;
	const H = 1.4 * k;
	return (
		<group position={[FORT.x, 0, FORT.z]}>
			{[
				[0, -3, 6.4, 0.5], [0, 3, 6.4, 0.5], [-3, 0, 0.5, 6.4], [3, 0, 0.5, 6.4],
			].map(([x, z, sx, sz], i) => (
				<mesh key={i} position={[x, H / 2, z]} castShadow receiveShadow>
					<boxGeometry args={[sx, Math.max(H, 0.01), sz]} />
					{wallMat}
				</mesh>
			))}
			{[[-3, -3], [3, 3]].map(([x, z], i) => (
				<mesh key={i} position={[x, H * 0.75, z]} castShadow>
					<boxGeometry args={[1.4, Math.max(H * 1.5, 0.01), 1.4]} />
					{wallMat}
				</mesh>
			))}
		</group>
	);
};

const Railroad: React.FC<{t: number}> = ({t}) => {
	const present = t < P[2] - 0.5;
	const k = present ? 1 : easeOut(clamp((t - c4.y1905 + 0.2) / 1.4));
	const train = clamp((t - c4.rail + 0.3) / 3.2);
	if (k <= 0) return null;
	const L = 320 * k;
	return (
		<group>
			<mesh position={[RAIL_X, 0.08, -160 + L / 2]} receiveShadow>
				<boxGeometry args={[1.6, 0.16, L]} />
				<meshStandardMaterial color="#6d5a48" />
			</mesh>
			{[-0.45, 0.45].map((dx) => (
				<mesh key={dx} position={[RAIL_X + dx, 0.22, -160 + L / 2]}>
					<boxGeometry args={[0.12, 0.12, L]} />
					<meshStandardMaterial color="#3b3b3f" metalness={0.6} roughness={0.4} />
				</mesh>
			))}
			{!present && train > 0 && train < 1 && (
				<group position={[RAIL_X, 0.9, lerp(-130, 4, ease(train))]}>
					<mesh castShadow position={[0, 0, 0]}>
						<boxGeometry args={[1.3, 1.3, 3.2]} />
						<meshStandardMaterial color="#1f1f24" />
					</mesh>
					<mesh castShadow position={[0, 0.9, 0.9]}>
						<cylinderGeometry args={[0.25, 0.3, 0.8, 8]} />
						<meshStandardMaterial color="#1f1f24" />
					</mesh>
					{[1, 2, 3].map((i) => (
						<mesh key={i} castShadow position={[0, -0.05, -i * 3.6]}>
							<boxGeometry args={[1.3, 1.2, 3.2]} />
							<meshStandardMaterial color={i % 2 ? '#b0412e' : '#8a6a3c'} />
						</mesh>
					))}
				</group>
			)}
		</group>
	);
};

/** land-auction plot outlines beside the tracks */
const Plots: React.FC<{t: number}> = ({t}) => {
	const k = clamp((t - c4.auction + 0.2) / 0.8);
	const out = t > c4.born + 1.5;
	if (k <= 0 || out) return null;
	const cells: [number, number][] = [];
	for (let i = 0; i < 6; i++) for (let j = 0; j < 5; j++) cells.push([RAIL_X - 4 - i * 3, -8 + j * 3]);
	return (
		<group>
			{cells.map(([x, z], i) =>
				i / cells.length < k ? (
					<group key={i} position={[x, 0.12, z]}>
						<mesh rotation-x={-Math.PI / 2}>
							<planeGeometry args={[2.6, 2.6]} />
							<meshStandardMaterial color="#ffd21f" />
						</mesh>
						<mesh rotation-x={-Math.PI / 2} position={[0, 0.02, 0]}>
							<planeGeometry args={[2.1, 2.1]} />
							<meshStandardMaterial color="#e8c98f" />
						</mesh>
					</group>
				) : null,
			)}
		</group>
	);
};

const Houses: React.FC<{t: number}> = ({t}) => {
	const ref = useRef<THREE.InstancedMesh>(null);
	const R = cityR(t);
	const m = useMemo(() => new THREE.Matrix4(), []);
	const q = useMemo(() => new THREE.Quaternion(), []);
	if (ref.current) {
		HOUSES.forEach((h, i) => {
			const grow = clamp((R - h.dist) / 3);
			const s = grow <= 0 ? 0.0001 : easeOut(grow);
			m.compose(new THREE.Vector3(h.x, (h.h * s) / 2, h.z), q, new THREE.Vector3(h.w * Math.max(s, 0.0001), h.h * Math.max(s, 0.0001), h.d * Math.max(s, 0.0001)));
			ref.current!.setMatrixAt(i, m);
		});
		ref.current.instanceMatrix.needsUpdate = true;
	}
	return (
		<instancedMesh
			ref={(el) => {
				(ref as React.MutableRefObject<THREE.InstancedMesh | null>).current = el;
				if (el && !el.userData.init) {
					HOUSES.forEach((h, i) => el.setColorAt(i, h.col));
					el.instanceColor!.needsUpdate = true;
					el.userData.init = true;
					HOUSES.forEach((h, i) => {
						const grow = clamp((R - h.dist) / 3);
						const s = grow <= 0 ? 0.0001 : easeOut(grow);
						m.compose(new THREE.Vector3(h.x, (h.h * s) / 2, h.z), q, new THREE.Vector3(h.w * s, h.h * s, h.d * s));
						el.setMatrixAt(i, m);
					});
					el.instanceMatrix.needsUpdate = true;
				}
			}}
			args={[undefined, undefined, HOUSES.length]}
			receiveShadow
		>
			<boxGeometry args={[1, 1, 1]} />
			<meshStandardMaterial roughness={0.9} />
		</instancedMesh>
	);
};

/** downtown casinos that light up when gambling is legalized */
const Downtown: React.FC<{t: number}> = ({t}) => {
	const k = t < P[2] - 0.5 ? 1 : easeOut(clamp((t - c5.gambling + 0.2) / 1.0));
	if (k <= 0) return null;
	const B: [number, number, number, string][] = [
		[2, -2, 4.5, '#ff3d6e'], [-1, 2, 3.5, '#ffd21f'], [4, 3, 5.5, '#3ff4ff'], [-3, -3, 3, '#b26bff'],
	];
	return (
		<group>
			{B.map(([x, z, h, g], i) => (
				<group key={i} position={[x, 0, z]}>
					<mesh position={[0, (h * k) / 2, 0]} castShadow>
						<boxGeometry args={[2.4, Math.max(h * k, 0.01), 2.4]} />
						<meshStandardMaterial color="#efe3cf" />
					</mesh>
					<mesh position={[0, h * k + 0.25, 0]}>
						<boxGeometry args={[2.6, 0.5, 2.6]} />
						<meshStandardMaterial color={g} emissive={g} emissiveIntensity={1.4} />
					</mesh>
				</group>
			))}
		</group>
	);
};

const Highway: React.FC<{t: number}> = ({t}) => {
	const k = t < P[2] - 0.5 ? 1 : easeOut(clamp((t - c6.y1941 + 0.3) / 1.4));
	if (k <= 0) return null;
	const z0 = 14;
	const z1 = lerp(z0, 150, k);
	const pts = [new THREE.Vector3(stripX(z0), 0.06, z0), new THREE.Vector3(stripX(z1), 0.06, z1)];
	const len = pts[0].distanceTo(pts[1]);
	const mid = pts[0].clone().add(pts[1]).multiplyScalar(0.5);
	const ang = Math.atan2(pts[1].x - pts[0].x, pts[1].z - pts[0].z);
	return (
		<mesh position={mid} rotation-y={ang} receiveShadow>
			<boxGeometry args={[2.2, 0.1, len]} />
			<meshStandardMaterial color="#55565c" />
		</mesh>
	);
};

const Strip: React.FC<{t: number}> = ({t}) => {
	const sk = stripK(t);
	const first = t < P[2] - 0.5 ? 1 : easeOut(clamp((t - c6.resort + 0.2) / 0.8));
	return (
		<group>
			{/* the first resort: low and wide, on the lonely highway */}
			{first > 0 && (
				<group position={[stripX(40) + 5, 0, 40]}>
					<mesh position={[0, 0.7 * first, 0]} castShadow>
						<boxGeometry args={[6, Math.max(1.4 * first, 0.01), 3.5]} />
						<meshStandardMaterial color="#f6efe2" />
					</mesh>
					<mesh position={[-3.4, 2.4 * first, 0]} castShadow>
						<boxGeometry args={[0.4, Math.max(4.8 * first, 0.01), 0.4]} />
						<meshStandardMaterial color="#ff3d6e" emissive="#ff3d6e" emissiveIntensity={1.2} />
					</mesh>
				</group>
			)}
			{TOWERS.map((tw, i) => {
				const g = clamp((sk - tw.k * 0.95) / 0.08);
				if (g <= 0) return null;
				const h = tw.h * easeOut(g);
				return (
					<group key={i} position={[tw.x, 0, tw.z]}>
						<mesh position={[0, h / 2, 0]} castShadow receiveShadow>
							<boxGeometry args={[tw.w, Math.max(h, 0.01), tw.d]} />
							<meshStandardMaterial color={tw.col} roughness={0.5} metalness={0.15} />
						</mesh>
						<mesh position={[0, h + 0.2, 0]}>
							<boxGeometry args={[tw.w * 0.7, 0.4, tw.d * 0.7]} />
							<meshStandardMaterial color={tw.glow} emissive={tw.glow} emissiveIntensity={1.3} />
						</mesh>
					</group>
				);
			})}
		</group>
	);
};

/** glowing city-limits outline (the Strip lies outside it) */
const CityLimits: React.FC<{t: number}> = ({t}) => {
	const show = (t > c6.limits - 0.1 && t < c6.strip + 0.6) || t > c8.twist;
	const k = t > c8.twist ? clamp((t - c8.twist) / 0.8) : clamp((t - c6.limits + 0.1) / 0.6);
	const geom = useMemo(() => {
		const pts: THREE.Vector3[] = [];
		const ctl: [number, number][] = [[-62, -88], [40, -92], [52, -30], [36, 18], [14, 22], [-20, 26], [-64, 10]];
		ctl.forEach(([x, z]) => pts.push(new THREE.Vector3(x, 0.4, z)));
		pts.push(pts[0].clone());
		return new THREE.BufferGeometry().setFromPoints(pts);
	}, []);
	if (!show) return null;
	return (
		<group>
			{/* thick glowing band built from boxes between the control points */}
			{(() => {
				const ctl: [number, number][] = [[-62, -88], [40, -92], [52, -30], [36, 18], [14, 22], [-20, 26], [-64, 10], [-62, -88]];
				return ctl.slice(0, -1).map(([x0, z0], i) => {
					const [x1, z1] = ctl[i + 1];
					const len = Math.hypot(x1 - x0, z1 - z0) * k;
					const ang = Math.atan2(x1 - x0, z1 - z0);
					return (
						<mesh key={i} position={[x0 + Math.sin(ang) * len / 2, 0.5, z0 + Math.cos(ang) * len / 2]} rotation-y={ang}>
							<boxGeometry args={[1.1, 0.6, Math.max(len, 0.01)]} />
							<meshStandardMaterial color="#ffd21f" emissive="#ffb020" emissiveIntensity={1.5} />
						</mesh>
					);
				});
			})()}
			<line>
				<primitive object={geom} attach="geometry" />
				<lineBasicMaterial color="#ffd21f" />
			</line>
		</group>
	);
};

/** separate canyon set for the Hoover Dam build */
const DAM = new THREE.Vector3(250, 0, 250);
const HooverDam: React.FC<{t: number}> = ({t}) => {
	const k = easeOut(clamp((t - c5.dam + 0.6) / 2.2));
	return (
		<group position={DAM}>
			{[-1, 1].map((s) => (
				<mesh key={s} position={[s * 16, 14, 0]} rotation-z={s * 0.12} castShadow receiveShadow>
					<boxGeometry args={[18, 30, 60]} />
					<meshStandardMaterial color="#9a6a44" flatShading roughness={1} />
				</mesh>
			))}
			<mesh position={[0, 6, -32]} rotation-x={-Math.PI / 2}>
				<planeGeometry args={[18, 40]} />
				<meshStandardMaterial color="#2f8fd0" />
			</mesh>
			<mesh position={[0, 0.2, 12]} rotation-x={-Math.PI / 2}>
				<planeGeometry args={[4, 40]} />
				<meshStandardMaterial color="#3fa4e0" />
			</mesh>
			{/* curved concrete arch, rising in layers */}
			{Array.from({length: 10}).map((_, i) => {
				const li = clamp(k * 10 - i);
				if (li <= 0) return null;
				return (
					<mesh key={i} position={[0, i * 2.4 + 1.2, 0]} rotation-y={Math.PI}>
						<cylinderGeometry args={[12 - i * 0.12, 12 - i * 0.12, 2.4 * li, 32, 1, true, -0.55, 1.1]} />
						<meshStandardMaterial color="#e7e1d4" side={THREE.DoubleSide} roughness={0.8} />
					</mesh>
				);
			})}
		</group>
	);
};

// ======================= CAMERA =======================
// [t, px, py, pz, lx, ly, lz]
const DAMCAM = (dx: number, dy: number, dz: number) => [DAM.x + dx, DAM.y + dy, DAM.z + dz];
const CAMK: number[][] = [
	[0, 30, 175, 205, -4, 0, 10],
	[P[2] - 0.6, 26, 150, 175, -4, 0, 10],
	[P[2] + 0.4, 30, 45, 70, -6, 0, 0],
	[c2.springs, -8, 22, 24, -24, 0, -6],
	[PE(2), -12, 18, 20, -24, 0, -6],
	[c3.y1855 + 0.5, 20, 13, 6, 8, 0, -14],
	[P[4] - 0.2, 22, 14, 4, 8, 0, -14],
	[c4.y1905 + 0.6, 42, 32, 40, 6, 0, -6],
	[c4.born, 20, 18, 22, 2, 0, -4],
	[c5.y1931 + 0.4, 26, 22, 30, 1, 0, 0],
	[c5.thirty - 0.25, 26, 22, 30, 1, 0, 0],
	[c5.thirty - 0.2, ...DAMCAM(0, 30, 70), ...DAMCAM(0, 10, 0)],
	[P[6] - 0.25, ...DAMCAM(0, 24, 52), ...DAMCAM(0, 12, -4)],
	[P[6] - 0.2, 32, 26, 78, 0, 0, 38],
	[c6.strip - 0.3, 34, 28, 82, 0, 0, 44],
	[c6.strip + 1.4, 40, 40, 120, -2, 4, 60],
	[c7.y1910, 62, 80, 120, 0, 0, 10],
	[c7.today + 2.5, 95, 150, 210, -2, 0, 20],
	[c8.twist, 60, 170, 150, -4, 0, 20],
	[END + 2, 55, 175, 140, -4, 0, 22],
];
function PE(n: number) {
	return P[n + 1] ?? END;
}
const CameraRig: React.FC<{t: number}> = ({t}) => {
	const {camera} = useThree();
	const [px, py, pz, lx, ly, lz] = track(t, CAMK);
	camera.position.set(px, py, pz);
	camera.lookAt(lx, ly, lz);
	(camera as THREE.PerspectiveCamera).fov = 38;
	(camera as THREE.PerspectiveCamera).far = 2000;
	camera.updateProjectionMatrix();
	return null;
};

const Scene: React.FC = () => {
	const t = useT3();
	return (
		<>
			<CameraRig t={t} />
			<color attach="background" args={['#e9cfa4']} />
			<fog attach="fog" args={['#e9cfa4', 220, 520]} />
			<hemisphereLight args={['#fff2d6', '#8a6a44', 0.9]} />
			<directionalLight
				position={[-120, 160, 60]}
				intensity={2.3}
				color="#fff0d8"
				castShadow
				shadow-mapSize-width={1024}
				shadow-mapSize-height={1024}
				shadow-camera-left={-180}
				shadow-camera-right={180}
				shadow-camera-top={180}
				shadow-camera-bottom={-180}
				shadow-camera-far={600}
			/>
			<Ground />
			<Mountains />
			<Springs t={t} />
			<Fort t={t} />
			<Railroad t={t} />
			<Plots t={t} />
			<Houses t={t} />
			<Downtown t={t} />
			<Highway t={t} />
			<Strip t={t} />
			<CityLimits t={t} />
			<HooverDam t={t} />
		</>
	);
};

// ======================= OVERLAYS =======================
const GOLD: React.CSSProperties = {
	fontFamily: 'Anton',
	background: 'linear-gradient(180deg,#fff3b0 0%,#ffd23f 45%,#e08a00 100%)',
	WebkitBackgroundClip: 'text',
	color: 'transparent',
	WebkitTextStroke: '3px #5a2d00',
	filter: 'drop-shadow(0 6px 0 rgba(60,30,0,.55))',
	lineHeight: 1,
};
const Year: React.FC<{t: number; at: number; out: number; text: string; size?: number; y?: number}> = ({t, at, out, text, size = 170, y = 360}) => {
	if (t < at || t > out + 0.25) return null;
	const k = easeOut((t - at) / 0.3);
	const o = t > out ? 1 - (t - out) / 0.25 : 1;
	return <div style={{position: 'absolute', left: 0, right: 0, top: y, textAlign: 'center', opacity: o, transform: `scale(${0.7 + 0.3 * k})`}}><span style={{...GOLD, fontSize: size}}>{text}</span></div>;
};
/** reference-style ribbon: small script line above a bold label */
const Ribbon: React.FC<{t: number; at: number; out: number; small?: string; big: string; y?: number; x?: number; color?: string}> = ({t, at, out, small, big, y = 560, x = 540, color = '#ffd23f'}) => {
	if (t < at || t > out + 0.25) return null;
	const k = easeOut((t - at) / 0.3);
	const o = t > out ? 1 - (t - out) / 0.25 : 1;
	return (
		<div style={{position: 'absolute', left: x, top: y, transform: `translate(-50%,-50%) rotate(-2deg) scale(${0.8 + 0.2 * k})`, opacity: o * k, textAlign: 'center'}}>
			{small && <div style={{display: 'inline-block', fontFamily: 'Caveat', fontSize: 36, color: '#4a2a00', background: '#fff6d8', padding: '0 14px', marginBottom: -4}}>{small}</div>}
			<div style={{fontFamily: 'Anton', fontSize: 58, color: '#1d1206', background: color, padding: '4px 22px', border: '3px solid #1d1206', boxShadow: '0 6px 0 rgba(29,18,6,.45)', whiteSpace: 'nowrap', letterSpacing: 1}}>{big}</div>
		</div>
	);
};
const Headline: React.FC<{t: number; at: number; out: number; a: string; b: string; y?: number}> = ({t, at, out, a, b, y = 560}) => {
	if (t < at || t > out + 0.25) return null;
	const k = easeOut((t - at) / 0.3);
	const o = t > out ? 1 - (t - out) / 0.25 : 1;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: y, textAlign: 'center', fontFamily: 'Anton', fontSize: 74, color: '#fff', WebkitTextStroke: '3px #1d1206', opacity: o * k, transform: `translateY(${(1 - k) * 20}px)`, filter: 'drop-shadow(0 5px 0 rgba(29,18,6,.5))'}}>
			{a} <span style={{color: '#ff8c1a'}}>{b}</span>
		</div>
	);
};

const Overlays: React.FC<{t: number}> = ({t}) => (
	<>
		{/* series badge (reference: "JODHPUR KAISE BADA · EP 1") */}
		<div style={{position: 'absolute', left: 50, top: 290, display: 'flex', gap: 6, fontFamily: 'Anton', fontSize: 30}}>
			<div style={{background: '#1d1206', color: '#ffd23f', padding: '2px 12px'}}>LAS VEGAS: HOW IT GREW</div>
			<div style={{background: '#ff8c1a', color: '#1d1206', padding: '2px 12px'}}>EP 1</div>
		</div>
		<Year t={t} at={c1.years - 0.1} out={P[2] - 0.6} text="121" />
		<Ribbon t={t} at={c1.years + 0.3} out={c1.how - 0.1} small="age of Las Vegas" big="YEARS" y={650} />
		<Headline t={t} at={c1.how} out={P[2] - 0.6} a="HOW DID IT GET" b="SO BIG?" />
		<Ribbon t={t} at={c2.springs} out={c2.named - 0.1} small="desert springs" big="GREEN MEADOWS" y={420} color="#8be37a" />
		<Ribbon t={t} at={c2.named} out={P[3] - 0.2} small="Spanish name" big={'"LAS VEGAS" = THE MEADOWS'} y={420} />
		<Year t={t} at={c3.y1855} out={c3.fort - 0.1} text="1855" />
		<Ribbon t={t} at={c3.fort} out={c3.left - 0.1} small="Mormon missionaries" big="ADOBE FORT" y={420} />
		<Ribbon t={t} at={c3.left} out={P[4] - 0.2} small="1857" big="ABANDONED" y={420} color="#ff8c6b" />
		<Year t={t} at={c4.y1905} out={c4.day - 0.1} text="1905" />
		<Ribbon t={t} at={c4.rail} out={c4.day - 0.1} small="the railroad" big="ARRIVES" y={580} color="#ff5d3a" />
		<Ribbon t={t} at={c4.day} out={c4.born - 0.1} small="May 15, 1905" big="LAND AUCTION" y={420} />
		<Headline t={t} at={c4.born} out={P[5] - 0.2} a="A TOWN IS" b="BORN" y={400} />
		<Year t={t} at={c5.y1931} out={c5.gambling - 0.1} text="1931" />
		<Ribbon t={t} at={c5.gambling} out={c5.thirty - 0.3} small="Nevada" big="GAMBLING LEGALIZED" y={420} />
		<Ribbon t={t} at={c5.thirty} out={P[6] - 0.3} small="30 miles away" big="HOOVER DAM" y={420} />
		<Year t={t} at={c6.y1941} out={c6.resort - 0.1} text="1941" />
		<Ribbon t={t} at={c6.resort} out={c6.strip - 0.1} small="Highway 91" big="FIRST RESORT" y={420} />
		<Headline t={t} at={c6.strip} out={P[7] - 0.2} a="THE" b="STRIP" y={400} />
		<Ribbon t={t} at={c7.y1910} out={c7.y1960 - 0.1} small="population · 1910" big="~900" y={420} color="#fff6d8" />
		<Ribbon t={t} at={c7.y1960} out={c7.today - 0.1} small="population · 1960" big="60,000+" y={420} color="#fff6d8" />
		<Ribbon t={t} at={c7.today} out={P[8] - 0.2} small="population · today" big="600,000+" y={420} color="#fff6d8" />
		<Ribbon t={t} at={c7.visitors} out={P[8] - 0.2} small="every year" big="~40 MILLION VISITORS" y={590} color="#ffd23f" />
		<Headline t={t} at={c8.twist} out={END + 2} a="PLOT" b="TWIST" y={380} />
		<Ribbon t={t} at={c8.strip} out={END + 2} small="gold line = city limits" big="THE STRIP IS OUTSIDE IT!" y={540} />
	</>
);

const Captions: React.FC<{t: number}> = ({t}) => {
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center'}}>
			<div style={{fontFamily: 'Anton', fontSize: 52, color: '#fff', WebkitTextStroke: '2px #1d1206', background: 'rgba(29,18,6,.45)', padding: '2px 20px', letterSpacing: 1}}>{c.t.toUpperCase()}</div>
		</div>
	);
};

export const LasVegas: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();
	const t = frame / fps;
	const rewind = t > P[2] - 0.6 && t < P[2] + 0.4;
	return (
		<AbsoluteFill style={{background: '#000'}}>
			<ThreeCanvas width={width} height={height} shadows gl={{antialias: true, preserveDrawingBuffer: true}} camera={{fov: 38, near: 0.5, far: 2000, position: [70, 95, 175]}}>
				<Scene />
			</ThreeCanvas>
			{/* warm haze at the top like the reference */}
			<AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(233,207,164,.55) 0%, rgba(233,207,164,0) 22%)'}} />
			{rewind && <AbsoluteFill style={{background: 'rgba(255,255,255,.12)'}} />}
			<Overlays t={t} />
			<Captions t={t} />
			<Audio src={staticFile('voiceover.mp3')} />
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.13 * (1 - clamp((f / fps - END) / 0.9))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(5 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</AbsoluteFill>
	);
};
