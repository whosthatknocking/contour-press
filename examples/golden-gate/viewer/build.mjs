import { readFileSync } from 'node:fs';
import { build } from 'esbuild';

const license = readFileSync('node_modules/three/LICENSE', 'utf8');
await build({
  entryPoints: ['preview.js'],
  outfile: '../../../docs/preview.min.js',
  format: 'iife',
  bundle: true,
  minify: true,
  target: 'es2020',
  legalComments: 'eof',
  banner: { js: '/*! Three.js and addons\n' + license + '*/' }
});
