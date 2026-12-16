const {spawnSync}=require("node:child_process")
const fs=require("node:fs")
const out='../out/'
const ue=out
const bl=out+'frames/'
const test=process.argv.includes("test")
const mode="trio"
const phone=true
const slug='Any-Water-Matched'
const movie=out+slug+(test?'-test':'')+'.mp4'
function run(bin,args){
 let result=spawnSync(bin,args,{stdio:'inherit'})
 if (result.status!==0) throw new Error('Failed '+result.status)
}
const smooth=(start,dur)=>"(.5-.5*cos(PI*clip((t-"+start+")/"+dur+",0,1)))"
// All three panels use precisely the same framing. Keep the dawn opening at camera right.
const pos='335'
let transform=phone?"crop=1448:858:'"+pos+"':0,scale=1080:640:flags=lanczos:out_color_matrix=bt709":"scale=2048:858:flags=lanczos:out_color_matrix=bt709"
const n=test?98:480
let inputs=['-y','-v','error']
function seq(path,begin=0){inputs.push('-framerate','24','-start_number',String(begin),'-i',path)}
seq(ue+'final_frames/%04d.png')
seq(bl+'%04d.png',1)
seq('../out/locked/%04d.jpg')
seq(mode+'/%03d.png')
inputs.push('-framerate','24','-loop','1','-i',mode+'-labels.png','-i','../out/Sound.wav')
const filters=[
 '[0:v]'+transform+',setsar=1,format=yuv420p[u]',
 '[1:v]'+transform+',setsar=1,format=yuv420p[b]',
 '[2:v]crop=1448:858:335:0,scale=1080:640:flags=lanczos:in_range=full:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p[web]',
 '[u][b][web]vstack=inputs=3:shortest=1[sea]',
 '[3:v]format=yuva420p[letters]',
 '[4:v]format=rgba,fade=t=in:st=2.99:d=0.52:alpha=1,format=yuva420p[logos]',
 '[sea][letters]overlay=x=0:y=(H-h)/2:eof_action=pass:repeatlast=0[titled]',
 '[titled][logos]overlay=0:0:shortest=1,format=yuv420p[result]'
].join(';')
run('ffmpeg',[...inputs,'-filter_complex',filters,'-map','[result]','-map','5:a','-frames:v',String(n),'-t',String(n/24),'-c:v','libx264','-crf',test?'19':'16','-preset','fast','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','256k','-movflags','+faststart','-metadata','title=Any Water • Drift | Unreal Engine, Blender and Three.js',movie])
run('ffprobe',['-v','error','-show_entries','stream=width,height,duration,nb_frames,codec_name,channels,avg_frame_rate',movie])
run('ffmpeg',['-v','error','-xerror','-i',movie,'-f','null','-'])
