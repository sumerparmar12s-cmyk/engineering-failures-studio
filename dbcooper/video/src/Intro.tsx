// "PART n" badge, rendered as a transparent overlay for the start of each series part.
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Pop, TCtx} from './kit';

const COLORS: Record<number, string> = {1: '#1f6fe0', 2: '#ff3d6e', 3: '#7048e8'};

export const Badge: React.FC<{n: number}> = ({n}) => (
	<TCtx.Provider value={1}>
		<AbsoluteFill>
			<Pop at={0} x={540} y={330}>
				<div style={{fontFamily: 'Inter', fontWeight: 800, fontSize: 76, color: '#fff', background: COLORS[n] ?? '#1f6fe0', padding: '8px 40px', borderRadius: 22, letterSpacing: 6, boxShadow: '0 8px 0 rgba(20,30,60,.3)', border: '5px solid #fff'}}>PART {n}</div>
			</Pop>
		</AbsoluteFill>
	</TCtx.Provider>
);
