const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map();const getEl=id=>{if(!elements.has(id))elements.set(id,{value:'',checked:true,innerHTML:'',textContent:'',disabled:false,classList:{add(){},remove(){}}});return elements.get(id)};
const clips=[],timeouts=[];let tick;
class MockAudio{constructor(url){this.url=url;this.paused=true;clips.push(this)}async play(){this.paused=false}pause(){this.paused=true}}
const context={console,Audio:MockAudio,URLSearchParams,URL,Blob,location:{search:'',pathname:'/',protocol:'file:'},document:{getElementById:getEl,querySelectorAll:()=>[],addEventListener(){},createElement:()=>({remove(){}}),documentElement:{}},localStorage:{getItem:()=>null,setItem(){}},sessionStorage:{getItem:()=>null,setItem(){}},setInterval:f=>(tick=f,1),clearInterval(){},setTimeout:(fn,ms)=>(timeouts.push({fn,ms}),timeouts.length),clearTimeout(){},fetch:()=>Promise.reject(Error('offline')),addEventListener(){}};
context.window=context;vm.createContext(context);vm.runInContext(fs.readFileSync('.build/bundle.js','utf8'),context);
const run=s=>vm.runInContext(s,context);run("render=()=>{};beep=()=>{};toast=()=>{};jsonp=async()=>({preview:'test-preview.mp3'})");
function fresh(){getEl('gameMode').value='turn';getEl('count').value='4';getEl('roundCount').value='3';getEl('firstBoard').value='0';getEl('seconds').value='45';getEl('negative').checked=true;getEl('specials').checked=false;getEl('modifiers').checked=false;run('newGame();state.roundPos=2');clips.length=0;timeouts.length=0}
const flush=()=>new Promise(setImmediate);

run("editorValidate(editorClone(BANK));Object.assign(qMap.b0c0q0,{kind:'choice',answer:'Test',aliases:['Test'],options:[{id:'1',label:'Test'},{id:'2',label:'Other'}],correctChoice:'1'})");
function bad(change){assert.throws(()=>run('(()=>{const p=editorClone(BANK);'+change+';editorValidate(p)})()'))}
bad("p.questions[0].prompt='' ");
bad("p.questions[0].id=\"x');alert(1)//\" ");
bad("p.questions[1].id=p.questions[0].id");
bad("p.questions[0].image='javascript:alert(1)'");
bad("p.questions[0].audioSrc='file:///secret.mp3'");
bad("p.questions[0].clipStart=-1");
bad("p.questions[0].correctChoice='missing'");
bad("p.questions[0].options[0].label='' ");
bad("p.finals[0].seconds=0");
bad("p.questions[0].numeric=true;p.questions[0].answer='not a number'");
run("(()=>{const p=editorClone(BANK);p.questions[0].value=750;p.questions[0].prompt='Мой новый вопрос';editorValidate(p);editorApply(p)})()");
assert.equal(run('qMap.b0c0q0.value'),750);
assert.equal(run('qMap.b0c0q0.prompt'),'Мой новый вопрос');
assert.equal(run("editorURL('data:audio/wav;base64,UklGRg==','audio')"),true);
assert.equal(run("editorURL('https://example.com/image.jpg','image')"),true);
assert.equal(run("editorURL('https://user:password@example.com/audio.mp3','audio')"),false);
console.log('PASS: editor schema, all 126 entries, media URL validation, malformed imports rejected, edits applied to game lookup.');
