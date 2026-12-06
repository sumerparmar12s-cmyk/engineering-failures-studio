// How the USA Grew: 13 Colonies to 50 States — real 3D terrain (elevation tiles) + satellite, territories light up
// via a custom shader, transcontinental railroad, day->night city lights, follow/subscribe end card.
// Every beat is cued to a spoken word via w(phrase, paragraph). Overlay text lives between y≈300 and y≈1140.
import React, {useEffect, useMemo, useState} from 'react';
import {AbsoluteFill, Audio, Img, Sequence, continueRender, delayRender, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import captions from '../captions.json';
import geo from '../public/img/geo.json';
import {clamp, ease, easeOut, END, lerp, P, track, w} from './kit';

// ======================= CUES =======================
const c1 = {deal: w('single deal', 1), doubled: w('doubled in size', 1), cents: w('three cents', 1), but: w('But in 1776', 1), y1776: w('in 1776', 1), thirteen: w('thirteen colonies', 1), how: w('So how', 1), grow: w('grow into this', 1)};
const c2 = {step: w('Step one', 2), y1783: w('1783', 2), war: w('Revolutionary War', 2), britain: w('Britain', 2), east: w('east of the Mississippi', 2)};
const c3 = {step: w('Step two', 3), y1803: w('1803', 3), lp: w('Louisiana Purchase', 3), france: w('from France', 3), doubled: w('doubled', 3)};
const c4 = {fast: w('filled in fast', 4), fl: w('Florida', 4), y1819: w('1819', 4), tx: w('Texas', 4), or: w('Oregon', 4), y1848: w('in 1848', 4), ca: w('California', 4), sw: w('Southwest', 4)};
const c5 = {y1867: w('In 1867', 5), ak: w('Alaska', 5), cents: w('two cents', 5), y1869: w('in 1869', 5), rail: w('a railroad', 5), coasts: w('both coasts', 5)};
const c6 = {hi: w('Hawaii joined', 6), y1959: w('in 1959', 6), states: w('became states', 6), fifty: w('fifty', 6)};
const c7 = {from: w('Thirteen colonies', 7), fifty: w('fifty states', 7), years: w('two hundred years', 7)};
const c8 = {follow: w('follow on Instagram', 8), fb: w('Facebook', 8), sub: w('subscribe on YouTube', 8)};

// ======================= SOUND =======================
const SFX: [number, string, number][] = [
	[0, 'whoosh', 0.45], [c1.deal, 'boom', 0.65], [c1.cents, 'ding', 0.45], [c1.but - 0.1, 'swipe', 0.5], [c1.y1776, 'hit', 0.6], [c1.thirteen, 'sparkle', 0.45], [c1.grow - 0.3, 'riser', 0.45], [c1.grow + 0.2, 'boom', 0.6],
	[c2.step, 'pop', 0.5], [c2.y1783, 'hit', 0.55], [c2.east, 'whoosh', 0.5],
	[c3.step, 'pop', 0.5], [c3.y1803, 'hit', 0.55], [c3.lp, 'boom', 0.6], [c3.doubled, 'ding', 0.45],
	[c4.fast, 'whoosh', 0.45], [c4.fl, 'pop', 0.5], [c4.tx, 'pop', 0.5], [c4.or, 'pop', 0.5], [c4.ca, 'boom', 0.5],
	[c5.y1867, 'hit', 0.55], [c5.ak, 'whoosh', 0.5], [c5.cents, 'ding', 0.4], [c5.y1869, 'hit', 0.5], [c5.rail, 'engine', 0.55],
	[c6.hi, 'whoosh', 0.5], [c6.y1959, 'hit', 0.55], [c6.states, 'sparkle', 0.5], [c6.fifty, 'ding', 0.45],
	[c7.from - 0.2, 'riser', 0.45], [c7.fifty, 'boom', 0.6],
	[c8.follow - 0.2, 'whoosh', 0.45], [c8.follow + 0.4, 'pop', 0.5], [c8.fb + 0.1, 'pop', 0.5], [c8.sub + 0.3, 'pop', 0.5],
];

// ======================= TERRITORY TIMELINE =======================
// ids: 1 13 colonies, 2 1783, 3 Louisiana, 4 Florida, 5 Texas, 6 Oregon, 7 Mexican Cession, 8 Gadsden, 9 Alaska, 10 Hawaii
const ACQ: number[] = [0, c1.y1776 + 0.4, c2.britain, c3.lp, c4.fl, c4.tx, c4.or, c4.ca, c4.sw, c5.ak, c6.hi];
const COLORS = ['#000000', '#ff4d6d', '#ff8c1a', '#f7c600', '#3fbf6f', '#18b5a8', '#3a86ff', '#8338ec', '#f15bb5', '#00a6ed', '#ffd21f'];
const PREVIEW: [number, number] = [c1.grow - 0.1, P[2] - 0.25]; // hook: flash the finished map, then rewind
const alphaOf = (id: number, t: number) => {
	if (t < c1.but - 0.1) return id === 3 ? clamp((t - c1.deal + 0.3) / 0.5) : id === 1 || id === 2 ? 0.0 : 0;
	if (t > PREVIEW[0] && t < PREVIEW[1]) return id === 1 ? 1 : clamp(Math.min((t - PREVIEW[0]) / 0.35, (PREVIEW[1] - t) / 0.3));
	return clamp((t - ACQ[id]) / 0.7);
};
const flashOf = (id: number, t: number) => {
	if (id === 3 && t < c1.but - 0.1) return clamp((t - c1.deal) / 0.6) * (0.6 + 0.4 * Math.sin(t * 6));
	const d = t - ACQ[id];
	let f = d > 0 && d < 1.6 ? Math.sin(Math.min(1, d / 1.6) * Math.PI) : 0;
	if (id >= 9) {
		const s = t - c6.states;
		if (s > 0 && s < 1.8) f = Math.max(f, Math.sin((s / 1.8) * Math.PI));
	}
	return f;
};
const nightOf = (t: number) => clamp((t - c7.from) / 1.4);

// ======================= WORLD =======================
const WW = 400;
const DD = (WW * geo.H) / geo.W;
const uv2xz = (u: number, v: number): [number, number] => [(u - 0.5) * WW, (v - 0.5) * DD];
const A = geo.anchors as Record<string, [number, number]>;
const HSCALE = 7;

const useTex = (src: string, nearest = false) => {
	const [tex, setTex] = useState<THREE.Texture | null>(null);
	const [handle] = useState(() => delayRender(`tex ${src}`));
	useEffect(() => {
		new THREE.TextureLoader().load(staticFile(`img/${src}`), (t) => {
			t.colorSpace = nearest ? THREE.NoColorSpace : THREE.SRGBColorSpace;
			t.anisotropy = 8;
			if (nearest) {
				t.minFilter = THREE.NearestFilter;
				t.magFilter = THREE.NearestFilter;
				t.generateMipmaps = false;
			}
			setTex(t);
			continueRender(handle);
		});
	}, [src, nearest, handle]);
	return tex;
};

/** terrain geometry displaced from height.png (done on the CPU so normals give real hill shading) */
const useTerrain = () => {
	const [g, setG] = useState<THREE.PlaneGeometry | null>(null);
	const [handle] = useState(() => delayRender('terrain'));
	useEffect(() => {
		const img = new Image();
		img.onload = () => {
			const c = document.createElement('canvas');
			c.width = img.width;
			c.height = img.height;
			const ctx = c.getContext('2d')!;
			ctx.drawImage(img, 0, 0);
			const px = ctx.getImageData(0, 0, img.width, img.height).data;
			const SX = 640;
			const SZ = Math.round((SX * DD) / WW);
			const geom = new THREE.PlaneGeometry(WW, DD, SX, SZ);
			geom.rotateX(-Math.PI / 2);
			const pos = geom.attributes.position as THREE.BufferAttribute;
			const uv = geom.attributes.uv as THREE.BufferAttribute;
			for (let i = 0; i < pos.count; i++) {
				const u = uv.getX(i);
				const v = 1 - uv.getY(i);
				const x = Math.min(img.width - 1, Math.floor(u * img.width));
				const y = Math.min(img.height - 1, Math.floor(v * img.height));
				pos.setY(i, (px[(y * img.width + x) * 4] / 255) * HSCALE);
			}
			geom.computeVertexNormals();
			setG(geom);
			continueRender(handle);
		};
		img.src = staticFile('img/height.png');
	}, [handle]);
	return g;
};

const Terrain: React.FC<{t: number}> = ({t}) => {
	const sat = useTex('sat.jpg');
	const idx = useTex('idx.png', true);
	const lights = useTex('lights.jpg');
	const geom = useTerrain();
	const uniforms = useMemo(
		() => ({
			idxMap: {value: null as THREE.Texture | null},
			lightsMap: {value: null as THREE.Texture | null},
			alphas: {value: new Array(11).fill(0)},
			flashes: {value: new Array(11).fill(0)},
			tints: {value: COLORS.map((c) => new THREE.Color(c))},
			night: {value: 0},
			texel: {value: new THREE.Vector2(1 / geo.W, 1 / geo.H)},
		}),
		[],
	);
	const mat = useMemo(() => {
		const m = new THREE.MeshStandardMaterial({roughness: 1, metalness: 0});
		m.onBeforeCompile = (sh) => {
			Object.assign(sh.uniforms, uniforms);
			sh.fragmentShader =
				`uniform sampler2D idxMap; uniform sampler2D lightsMap; uniform float alphas[11]; uniform float flashes[11]; uniform vec3 tints[11]; uniform float night; uniform vec2 texel;
				 float idAt(vec2 uv){ return floor(texture2D(idxMap, uv).r * 255.0 / 20.0 + 0.5); }
				 float aOf(float id){ float a=0.0; for(int i=0;i<11;i++){ if(abs(float(i)-id)<0.5) a=alphas[i]; } return a; }
				 float fOf(float id){ float a=0.0; for(int i=0;i<11;i++){ if(abs(float(i)-id)<0.5) a=flashes[i]; } return a; }
				 vec3 cOf(float id){ vec3 a=vec3(0.0); for(int i=0;i<11;i++){ if(abs(float(i)-id)<0.5) a=tints[i]; } return a; }
				` + sh.fragmentShader;
			sh.fragmentShader = sh.fragmentShader.replace(
				'#include <map_fragment>',
				`#include <map_fragment>
				 float id = idAt(vMapUv);
				 float lum = dot(diffuseColor.rgb, vec3(0.299,0.587,0.114));
				 if (id < 0.5) {
				   diffuseColor.rgb = mix(diffuseColor.rgb, vec3(lum), 0.55) * 0.62;
				 } else {
				   float a = aOf(id); float f = fOf(id); vec3 tc = cOf(id);
				   vec3 off = vec3(lum) * 0.42;
				   vec3 on = mix(diffuseColor.rgb * 1.08, tc, 0.2 + 0.38 * f);
				   diffuseColor.rgb = mix(off, on, a);
				   // glowing border with neighbouring territories
				   float e = 0.0;
				   e += step(0.5, abs(idAt(vMapUv + vec2(texel.x*2.0,0.0)) - id));
				   e += step(0.5, abs(idAt(vMapUv - vec2(texel.x*2.0,0.0)) - id));
				   e += step(0.5, abs(idAt(vMapUv + vec2(0.0,texel.y*2.0)) - id));
				   e += step(0.5, abs(idAt(vMapUv - vec2(0.0,texel.y*2.0)) - id));
				   diffuseColor.rgb = mix(diffuseColor.rgb, vec3(1.0, 0.86, 0.35), clamp(e, 0.0, 1.0) * a * (0.55 + 0.45 * f) * (1.0 - night));
				 }`,
			);
			sh.fragmentShader = sh.fragmentShader.replace(
				'#include <dithering_fragment>',
				`#include <dithering_fragment>
				 vec3 L = texture2D(lightsMap, vMapUv).rgb;
				 float inside = step(0.5, idAt(vMapUv));
				 vec3 nightCol = gl_FragColor.rgb * 0.16 + L * (0.6 + 1.6 * inside);
				 gl_FragColor.rgb = mix(gl_FragColor.rgb, nightCol, night);`,
			);
		};
		return m;
	}, [uniforms]);
	if (sat) mat.map = sat;
	uniforms.idxMap.value = idx;
	uniforms.lightsMap.value = lights;
	for (let i = 0; i < 11; i++) {
		uniforms.alphas.value[i] = alphaOf(i, t);
		uniforms.flashes.value[i] = flashOf(i, t);
	}
	uniforms.night.value = nightOf(t);
	if (!geom || !sat || !idx || !lights) return null;
	return <mesh geometry={geom} material={mat} receiveShadow />;
};

/** transcontinental railroad: Omaha -> Promontory -> Sacramento, drawn in 1869, with a train */
const Railroad: React.FC<{t: number}> = ({t}) => {
	const k = clamp((t - c5.rail + 0.2) / 2.2);
	const curve = useMemo(() => {
		const pts = (geo.rail as [number, number][]).map(([u, v], i) => {
			const [x, z] = uv2xz(u, v);
			return new THREE.Vector3(x, (geo.railElev as number[])[i] * HSCALE + 0.9, z);
		});
		return new THREE.CatmullRomCurve3(pts.reverse());
	}, []);
	const tube = useMemo(() => new THREE.TubeGeometry(curve, 240, 0.55, 8, false), [curve]);
	if (k <= 0 || t > c7.from + 1.5) return null;
	const count = Math.floor(tube.index!.count * k);
	tube.setDrawRange(0, count - (count % 3));
	const head = curve.getPointAt(Math.min(0.999, k));
	const ahead = curve.getPointAt(Math.min(1, k + 0.002));
	const ang = Math.atan2(ahead.x - head.x, ahead.z - head.z);
	return (
		<group>
			<mesh geometry={tube}>
				<meshStandardMaterial color="#2b1d14" emissive="#ff6b2b" emissiveIntensity={0.35} />
			</mesh>
			<group position={head} rotation-y={ang}>
				<mesh position={[0, 1, 0]} castShadow>
					<boxGeometry args={[2.2, 2, 5]} />
					<meshStandardMaterial color="#1f1f24" />
				</mesh>
				<mesh position={[0, 1, -5.6]}>
					<boxGeometry args={[2.1, 1.8, 5]} />
					<meshStandardMaterial color="#b0412e" />
				</mesh>
				<mesh position={[0, 3, 1.5]}>
					<sphereGeometry args={[1.2, 10, 8]} />
					<meshStandardMaterial color="#e9e4da" transparent opacity={0.7} />
				</mesh>
			</group>
		</group>
	);
};

// ======================= CAMERA =======================
const [col13x, col13z] = uv2xz(...A.col13);
const [lpx, lpz] = uv2xz(...A.lp);
const [akx, akz] = uv2xz(...A.ak);
const [hix, hiz] = uv2xz(...A.hi);
const [orx, orz] = uv2xz(...A.or);
const [txx, txz] = uv2xz(...A.tx);
// [t, px,py,pz, lx,ly,lz]
const CAMK: number[][] = [
	[0, lpx + 20, 300, lpz + 260, lpx, 0, lpz],
	[c1.but - 0.2, lpx + 10, 270, lpz + 230, lpx, 0, lpz],
	[c1.y1776 + 0.6, col13x + 60, 45, col13z + 75, col13x - 5, 0, col13z - 5],
	[c1.how, col13x + 45, 70, col13z + 95, col13x - 12, 0, col13z - 10],
	[c1.grow + 0.4, 0, 330, 240, -10, 0, -25],
	[P[2] - 0.2, 10, 310, 230, -10, 0, -25],
	[c2.britain, col13x + 10, 150, col13z + 150, col13x - 45, 0, col13z - 5],
	[P[3], col13x, 160, col13z + 160, col13x - 50, 0, col13z],
	[c3.lp + 0.4, lpx + 30, 230, lpz + 210, lpx + 10, 0, lpz - 5],
	[c4.fl, lpx + 70, 220, lpz + 240, lpx + 40, 0, lpz + 30],
	[c4.or, txx - 20, 260, txz + 230, txx - 50, 0, txz - 40],
	[c4.ca + 0.4, orx + 40, 270, orz + 300, orx + 30, 0, orz + 70],
	[c5.ak - 0.2, akx + 40, 150, akz + 190, akx + 10, 0, akz + 28],
	[c5.y1869 - 0.2, akx + 40, 150, akz + 190, akx + 10, 0, akz + 28],
	[c5.rail + 0.4, -40, 220, 200, -50, 0, -30],
	[c6.hi - 0.3, -40, 220, 200, -50, 0, -30],
	[c6.hi + 0.4, hix + 10, 90, hiz + 125, hix, 0, hiz + 16],
	[c6.y1959, hix + 10, 90, hiz + 125, hix, 0, hiz + 16],
	[c6.states, -50, 300, 300, -50, 0, 40],
	[c7.from, 0, 340, 270, -10, 0, -15],
	[END + 2, 0, 320, 250, -10, 0, -15],
];
const CameraRig: React.FC<{t: number}> = ({t}) => {
	const {camera} = useThree();
	const [px0, py0, pz0, lx, ly, lz] = track(t, CAMK);
	const F = 1.18;
	const [px, py, pz] = [lx + (px0 - lx) * F, ly + (py0 - ly) * F, lz + (pz0 - lz) * F];
	camera.position.set(px, py, pz);
	camera.lookAt(lx, ly, lz - (py - ly) * 0.22);
	(camera as THREE.PerspectiveCamera).fov = 40;
	(camera as THREE.PerspectiveCamera).far = 3000;
	camera.updateProjectionMatrix();
	return null;
};

const Scene: React.FC = () => {
	const f = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = f / fps;
	return (
		<>
			<CameraRig t={t} />
			<color attach="background" args={['#0b1428']} />
			<fog attach="fog" args={['#1a2a4a', 500, 1100]} />
			<hemisphereLight args={['#ffffff', '#3b4a66', 1.0]} />
			<directionalLight position={[-150, 120, 80]} intensity={2.4} color="#fff3dd" />
			<Terrain t={t} />
			<Railroad t={t} />
		</>
	);
};

// ======================= OVERLAYS =======================
const GOLD: React.CSSProperties = {
	fontFamily: 'Anton',
	background: 'linear-gradient(180deg,#fff3b0 0%,#ffd23f 45%,#e08a00 100%)',
	WebkitBackgroundClip: 'text',
	color: 'transparent',
	WebkitTextStroke: '3px #3a1d00',
	filter: 'drop-shadow(0 6px 0 rgba(20,10,0,.6))',
	lineHeight: 1,
};
const fadeK = (t: number, at: number, out: number) => (t < at || t > out + 0.25 ? 0 : Math.min(easeOut((t - at) / 0.3), t > out ? 1 - (t - out) / 0.25 : 1));
const Year: React.FC<{t: number; at: number; out: number; text: string; y?: number; size?: number}> = ({t, at, out, text, y = 330, size = 160}) => {
	const k = fadeK(t, at, out);
	if (k <= 0) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: y, textAlign: 'center', opacity: k, transform: `scale(${0.75 + 0.25 * k})`}}>
			<span style={{...GOLD, fontSize: size}}>{text}</span>
		</div>
	);
};
const Ribbon: React.FC<{t: number; at: number; out: number; small?: string; big: string; y?: number; color?: string}> = ({t, at, out, small, big, y = 560, color = '#ffd23f'}) => {
	const k = fadeK(t, at, out);
	if (k <= 0) return null;
	return (
		<div style={{position: 'absolute', left: 540, top: y, transform: `translate(-50%,-50%) rotate(-2deg) scale(${0.8 + 0.2 * k})`, opacity: k, textAlign: 'center'}}>
			{small && <div style={{display: 'inline-block', fontFamily: 'Caveat', fontSize: 38, color: '#2a1600', background: '#fff6d8', padding: '0 14px', marginBottom: -4}}>{small}</div>}
			<div style={{fontFamily: 'Anton', fontSize: 60, color: '#120b04', background: color, padding: '4px 24px', border: '3px solid #120b04', boxShadow: '0 6px 0 rgba(0,0,0,.45)', whiteSpace: 'nowrap', letterSpacing: 1}}>{big}</div>
		</div>
	);
};
const Headline: React.FC<{t: number; at: number; out: number; a: string; b: string; y?: number}> = ({t, at, out, a, b, y = 540}) => {
	const k = fadeK(t, at, out);
	if (k <= 0) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: y, textAlign: 'center', fontFamily: 'Anton', fontSize: 80, color: '#fff', WebkitTextStroke: '3px #120b04', opacity: k, filter: 'drop-shadow(0 5px 0 rgba(0,0,0,.55))'}}>
			{a} <span style={{color: '#ffd23f'}}>{b}</span>
		</div>
	);
};

