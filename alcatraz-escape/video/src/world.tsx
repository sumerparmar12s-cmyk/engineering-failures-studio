// The map "world": satellite + parchment layers in one 2048x2560 coordinate space, viewed through a camera.
import React from 'react';
import {Img, staticFile} from 'remotion';
import {ZCtx} from './kit';

export const WW = 2048;
export const WH = 2560;
// landmarks (world px)
export const A = {x: 1125, y: 1480}; // Alcatraz
export const SF_SHORE = {x: 1125, y: 1752};
export const ANGEL = {x: 1025, y: 950};
export const TIBURON = {x: 930, y: 690};
export const SF_CITY = {x: 900, y: 2120};
export const GOLDEN_GATE = {x: 488, y: 1625};

const feather = (inner: number) => `radial-gradient(closest-side, #000 ${inner}%, transparent 100%)`;

const Layer: React.FC<{src: string; x: number; y: number; w: number; h: number; style?: React.CSSProperties}> = ({src, x, y, w, h, style}) => (
	<Img src={staticFile(`img/${src}`)} style={{position: 'absolute', left: x, top: y, width: w, height: h, ...style}} />
);

export const MapWorld: React.FC<{cam: number[]; parch: number; night: number; children?: React.ReactNode}> = ({cam, parch, night, children}) => {
	const [cx, cy, z, rot] = cam;
	return (
		<div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#7f97a4'}}>
			<div
				style={{
					position: 'absolute',
					left: 0,
					top: 0,
					width: WW,
					height: WH,
					transformOrigin: '0 0',
					transform: `translate(540px,960px) rotate(${rot ?? 0}deg) scale(${z}) translate(${-cx}px,${-cy}px)`,
				}}
			>
				{parch < 1 && (
					<div style={{position: 'absolute', inset: 0, filter: 'saturate(.85) brightness(.88) contrast(1.05)'}}>
						<Layer src="sat_world.jpg" x={0} y={0} w={WW} h={WH} />
						<Layer src="sat_alcatraz.jpg" x={960} y={1280} w={384} h={384} style={{WebkitMaskImage: feather(55), maskImage: feather(55)}} />
						<Layer src="sat_island.jpg" x={1088} y={1440} w={80} h={80} style={{WebkitMaskImage: feather(60), maskImage: feather(60)}} />
					</div>
				)}
				{parch > 0 && (
					<div style={{position: 'absolute', inset: 0, opacity: parch}}>
						<Layer src="parchment_world.jpg" x={0} y={0} w={WW} h={WH} />
						<Layer src="parchment_island_shadow.png" x={1089.5} y={1442.5} w={80} h={80} />
						<Layer src="parchment_island.png" x={1088} y={1440} w={80} h={80} />
					</div>
				)}
				<ZCtx.Provider value={z}>{children}</ZCtx.Provider>
			</div>
			{night > 0 && <div style={{position: 'absolute', inset: 0, background: '#2b4282', mixBlendMode: 'multiply', opacity: night * 0.8}} />}
			{night > 0 && <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(circle at 50% 45%, transparent 30%, rgba(5,10,25,.55) 100%)', opacity: night}} />}
		</div>
	);
};
