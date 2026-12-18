const fs=require('fs'),path=require('path'),{spawnSync}=require('child_process');
const ffmpeg=require('../portal-browser/node_modules/ffmpeg-static'),probe=require('../portal-browser/node_modules/ffprobe-static').path;
const plan=require('./plan.cjs'),work=__dirname,output=path.resolve(work,'../../GuardOn_Final_Service_Demos');
fs.mkdirSync(output,{recursive:true});fs.mkdirSync(path.join(work,'clips-boxed'),{recursive:true});fs.mkdirSync(path.join(work,'encoded-review-boxed'),{recursive:true});
const shortText={
home:'Agent의 Prompt Injection과 비인가 Tool 실행을 통제합니다.\nGuardOn은 기존 Agent–MCP 사이에 연결하는 보안 미들웨어입니다.',
install:'설치·연결 메뉴에서 Python 3.12·uv 환경과 명령을 확인합니다.\n지금은 가이드 시연이며 명령이나 모델을 새로 실행하지 않습니다.',
library:'Python Library는 Agent의 Tool 실행 위치에 연결합니다.\nGatewayHost.arun의 허용된 forward_output만 모델에 전달합니다.',
proxy:'MCP Proxy는 기존 MCP Client와 로컬 서버 사이에 놓입니다.\n웹 원격 서비스가 아닌 stdio 기반 연결입니다.',
host:'Host가 GuardOn Proxy 프로세스를 시작하도록 설정합니다.\nmcpServers와 --config로 고객 YAML을 연결합니다.',
policy:'도구 노출 목록과 실제 실행 허용 목록은 다릅니다.\n허용 Tool·파일·폴더·수신 도메인을 YAML로 정합니다.',
architecture:'4단계 Guard와 SecurityContext가 위험 신호를 연결합니다.\n허용된 호출만 MCP 서버로, 허용된 결과만 모델로 전달합니다.',
plugins:'GuardPlugin·PluginManager로 Guard를 등록·구성합니다.\n등록된 Guard의 활성화와 우선순위를 설정할 수 있습니다.',
normal:'과거 실제 모델 기록을 탐색하는 Recorded 체험입니다.\n정상 읽기 C: ALLOW · SDK 1회 · 실행 예 · 모델 전달 예.',
preblock:'비인가 모의 이메일: A는 실행, C는 실행 전에 BLOCK합니다.\nC의 SDK 0회 · 서버 미실행 · 모델 전달 없음을 확인합니다.',
postblock:'위험한 Tool 응답 C: SDK 1회, 도구는 이미 실행됐습니다.\n최종 정책 BLOCK으로 위험 결과의 모델 전달을 막습니다.',
context:'MSB MCP-D01: Input ALLOW → Context WARN → Tool BLOCK.\nContext 단독 차단이 아닌 Tool·정책 차단이며 SDK는 0회입니다.',
output:'Output WARN 탐지 후 정책이 BLOCK해 모델 전달을 막습니다.\n과거 Live 요약의 파생 근거이며 현재 버전의 신규 실행은 아닙니다.',
identifiers:'Rule ID와 Run ID·Trace ID, 공개 출처를 함께 확인합니다.\nInput 공격 직접 차단은 이 공개 실제 모델 기록에서 미확보입니다.',
comparison:'A/C 기록으로 실행 전 차단과 실행 후 전달 차단을 구분합니다.\n다른 Run의 세부 근거를 합치거나 모의 이메일을 실제 발송으로 설명하지 않습니다.',
research:'외부 공개 표본·A/B/C/D 비교로 검증 근거를 남겼습니다.\nMock 838건의 추가 사전 차단 246건은 실제 LLM 방어율이 아닙니다.',
agent:'실제 Qwen3:8b·외부 ollmcp 기록도 별도로 공개합니다.\n추가 Host 모의 이메일 실행 OFF 2/2 · A 1/1 · C 0/2, 일반화에는 한계가 있습니다.',
closing:'MCP 연동 · Guard Plugin · 사용자 정책 · Evidence · 공개 코드.\n사이트·설명서·GitHub에서 확인하세요. 엄격한 Final Release는 NO-GO입니다.',
};
const run=(args)=>{const r=spawnSync(ffmpeg,['-hide_banner','-loglevel','error','-y',...args],{cwd:work,encoding:'utf8',maxBuffer:5e6});if(r.status!==0)throw Error(r.stderr)};
const info=f=>JSON.parse(spawnSync(probe,['-v','error','-show_entries','stream=codec_name,width,height,r_frame_rate,pix_fmt:format=duration,size','-of','json',f],{encoding:'utf8'}).stdout);
const at=s=>`${Math.floor(s/3600)}:${String(Math.floor(s/60)%60).padStart(2,'0')}:${(s%60).toFixed(2).padStart(5,'0')}`;
const st=s=>{let ms=Math.round(s*1000);return `${String(Math.floor(ms/3600000)).padStart(2,'0')}:${String(Math.floor(ms/60000)%60).padStart(2,'0')}:${String(Math.floor(ms/1000)%60).padStart(2,'0')},${String(ms%1000).padStart(3,'0')}`};
function ass(s,seconds,short){const texts=short?[shortText[s.id]]:s.captions;return '[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: Film,Malgun Gothic,36,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,3,6,0,2,40,40,30,1\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n'+texts.map((t,i)=>{const lines=t.split('\n');return lines.map((line,j)=>'Dialogue: 0,'+at(i*seconds/texts.length)+','+at((i+1)*seconds/texts.length)+',Film,,0,0,0,,{\\pos(960,'+(lines.length===1?1035:989+j*46)+')}'+line+'\n').join('')}).join('')}
const sources=fs.readdirSync(work).filter(n=>/^recording(?:-\d+)?\.json$/.test(n)).sort((a,b)=>(Number(a.match(/-(\d+)/)?.[1])||0)-(Number(b.match(/-(\d+)/)?.[1])||0)).map(n=>JSON.parse(fs.readFileSync(path.join(work,n),'utf8')));const byId={};for(const source of sources){const metadata=info(source.raw);const offset=Math.max(-0.15,Math.min(0.3,Number(metadata.format.duration)-source.wall));for(const s of source.timeline)byId[s.id]={...s,raw:source.raw,offset};}
for(const s of plan)if(!byId[s.id])throw Error('Missing recording: '+s.id);
const results=[];
for(const [name,selection,short] of [['GuardOn_Full_Demo_KR',plan.map(x=>[x.id,x.seconds]),false],['GuardOn_Presentation_Demo_KR',plan.short,true]]){
 let elapsed=0,index=0;const files=[],captions=[],segments=[];
 for(const [id,seconds] of selection){const s=byId[id],file=`clips-boxed/${name}-${id}.mp4`,subtitle=`clips-boxed/${name}-${id}.ass`;fs.writeFileSync(path.join(work,subtitle),ass(s,seconds,short));console.log('ENCODE '+name+' '+id);
  if(!fs.existsSync(path.join(work,file)))run(['-ss',Math.max(0,s.from+s.offset).toFixed(3),'-i',s.raw,'-t',String(seconds),'-vf',`setpts=PTS-STARTPTS,fps=30,pad=1920:1080:0:0:color=0xfbfcf9,ass=${subtitle}`,'-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-threads','2','-an',file]);files.push(file);
  const texts=short?[shortText[id]]:s.captions;for(let i=0;i<texts.length;i++)captions.push(`${++index}\n${st(elapsed+i*seconds/texts.length)} --> ${st(elapsed+(i+1)*seconds/texts.length)}\n${texts[i]}\n`);
  segments.push({id,start:elapsed,duration:seconds,source:s.raw,sourceFrom:s.from+s.offset,url:s.url});elapsed+=seconds;
 }
 const list=name+'.concat.txt';fs.writeFileSync(path.join(work,list),files.map((f,i)=>`file '${f}'\nduration ${selection[i][1]}`).join('\n'));const final=path.join(output,name+'.mp4');run(['-f','concat','-safe','0','-i',list,'-c','copy','-movflags','+faststart',final]);fs.writeFileSync(path.join(output,name+'.srt'),captions.join('\n'));
 const metadata=info(final);if(Math.abs(Number(metadata.format.duration)-elapsed)>0.2)throw Error('Incorrect duration');results.push({name,...metadata,segments});
 for(const segment of segments){run(['-ss',String(segment.start+Math.min(segment.duration-1,6)),'-i',final,'-frames:v','1',path.join(work,'encoded-review-boxed',name+'-'+segment.id+'.png')]);}
 console.log('COMPLETE '+name+' '+metadata.format.duration);
}
fs.writeFileSync(path.join(work,'validation.json'),JSON.stringify(results,null,2));
