import React from 'react';
import {Composition, continueRender, delayRender, staticFile} from 'remotion';
import {AlcatrazVideo} from './Video';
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
	<Composition id="Alcatraz" component={AlcatrazVideo} durationInFrames={Math.ceil((END + 2.6) * FPS)} fps={FPS} width={1080} height={1920} />
);
