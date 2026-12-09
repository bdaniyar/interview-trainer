import { cpSync, existsSync, mkdirSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const packageRoot = fileURLToPath(new URL('../node_modules/monaco-editor/', import.meta.url));
const source = join(packageRoot, 'min', 'vs');
if (!existsSync(join(source, 'loader.js'))) throw new Error('Monaco AMD assets are missing');
const destination = fileURLToPath(new URL('../public/monaco/', import.meta.url));
mkdirSync(destination, { recursive: true });
cpSync(source, join(destination, 'vs'), { recursive: true });
cpSync(join(packageRoot, 'LICENSE'), join(destination, 'LICENSE'));