const FollowCard: React.FC<{t: number}> = ({t}) => {
	if (t < c8.follow - 0.3) return null;
	const items: [string, string, string, number][] = [
		['instagram', 'linear-gradient(45deg,#feda75,#fa7e1e,#d62976,#962fbf,#4f5bd5)', 'FOLLOW', c8.follow + 0.4],
		['facebook', '#1877F2', 'FOLLOW', c8.fb + 0.1],
		['youtube', '#FF0000', 'SUBSCRIBE', c8.sub + 0.3],
	];
	const bg = clamp((t - c8.follow + 0.3) / 0.4);
	return (
		<>
			<AbsoluteFill style={{background: `rgba(5,8,18,${0.55 * bg})`}} />
			<div style={{position: 'absolute', left: 0, right: 0, top: 470, textAlign: 'center', fontFamily: 'Anton', fontSize: 66, color: '#fff', opacity: bg, letterSpacing: 2}}>FOR THE NEXT EPISODE</div>
			<div style={{position: 'absolute', left: 0, right: 0, top: 640, display: 'flex', justifyContent: 'center', gap: 50}}>
				{items.map(([name, col, label, at]) => {
					const k = easeOut(clamp((t - at) / 0.35));
					return (
						<div key={name} style={{textAlign: 'center', opacity: k, transform: `translateY(${(1 - k) * 40}px) scale(${0.7 + 0.3 * k})`}}>
							<div style={{width: 210, height: 210, borderRadius: 52, background: col, display: 'flex', alignItems: 'center', justifyContent: 'center', boxShadow: '0 12px 30px rgba(0,0,0,.5)'}}>
								<Img src={staticFile(`img/${name}.svg`)} style={{width: 120, height: 120, filter: 'invert(1)'}} />
							</div>
							<div style={{marginTop: 18, fontFamily: 'Anton', fontSize: 46, color: '#fff', letterSpacing: 2}}>{label}</div>
						</div>
					);
				})}
			</div>
		</>
	);
};

