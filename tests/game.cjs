const fs=require('fs'),vm=require('vm'),assert=require('assert');
const elements=new Map();const getEl=id=>{if(!elements.has(id))elements.set(id,{id,value:'',checked:true,innerHTML:'',textContent:'',disabled:false,classList:{add(){},remove(){},toggle(){}}});return elements.get(id)};
let tick;const store=new Map();
const context={console,URLSearchParams,URL,Blob,location:{search:'',pathname:'/',protocol:'file:'},document:{getElementById:getEl,querySelectorAll:()=>[],addEventListener(){},createElement:()=>({click(){},remove(){}}),documentElement:{}},localStorage:{getItem:k=>store.get(k),setItem:(k,v)=>store.set(k,v)},sessionStorage:{getItem:()=>null,setItem(){},removeItem(){}},setInterval:f=>(tick=f,1),clearInterval(){},setTimeout:()=>1,clearTimeout(){},fetch:()=>Promise.reject(Error('offline')),addEventListener(){}};
context.window=context;vm.createContext(context);vm.runInContext(fs.readFileSync('.build/bundle.js','utf8'),context);
const run=s=>vm.runInContext(s,context);run('render=()=>{};beep=()=>{};modal=()=>{};closeModal=()=>{};toast=()=>{};');
function fresh(specials=false,mode='speed'){getEl('gameMode').value=mode;getEl('count').value='4';getEl('roundCount').value='3';getEl('firstBoard').value='0';getEl('seconds').value='45';getEl('negative').checked=true;getEl('specials').checked=specials;getEl('modifiers').checked=true;for(let i=0;i<4;i++)getEl('pname'+i).value='Игрок '+(i+1);run('newGame()')}
function test(name,fn){fn();console.log('PASS',name)}
const school=run("BANK.questions.filter(q=>q.kind==='choice')");
school.forEach(q=>{assert.equal(q.options.find(o=>o.id===q.correctChoice).label,q.answer);assert(q.value>0)});
for(const mode of ['turn','speed']){
 fresh(false,mode);
 for(let b=0;b<3;b++){
  for(const id of run(`BANK.questions.filter(q=>q.board===${b}).map(q=>q.id)`)){
   run(`selectQuestion('${id}');state.choice=question().correctChoice;state.order=question().correctOrder||state.order;`);
   if(mode==='turn')run('startTurnResponse()');else run("buzz('p0')");
   if(run("state.phase==='buzz'"))run('submitAnswer({text:question().answer,artist:question().artist||""})');
   assert.equal(run('state.phase'),'answer',id+' '+mode);
   run('closeQuestion()');
  }
  run('nextRound()');
 }
 assert.equal(run('state.history.length'),120);
 assert.equal(run('state.phase'),'finish');
 assert(run('finishView().includes("А теперь парная игра")'));
 assert.equal(run('publicState().label'),'А теперь парная игра');
 assert.equal(run('state.players.reduce((sum,p)=>sum+p.score,0)'),run('BANK.questions.reduce((sum,q)=>sum+q.value,0)'));
}
for(const count of [1,2,3]){
 fresh(false,'turn');run(`state.roundIds=Array.from({length:${count}},(_,i)=>i);state.roundPos=${count-1};state.phase='roundEnd';nextRound()`);
 assert.equal(run('state.phase'),'finish');assert(run('finishView().includes("А теперь парная игра")'));
}
fresh(false,'turn');run("state.phase='finalBet';state.players[0].score=123;save();state=readSave()");
assert.equal(run('state.phase'),'finish');assert.equal(run('state.players[0].score'),123);
for(const q of school){
 fresh(false,'turn');run(`state.roundPos=${q.board};selectQuestion('${q.id}');choose('${q.options.find(o=>o.id!==q.correctChoice).id}');startTurnResponse()`);
 assert.equal(run('player("p0").score'),-q.value,q.id);
 assert.equal(run('state.turnPlayer'),'p1');
 assert.equal(run('state.phase'),'question');
 run(`choose('${q.correctChoice}');startTurnResponse()`);
 assert.equal(run('player("p1").score'),q.value);
 assert.equal(run('state.phase'),'answer');
}
console.log('PASS: current choice answers and values match; all 120 questions complete in both modes; every school question penalizes a wrong option and transfers to the next player.');
