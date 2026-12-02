import fs from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { createHash } from 'node:crypto';
import { openBrowser, root } from './browser.mjs';
import { works } from './catalog.mjs';

const args = process.argv.slice(2);
const mode = args.shift();
if (!['trial','final','check'].includes(mode)) throw new Error('Use trial, final or check.');
const takeOption = (name, fallback) => {
  const i=args.indexOf(name);
  if(i<0)return fallback;
  const value=Number(args[i+1]);
  args.splice(i,2);
  if(!Number.isInteger(value)||value<1)throw new Error(`Invalid ${name}`);
  return value;
};
const fps=takeOption('--fps',mode==='trial'?12:24), workers=takeOption('--jobs',3);
const parts=takeOption('--parts',1);
const titles=(args.length?args:Object.keys(works)).filter(name=>name!=='月渡');
if(titles.some(name=>!works[name])||new Set(titles).size!==titles.length)throw new Error('Invalid painting list');
if(mode==='check'&&parts!==1)throw new Error('The seek check uses one renderer per work');
const queue=titles.flatMap(name=>{
  const count=fps*works[name][2], slices=Math.min(parts,count);
  return Array.from({length:slices},(_,i)=>({name,start:Math.floor(count*i/slices),end:Math.floor(count*(i+1)/slices)}));
});
const browser=await openBrowser();
const digest=buffer=>createHash('sha256').update(buffer).digest('hex');

async function render({name,start,end}) {
  const [nativeWidth,nativeHeight,duration]=works[name];
  const width=mode==='trial' ? Math.round(nativeWidth*.60) : nativeWidth;
  const height=Math.round(nativeHeight*width/nativeWidth);
  const page=await browser.newPage({viewport:{width,height}});
  const errors=[];
  page.on('pageerror',error=>errors.push(error.message));
  const file=pathToFileURL(path.join(root,'动态源码',name,'index.html'));
  file.searchParams.set('render',1);
  file.searchParams.set('w',width);
  try {
    await page.goto(file.href,{timeout:120000});
    if(errors.length)throw new Error(errors.join('\n'));
    if(!await page.evaluate(()=>window.READY===true))throw new Error('Animation is not ready');
    const client=await page.context().newCDPSession(page);
    async function frame(t) {
      if(name==='撤火') {
        await page.evaluate(async t=>{
          await window.render(t);
          await new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)));
        },t);
        const {data}=await client.send('Page.captureScreenshot',{format:'png',fromSurface:true,optimizeForSpeed:true});
        return Buffer.from(data,'base64');
      }
      const data=await page.evaluate(async ({t,width,height})=>{
        await window.render(t);
        const canvas=document.querySelector('canvas');
        if(canvas.width===width&&canvas.height===height)return canvas.toDataURL().split(',')[1];
        const copy=document.createElement('canvas');copy.width=width;copy.height=height;
        const ctx=copy.getContext('2d',{alpha:false});ctx.imageSmoothingQuality='high';
        ctx.drawImage(canvas,0,0,width,height);
        return copy.toDataURL().split(',')[1];
      },{t,width,height});
      return Buffer.from(data,'base64');
    }
    // Prime canvas and SVG drawing backends before recording a sample.
    await frame(0);
    if(mode==='check') {
      const directory=path.join(root,'qa','试镜帧',name);
      await fs.mkdir(directory,{recursive:true});
      const stillTimes=[0,.16,.35,.52,.74,.88];
      const samples=[];
      for(const fraction of stillTimes){
        const img=await frame(duration*fraction);
        await fs.writeFile(path.join(directory,`${Math.round(fraction*100)}.png`),img);
        samples.push(img);
      }
      const endpoint=await frame(duration), repeated=await frame(duration*.35);
      async function compare(original, comparison) {
        if(original.equals(comparison))return {exact:true,peak:0,channels:0};
        // Chrome can round the SVG compositor's paint in the last bit.
        const delta=await page.evaluate(async ([a,b])=>{
          async function decode(encoded){
            const im=new Image();im.src='data:image/png;base64,'+encoded;await im.decode();
            const c=document.createElement('canvas');c.width=im.width;c.height=im.height;
            const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(im,0,0);
            return ctx.getImageData(0,0,c.width,c.height).data;
          }
          const x=await decode(a),y=await decode(b);
          let peak=0,channels=0;
          for(let i=0;i<x.length;i++){
            const diff=Math.abs(x[i]-y[i]);peak=Math.max(peak,diff);if(diff)channels++;
          }
          return {exact:channels===0,peak,channels};
        },[original.toString('base64'),comparison.toString('base64')]);
        return delta;
      }
      const seam=await compare(samples[0],endpoint),seek=await compare(samples[2],repeated);
      const accepted=delta=>delta.exact||(name==='撤火'&&delta.peak<=1&&delta.channels<=100);
      const distinct=new Set(samples.map(digest)).size;
      const report={name,width,height,distinct,seam,seek};
      await fs.writeFile(path.join(directory,'稳定性.json'),JSON.stringify(report,null,2)+'\n');
      if(!accepted(seam))throw new Error(`Cycle endpoints differ: ${JSON.stringify(seam)}`);
      if(!accepted(seek))throw new Error(`Rendering depends on frame order: ${JSON.stringify(seek)}`);
      if(distinct<3)throw new Error('Fewer than three distinct samples');
      console.log(JSON.stringify(report));
      return;
    }
    const directory=path.join(root,mode==='trial'?'qa/试镜':'交付',name,'PNG');
    await fs.mkdir(directory,{recursive:true});
    const started=Date.now();
    for(let i=start;i<end;i++) {
      const img=await frame(i/fps);
      await fs.writeFile(path.join(directory,`${String(i).padStart(4,'0')}.png`),img);
      if((i+1-start)%(fps*2)===0)console.log(`${name} ${start}–${i+1} (${((Date.now()-started)/1000).toFixed(1)} s)`);
    }
    console.log(`${name} ${start}–${end} complete ${width}×${height} ${fps} fps`);
  } finally { await page.close(); }
}

try {
  const failed=[];
  await Promise.all(Array.from({length:Math.min(workers,queue.length)},async()=>{
    while(queue.length){
      const job=queue.shift();
      try { await render(job); }
      catch(error) { failed.push(job);console.error(`${job.name} ${job.start}–${job.end}: ${error.message}`); }
    }
  }));
  if(failed.length)process.exitCode=1;
} finally {await browser.close();}
