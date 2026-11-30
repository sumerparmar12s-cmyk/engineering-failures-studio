import React from 'react';
import {Composition, continueRender, delayRender, staticFile} from 'remotion';
import {DBCooperVideo} from './Video';
import {Badge} from './Intro';
import {END} from './kit';

const FONTS: [string, string, string][] = [
	['Caveat', 'caveat-latin-700-normal.woff2', '400'],
	['Tiro', 'tiro-devanagari-hindi-latin-400-normal.woff2', '400'],
	['Inter', 'inter-latin-600-normal.woff2', '600'],
	['Inter', 'inter-latin-800-normal.woff2', '800'],
];
if (typeof document !== 'undefined') {
	const h = delayRender('fonts');
	Promise.all(
		FONTS.map(([family, file, weight]) =>
			new FontFace(family, `url(${staticFile(`fonts/${file}`)})`, {weight}).load().then((f) => {
				document.fonts.add(f);
			}),
		),
	).then(() => continueRender(h));
}

export const FPS = 30;
export const RemotionRoot: React.FC = () => (
	<>
	<Composition id="Badge" component={Badge} durationInFrames={1} fps={FPS} width={1080} height={1920} defaultProps={{n: 1}} />
	<Composition id="DBCooper" component={DBCooperVideo} durationInFrames={Math.ceil((END + 1.4) * FPS)} fps={FPS} width={1080} height={1920} />
	</>
);
