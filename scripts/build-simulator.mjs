import { spawnSync } from 'node:child_process';
import { cpSync, existsSync, mkdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const root = fileURLToPath(new URL('../', import.meta.url));
const base = 'simulador/';
const recursos = ['index.html', 'src/app.js', 'estilos/estilos.css', 'fuentes/google-sans-flex-latin-full-normal.woff2', 'fuentes/roboto-mono-latin-400-normal.woff2', 'fuentes/roboto-mono-latin-500-normal.woff2', ...['bloque_1_param', 'bloque_2_param', 'parametro', 'conector', 'tuerca', 'cuna'].map(n => `modelos/${n}.stl`)];
for (const recurso of recursos) if (!existsSync(root + base + recurso)) throw new Error(`Falta el recurso ${base + recurso}`);
const fuentes = ['Tokens', 'AST', 'Lexer', 'Parser', 'Interpreter'].map(n => `src/main/scala/sculpter/${n}.scala`);
mkdirSync(root + base + 'generado', { recursive: true });
// The three.js files come from npm (exact version in package.json). The static page loads them from vendor/ through the import map.
const three = { 'build/three.module.js': 'three.module.js', 'examples/jsm/controls/OrbitControls.js': 'addons/controls/OrbitControls.js', 'examples/jsm/loaders/STLLoader.js': 'addons/loaders/STLLoader.js', 'LICENSE': 'LICENSE' };
for (const [origen, d] of Object.entries(three)) cpSync(root + 'node_modules/three/' + origen, root + base + 'vendor/three/' + d);
const r = spawnSync('scala-cli', ['package', '--power', '--server=false', '--scala', '3.3.3', '--js', '--js-module-kind', 'es', ...fuentes, base + 'scala/PuenteJS.scala', '-o', base + 'generado/interprete.js', '--force'], { cwd: root, stdio: 'inherit' });
if (r.error) throw r.error;
process.exitCode = r.status ?? 1;
const destino = process.argv[2];
if (r.status === 0 && destino) for (const d of ['index.html', 'estilos', 'fuentes', 'modelos', 'src', 'vendor', 'generado']) cpSync(root + base + d, root + destino + '/' + d, { recursive: true });
