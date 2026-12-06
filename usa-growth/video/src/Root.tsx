import React from 'react';
import {Composition, continueRender, delayRender, staticFile} from 'remotion';
import {UsaGrowth} from './Video';
import {END} from './kit';

const FONTS: [string, string, string][] = [
	['Caveat', 'caveat-latin-700-normal.woff2', '400'],
	['Tiro', 'tiro-devanagari-hindi-latin-400-normal.woff2', '400'],
	['Inter', 'inter-latin-600-normal.woff2', '600'],
	['Inter', 'inter-latin-800-normal.woff2', '800'],
	['SpaceMono', 'space-mono-latin-700-normal.woff2', '400'],
	['Anton', 'anton-latin-400-normal.woff2', '400'],
];
if (typeof document !== 'undefined') {
	const h = delayRender('fonts');
	Promise.all(FONTS.map(([f, file, wt]) => new FontFace(f, `url(${staticFile(`fonts/${file}`)})`, {weight: wt}).load().then((x) => document.fonts.add(x)))).then(() => continueRender(h));
}
export const RemotionRoot: React.FC = () => <Composition id="UsaGrowth" component={UsaGrowth} durationInFrames={Math.ceil((END + 1.2) * 30)} fps={30} width={1080} height={1920} />;
