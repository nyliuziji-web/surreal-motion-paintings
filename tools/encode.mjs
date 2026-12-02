import { spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import path from 'node:path';
import { root } from './browser.mjs';
import { works } from './catalog.mjs';

const [mode='final',...requested]=process.argv.slice(2);
if(!['trial','final'].includes(mode))throw new Error('Use trial or final');
const fps=mode==='trial'?12:24;
const titles=requested.length?requested:Object.keys(works);
const base=path.join(root,mode==='trial'?'qa/试镜':'交付');

function run(program,args) {
  return new Promise((resolve,reject)=>{
    const command=spawn(program,args,{windowsHide:true,stdio:['ignore','pipe','pipe']});
    let out='',errors='';
    command.stdout.on('data',x=>{out+=x;});command.stderr.on('data',x=>{errors+=x;});
    command.on('error',reject);
    command.on('close',code=>code===0?resolve(out):reject(new Error(`${program} ${code}\n${errors}`)));
  });
}

const colors=['-pix_fmt','yuv420p','-colorspace','bt709','-color_trc','iec61966-2-1','-color_primaries','bt709','-color_range','tv'];
const scale='scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1';
const previewScale="scale='min(1080,iw)':-2:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1";

async function encode(directory,frames,name,preview=false) {
  const file=path.join(directory,name);
  const partial=path.join(directory,`${name.slice(0,-4)}.partial.mp4`);
  try {
    await run('ffmpeg',['-v','error','-xerror','-y','-framerate',String(fps),'-start_number','0','-i',path.join(directory,'PNG','%04d.png'),
      '-frames:v',String(frames),'-an','-vf',preview?previewScale:scale,'-c:v','libx264','-preset','medium','-crf',preview?'19':'15','-threads','4',...colors,'-movflags','+faststart',partial]);
    const info=JSON.parse(await run('ffprobe',['-v','error','-count_frames','-show_streams','-of','json',partial]));
    if(info.streams.length!==1||info.streams[0].codec_type!=='video'||Number(info.streams[0].nb_read_frames)!==frames||info.streams[0].r_frame_rate!==`${fps}/1`)throw new Error(`Unexpected stream properties in ${file}`);
    await run('ffmpeg',['-v','error','-xerror','-i',partial,'-map','0:v','-map','0:a?','-f','null','-']);
    await fs.rename(partial,file);
    const v=info.streams[0];
    return {name,width:v.width,height:v.height,fps,frames,seconds:Number(v.duration),audio:0,codec:v.codec_name,bytes:(await fs.stat(file)).size};
  } finally { await fs.rm(partial,{force:true}); }
}

const records={};
for(const title of titles) {
  if(!works[title])throw new Error(`Unknown painting ${title}`);
  const frames=works[title][2]*fps,directory=path.join(base,title);
  const files=(await fs.readdir(path.join(directory,'PNG'))).filter(x=>x.endsWith('.png')).sort();
  if(files.length!==frames||files.some((name,i)=>name!==`${String(i).padStart(4,'0')}.png`))throw new Error(`${title}: incomplete frame sequence (${files.length}/${frames})`);
  const video=await encode(directory,frames,mode==='trial'?'原速试镜.mp4':`${title}.mp4`);
  const preview=mode==='final'?await encode(directory,frames,'循环预览.mp4',true):null;
  records[title]={video,preview};
  console.log(`${title} ${video.width}×${video.height} ${video.frames} frames ${video.seconds} s verified`);
}

const manifest=path.join(base,'视频规格.json');
const previous=await fs.readFile(manifest,'utf8').then(JSON.parse,error=>{
  if(error.code==='ENOENT')return {};
  throw error;
});
await fs.writeFile(manifest,JSON.stringify({...previous,...records},null,2)+'\n');