const Overlays: React.FC<{t: number}> = ({t}) => (
	<>
		<div style={{position: 'absolute', left: 50, top: 290, display: 'flex', gap: 6, fontFamily: 'Anton', fontSize: 30}}>
			<div style={{background: '#120b04', color: '#ffd23f', padding: '2px 12px'}}>USA: HOW IT GREW</div>
			<div style={{background: '#ff4d6d', color: '#fff', padding: '2px 12px'}}>1776 → 1959</div>
		</div>
		<Ribbon t={t} at={c1.deal} out={c1.cents - 0.1} small="one deal" big="SIZE ×2" />
		<Ribbon t={t} at={c1.cents} out={c1.but - 0.15} small="price" big="≈ 3¢ PER ACRE" color="#fff6d8" />
		<Year t={t} at={c1.y1776} out={c1.how - 0.1} text="1776" />
		<Ribbon t={t} at={c1.thirteen} out={c1.how - 0.1} small="along the Atlantic" big="13 COLONIES" color="#ff8fa3" />
		<Headline t={t} at={c1.how} out={P[2] - 0.3} a="HOW DID IT GROW" b="INTO THIS?" />
		<Ribbon t={t} at={c2.step} out={c2.y1783 - 0.05} big="STEP 1" y={420} color="#ffffff" />
		<Year t={t} at={c2.y1783} out={P[3] - 0.15} text="1783" />
		<Ribbon t={t} at={c2.britain} out={P[3] - 0.15} small="from Britain" big="EAST OF THE MISSISSIPPI" color="#ffb066" />
		<Ribbon t={t} at={c3.step} out={c3.y1803 - 0.05} big="STEP 2" y={420} color="#ffffff" />
		<Year t={t} at={c3.y1803} out={c3.doubled - 0.1} text="1803" />
		<Ribbon t={t} at={c3.lp} out={c3.doubled - 0.1} small="from France" big="LOUISIANA PURCHASE" />
		<Headline t={t} at={c3.doubled} out={P[4] - 0.15} a="SIZE" b="×2" y={340} />
		<Ribbon t={t} at={c3.doubled + 0.2} out={P[4] - 0.15} small="≈ 3¢ per acre" big="DOUBLED" color="#fff6d8" />
		<Year t={t} at={c4.fl} out={c4.tx - 0.1} text="1819" />
		<Ribbon t={t} at={c4.fl} out={c4.tx - 0.1} small="from Spain" big="FLORIDA" color="#8be3a5" />
		<Year t={t} at={c4.tx} out={c4.or - 0.1} text="1845" />
		<Ribbon t={t} at={c4.tx} out={c4.or - 0.1} small="annexed" big="TEXAS" color="#7fe0d6" />
		<Year t={t} at={c4.or} out={c4.y1848 - 0.1} text="1846" />
		<Ribbon t={t} at={c4.or} out={c4.y1848 - 0.1} small="Oregon Country" big="OREGON" color="#9cc1ff" />
		<Year t={t} at={c4.y1848} out={P[5] - 0.15} text="1848" />
		<Ribbon t={t} at={c4.ca} out={P[5] - 0.15} small="from Mexico" big="CALIFORNIA & SOUTHWEST" color="#c9a6ff" />
		<Year t={t} at={c5.y1867} out={c5.y1869 - 0.1} text="1867" />
		<Ribbon t={t} at={c5.ak} out={c5.cents - 0.1} small="from Russia" big="ALASKA" color="#8fd8ff" />
		<Ribbon t={t} at={c5.cents} out={c5.y1869 - 0.1} small="price" big="≈ 2¢ PER ACRE" color="#fff6d8" />
		<Year t={t} at={c5.y1869} out={P[6] - 0.15} text="1869" />
		<Ribbon t={t} at={c5.rail} out={P[6] - 0.15} small="coast to coast" big="TRANSCONTINENTAL RAILROAD" color="#ffb066" />
		<Year t={t} at={c6.hi} out={c6.y1959 - 0.1} text="1898" />
		<Ribbon t={t} at={c6.hi} out={c6.y1959 - 0.1} small="annexed" big="HAWAII" color="#ffe680" />
		<Year t={t} at={c6.y1959} out={P[7] - 0.15} text="1959" />
		<Ribbon t={t} at={c6.states} out={P[7] - 0.15} small="statehood" big="STATES 49 & 50" />
		<Year t={t} at={c7.from} out={c8.follow - 0.35} text="13 → 50" size={190} />
		<Ribbon t={t} at={c7.years} out={c8.follow - 0.35} small="1776 – 1959" big="IN UNDER 200 YEARS" />
		<FollowCard t={t} />
	</>
);

