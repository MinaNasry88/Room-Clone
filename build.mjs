// Bundles src/ into dist/ (index.html + game.js). `node build.mjs --serve` rebuilds on request.
import { build, context } from 'esbuild';
import { copyFileSync, mkdirSync } from 'node:fs';

const opts = {
  entryPoints: ['src/main.js'],
  bundle: true,
  format: 'iife',
  target: 'es2020',
  outfile: 'dist/game.js',
  minify: !process.argv.includes('--dev') && !process.argv.includes('--serve'),
  sourcemap: process.argv.includes('--serve') || process.argv.includes('--dev'),
  logLevel: 'info',
};

mkdirSync('dist', { recursive: true });
copyFileSync('src/index.html', 'dist/index.html');

if (process.argv.includes('--serve')) {
  const ctx = await context(opts);
  const { port } = await ctx.serve({ servedir: 'dist', port: 5173 });
  console.log(`Vesper is at http://localhost:${port}`);
} else {
  await build(opts);
}
