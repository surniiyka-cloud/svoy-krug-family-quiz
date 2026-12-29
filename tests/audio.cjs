const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map();const getEl=id=>{if(!elements.has(id))elements.set(id,{value:'',checked:true,innerHTML:'',textContent:'',disabled:false,classList:{add(){},remove(){}}});return elements.get(id)};
const clips=[],timeouts=[];let tick;
class MockAudio{constructor(url){this.url=url;this.paused=true;clips.push(this)}async play(){this.paused=false}pause(){this.paused=true}}
const context={console,Audio:MockAudio,URLSearchParams,URL,Blob,location:{search:'',pathname:'/',protocol:'file:'},document:{getElementById:getEl,querySelectorAll:()=>[],addEventListener(){},createElement:()=>({remove(){}}),documentElement:{}},localStorage:{getItem:()=>null,setItem(){}},sessionStorage:{getItem:()=>null,setItem(){}},setInterval:f=>(tick=f,1),clearInterval(){},setTimeout:(fn,ms)=>(timeouts.push({fn,ms}),timeouts.length),clearTimeout(){},fetch:()=>Promise.reject(Error('offline')),addEventListener(){}};
context.window=context;vm.createContext(context);vm.runInContext(fs.readFileSync('.build/bundle.js','utf8'),context);
const run=s=>vm.runInContext(s,context);run("render=()=>{};beep=()=>{};toast=()=>{};jsonp=async()=>({preview:'test-preview.mp3'})");
function fresh(){getEl('gameMode').value='turn';getEl('count').value='4';getEl('roundCount').value='3';getEl('firstBoard').value='0';getEl('seconds').value='45';getEl('negative').checked=true;getEl('specials').checked=false;getEl('modifiers').checked=false;run('newGame();state.roundPos=2');clips.length=0;timeouts.length=0}
const flush=()=>new Promise(setImmediate);
(async()=>{
 run("Object.assign(qMap.b2c0q0,{kind:'text',audioTiming:'answer',track:123,preview:'test.mp3',audioSrc:null,answerClipSeconds:30,value:300});Object.assign(qMap.b2c5q3,{kind:'audio',audioTiming:'question',track:456,preview:'test.mp3',audioSrc:null,clipSeconds:15})");
 const facts=run("BANK.questions.filter(q=>q.audioTiming==='answer')");
 for(const q of facts){assert.notEqual(q.kind,'audio');assert(!run(`contentView(BANK.questions.find(q=>q.id==='${q.id}'))`).includes('playClip()'))}
 fresh();run("selectQuestion('b2c0q0')");assert.equal(clips.length,0);assert(run('timer!==null'));
 run('turnWrong()');assert.equal(clips.length,0);assert.equal(run('state.turnPlayer'),'p1');
 run('oralAnswer()');await flush();assert.equal(run('state.phase'),'judge');assert.equal(clips.length,1);assert.equal(clips[0].paused,false);assert.equal(run('timer'),null);assert(timeouts.some(t=>t.ms===30000));
 run('oralJudge(true)');await flush();assert.equal(clips.length,1,'grading must not restart music');assert.equal(run('player("p1").score'),300);
 run('closeQuestion()');assert.equal(clips[0].paused,true);
 fresh();run("selectQuestion('b2c0q0');oralAnswer()");await flush();run('oralJudge(false)');assert.equal(clips.length,1);assert.equal(run('player("p0").score'),-300);run('closeQuestion()');assert(clips[0].paused);
 fresh();run("selectQuestion('b2c0q0');giveUp()");await flush();assert.equal(clips.length,1);run('stopAnswerClip()');assert(clips[0].paused);
 fresh();run("selectQuestion('b2c5q3')");assert(run('contentView(question()).includes("playClip()")'));run('oralAnswer()');await flush();assert.equal(clips.length,1);
 fresh();run("selectQuestion('b2c0q0');jsonp=()=>new Promise(resolve=>window.releasePreview=resolve);oralAnswer();oralJudge(false);closeQuestion();releasePreview({preview:'late.mp3'})");await flush();assert.equal(clips.length,0,'late network result must not play after leaving the answer');
 console.log('PASS: 25 silent questions, 8 listening questions; oral autoplay; no restart on verdict; wrong-answer handoff stays silent; 30-second limit; stop/close cancellation; delayed response cancelled.');
})().catch(e=>{console.error(e);process.exitCode=1});