const Captions: React.FC<{t: number}> = ({t}) => {
	const c = (captions as {t: string; s: number; e: number}[]).find((x) => t >= x.s && t < x.e);
	if (!c) return null;
	return (
		<div style={{position: 'absolute', left: 0, right: 0, top: 1185, display: 'flex', justifyContent: 'center'}}>
			<div style={{fontFamily: 'Anton', fontSize: 52, color: '#fff', WebkitTextStroke: '2px #120b04', background: 'rgba(10,8,6,.5)', padding: '2px 20px', letterSpacing: 1}}>{c.t.toUpperCase()}</div>
		</div>
	);
};

export const UsaGrowth: React.FC<{audioOnly?: boolean}> = ({audioOnly}) => {
	const frame = useCurrentFrame();
	const {fps, width, height} = useVideoConfig();
	const t = frame / fps;
	return (
		<AbsoluteFill style={{background: '#000'}}>
			{audioOnly ? null : <>
			<ThreeCanvas width={width} height={height} gl={{antialias: true, preserveDrawingBuffer: true}} camera={{fov: 40, near: 1, far: 3000, position: [0, 300, 250]}}>
				<Scene />
			</ThreeCanvas>
			<AbsoluteFill style={{background: 'radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(0,0,0,.45) 100%)'}} />
			<Overlays t={t} />
			<Captions t={t} />
			</>}
			<Audio src={staticFile('voiceover.mp3')} />
			<Audio src={staticFile('sfx/music.mp3')} volume={(f) => 0.14 * (1 - clamp((f / fps - END) / 1.2))} />
			{SFX.map(([st, name, vol], i) => (
				<Sequence key={i} from={Math.max(0, Math.round(st * fps))} durationInFrames={Math.round(5 * fps)}>
					<Audio src={staticFile(`sfx/${name}.wav`)} volume={vol} />
				</Sequence>
			))}
		</AbsoluteFill>
	);
};
