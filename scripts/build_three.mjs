/** Bundle a local Three.js scene or self-contained GLB as one offline HTML file. */
import {createRequire} from 'node:module';
import {readFile, writeFile, mkdir} from 'node:fs/promises';
import {basename, dirname, extname, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {parseArgs} from 'node:util';
import {gzipSync} from 'node:zlib';

const assets = fileURLToPath(new URL('../assets/three/', import.meta.url));
const usage = [
  'node build_three.mjs --scene scene.js [--data grid.csv] --output cover.html',
  'node build_three.mjs --model cover.glb [--style display.js] --output viewer.html',
  'Optional: --modules node_modules --title "..." --width 1760 --height 2336',
].join('\n');

function checkModel(buf) {
  if (buf.length < 20 || buf.toString('ascii',0,4) !== 'glTF' ||
      buf.readUInt32LE(4) !== 2 || buf.readUInt32LE(8) !== buf.length ||
      buf.toString('ascii',16,20) !== 'JSON') throw Error('Expected a GLB 2.0 file');
  const json = JSON.parse(buf.toString('utf8',20,20+buf.readUInt32LE(12)));
  if ([...(json.buffers || []), ...(json.images || [])].some(v => v.uri && !v.uri.startsWith('data:')))
    throw Error('Embed all external buffers and textures before creating an offline viewer.');
  for (const ext of json.extensionsRequired || []) {
    if (['KHR_draco_mesh_compression','EXT_meshopt_compression','KHR_texture_basisu'].includes(ext))
      throw Error('This template requires an uncompressed GLB. Missing decoder for ' + ext);
  }
}

async function buildViewer() {
  const options = Object.fromEntries('model scene style data output modules title width height'.split(' ')
    .map(key => [key, {type:'string'}]));
  const {values:arg} = parseArgs({options:{...options,help:{type:'boolean'}}});
  if (arg.help) return console.log(usage);
  if (!!arg.model === !!arg.scene || !arg.output || (arg.data && !arg.scene) || (arg.style && !arg.model))
    throw Error(usage);
  const output = resolve(arg.output);
  if (extname(output).toLowerCase() !== '.html') throw Error('Use an .html output path');
  const sources = [arg.model,arg.scene,arg.style,arg.data].filter(Boolean);
  if (sources.some(s => resolve(s).toLowerCase() === output.toLowerCase())) throw Error('Preserve the input file');
  const width = Number(arg.width ?? 1760), height = Number(arg.height ?? 2336);
  if (![width,height].every(n => Number.isSafeInteger(n) && n>0)) throw Error('Positive integer dimensions required');
  const modules = resolve(arg.modules ?? 'node_modules');
  const {build} = createRequire(import.meta.url)(resolve(modules,'esbuild'));
  const three = resolve(modules,'three');
  const input = arg.model || arg.data;
  const bytes = input ? await readFile(input) : null;
  if (arg.model) checkModel(bytes);
  const mode = arg.model ? 'GLB VIEWER' : arg.data ? 'DATA MODEL' : 'PARAMETRIC MODEL';
  const label = arg.title || basename(arg.model || arg.scene, extname(arg.model || arg.scene));
  const scene = arg.scene || arg.style;
  const packed = await build({
    entryPoints:[resolve(assets,'viewer.js')], nodePaths:[modules], bundle:true,
    minify:true, write:false, format:'iife', legalComments:'inline',
    define:{IS_MODEL:JSON.stringify(!!arg.model), PNG_WIDTH:String(width), PNG_HEIGHT:String(height)},
    plugins:[{name:'cover-input', setup(ctx) {
      ctx.onResolve({filter:/^cover-input$/}, () => scene ? {path:resolve(scene)} :
        {path:'empty', namespace:'empty-scene'});
      ctx.onLoad({filter:/.*/,namespace:'empty-scene'}, () => ({contents:'export {}'}));
      // Keep all addons and custom scenes on the same Three.js version.
      ctx.onResolve({filter:/^three(\/addons\/.*)?$/}, ({path}) => ({
        path:path==='three' ? resolve(three,'build/three.module.js') :
          resolve(three,'examples/jsm',path.slice('three/addons/'.length))
      }));
    }}],
  });
  const escape = text => text.replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;');
  const replacements = {
    '{{title}}':escape(label),'{{mode}}':mode,'{{aspect}}':String(width/height),
    '{{width}}':String(width),'{{height}}':String(height),
    '<!--license-->':'<!--'+await readFile(resolve(three,'LICENSE'),'utf8')+'-->',
    '<!--model-->':bytes ? gzipSync(bytes,{level:3}).toString('base64') : '',
    '<!--program-->':packed.outputFiles[0].text.replace(/<\/script/gi,'<\\/script'),
  };
  const html=(await readFile(resolve(assets,'page.html'),'utf8'))
    .replace(/{{\w+}}|<!--(?:license|model|program)-->/g,k=>replacements[k]);
  await mkdir(dirname(output),{recursive:true});
  await writeFile(output,html);
  console.log(mode,output,Math.ceil(Buffer.byteLength(html)/1024)+' KiB');
}
buildViewer().catch(e=>{console.error(e.message);process.exitCode=1;});
