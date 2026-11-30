// Map world in z10 Web-Mercator pixel space. Layers are stacked low->high detail; the camera never
// zooms past a layer's native resolution, so the map stays sharp.
import React from 'react';
import {Img, staticFile} from 'remotion';
import geo from '../geo.json';
import {ZCtx} from './kit';

export const PT = geo.pts as Record<string, [number, number]>;
const LAYERS = geo.layers as {src: string; x: number; y: number; w: number; h: number}[];

export const MapWorld: React.FC<{cam: number[]; night: number; children?: React.ReactNode}> = ({cam, night, children}) => {
	const [cx, cy, z, rot] = cam;
	return (
		<div style={{position: 'absolute', inset: 0, overflow: 'hidden', background: '#1e76cd'}}>
			<div
				style={{
					position: 'absolute',
					left: 0,
					top: 0,
					width: 10,
					height: 10,
					transformOrigin: '0 0',
					transform: `translate(540px,960px) rotate(${rot ?? 0}deg) scale(${z}) translate(${-cx}px,${-cy}px)`,
				}}
			>
				{LAYERS.map((l) => (
					<Img key={l.src} src={staticFile(`img/${l.src}`)} style={{position: 'absolute', left: l.x, top: l.y, width: l.w, height: l.h}} />
				))}
				<svg style={{position: 'absolute', left: 0, top: 0, overflow: 'visible'}} width={10} height={10}>
					{(geo.borders as string[]).map((d, i) => (
						<path key={i} d={d} fill="none" stroke="#ffffff" strokeWidth={3 / z} strokeDasharray={`${14 / z} ${9 / z}`} strokeLinejoin="round" opacity={0.85} />
					))}
				</svg>
				<ZCtx.Provider value={z}>{children}</ZCtx.Provider>
			</div>
			{night > 0 && <div style={{position: 'absolute', inset: 0, background: '#1b2f6e', mixBlendMode: 'multiply', opacity: night * 0.78}} />}
		</div>
	);
};
