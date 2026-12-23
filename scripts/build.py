import json,pathlib,urllib.request,base64,concurrent.futures,shutil,html
ROOT=pathlib.Path(__file__).resolve().parents[1]
W=ROOT/'.build';W.mkdir(exist_ok=True)
D=json.loads((ROOT/'data/questions.json').read_text(encoding='utf-8'));A=W/'assets';A.mkdir(exist_ok=True)
urls=list(dict.fromkeys(q['image'] for q in D['questions'] if q.get('image')))
def load(row):
 i,u=row
 if u.startswith('data:'):return u,u
 local=ROOT/u
 if not u.startswith(('https://','http://')):
  if not local.resolve().is_relative_to(ROOT.resolve()):raise ValueError('Asset outside project')
  import mimetypes
  return u,'data:'+mimetypes.guess_type(str(local))[0]+';base64,'+base64.b64encode(local.read_bytes()).decode()
 p=A/(str(i)+'.json');f=A/(str(i)+'.bin')
 if p.exists() and f.exists() and json.loads(p.read_text())['url']==u:m=json.loads(p.read_text())['mime'];b=f.read_bytes()
 else:
  req=urllib.request.Request(u,headers={'User-Agent':'FamilyQuiz/3.0 (personal educational game)'})
  with urllib.request.urlopen(req,timeout=30) as r:b=r.read();m=r.headers.get_content_type()
  f.write_bytes(b);p.write_text(json.dumps(dict(url=u,mime=m)))
 return u,'data:'+m+';base64,'+base64.b64encode(b).decode()
for q in D['questions']:
 if q.get('audioSrc') and not q['audioSrc'].startswith(('data:','https://','http://')):q['audioSrc']=load((-1,q['audioSrc']))[1]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:images=dict(ex.map(load,enumerate(urls)))
for q in D['questions']:
 if q.get('image'):
  if not q['image'].startswith('data:'):q['imageOriginal']=q['image']
  q['image']=images[q['image']]
 if q['kind']=='order' and [x['id'] for x in q['items']]==q['correctOrder']:q['items']=q['items'][1:]+q['items'][:1]
(W/'bank_embedded.json').write_text(json.dumps(D,ensure_ascii=False),encoding='utf-8')
out=ROOT/'dist';out.mkdir(exist_ok=True)
raw=(ROOT/'src/app.js').read_text(encoding='utf-8');raw=raw.replace("document.addEventListener('keydown'",(ROOT/'src/editor.js').read_text(encoding='utf-8')+"\ndocument.addEventListener('keydown'");js=raw.replace('/*BANK*/',json.dumps(D,ensure_ascii=False).replace('</','<\\/'));css=(ROOT/'src/style.css').read_text(encoding='utf-8')
def page(title,code):return '<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+title+'</title><style>'+css+'</style></head><body><main class="app" id="app"></main><div id="overlay"></div><div id="toast" aria-live="polite"></div><script id="game-script">'+code+'</script></body></html>'
(out/'Свой круг.html').write_text(page('Свой круг — Новогодняя версия',js),encoding='utf-8');(W/'bundle.js').write_text(js,encoding='utf-8')
phone="'use strict';\nconst $=id=>document.getElementById(id),esc=x=>String(x??'').replace(/[&<>\"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',\"'\":'&#39;'}[c]));\nlet phonePlayer='',phoneState=null,phoneBusy=false;\n"
phone+=raw[raw.index('function beep('):raw.index('function jsonp(')]
phone+=raw[raw.index('function toast('):raw.index('function showFullImage(')]
phone+=raw[raw.index('async function phoneAction('):raw.index('// Редактор хранит пакет')]
phone+="\nphonePlayer=sessionStorage.getItem('quiz-player')||'';phonePoll();setInterval(phonePoll,300);\n"
(out/'Кнопка.html').write_text(page('Свой круг — кнопка игрока',phone),encoding='utf-8');(W/'phone.js').write_text(phone,encoding='utf-8')
for name in ['Сервер.py','Запустить с телефонами.cmd','Начните здесь.txt']:shutil.copy2(ROOT/'runtime'/name,out/name)

# Отдельный документ ведущего: полный банк и допустимые формулировки.
intro='СВОЙ КРУГ — НОВОГОДНИЙ ПАКЕТ. ТОЛЬКО ДЛЯ ВЕДУЩЕГО\nСрез музыкальной подборки: 21.12.2026.\n120 вопросов, 3 раунда, 6 сложных финальных тем.\nВ игре подсказок нет. Ведущий может пользоваться пояснениями ниже самостоятельно.\nВсе три раунда основаны на вопросах пользователя. Школьные варианты и баллы сохранены; кино перенесено из документа, музыка — из сообщения. Спорные музыкальные формулировки уточнены, пояснения приведены у соответствующих вопросов.\nВ 8 заданиях на узнавание звук доступен до ответа, длина 15/12/10/7/5 секунд. В 25 вопросах музыка перенесена на экран ответа, до 30 секунд. Готовые демофрагменты не всегда содержат именно припев; можно выбрать свой файл.\nПри спорной формулировке ведущий принимает решение и корректирует счёт.\n\n'
text=[intro];sections=[]
def render_question(q,tag):
 answer=q['answer']+(' — '+q['artist'] if q.get('artist') else '')
 prompt=q['prompt']
 if q['kind']=='choice':prompt+='\nВарианты: '+' / '.join(x['label'] for x in q['options'])
 if q['kind']=='order':prompt+='\nКарточки: '+' / '.join(x['label'] for x in q['items'])
 variants=list(dict.fromkeys(q.get('aliases',[])))
 body=[tag,prompt,'ОТВЕТ: '+answer]
 if q.get('artistAliases'):body.append('Допустимые записи исполнителя: '+'; '.join(dict.fromkeys(q['artistAliases'])))
 if len(variants)>1:body.append('Варианты ответа: '+'; '.join(variants))
 if q.get('track'):body.append(f"Музыка: {'после ответа, до 30 сек.' if q.get('audioTiming')=='answer' else 'до ответа, '+str(q['clipSeconds'])+' сек.'} Запись: {q['recordingArtist']} — {q['recordingTitle']}")
 if q.get('imageOriginal'):body.append('Изображение: '+q['imageOriginal'])
 if q.get('year'):body.append('Год производства связанного фильма: '+str(q['year']))
 if q.get('explain'):body.append('Пояснение: '+q['explain'])
 if q.get('origin'):body.append('Материал: '+q['origin'])
 if q.get('difficulty'):body.append('Почему такая цена: '+q['difficulty'])
 body.extend('Источник: '+x['label']+' — '+x['url'] for x in q['sources'])
 text.append('\n'.join(body)+'\n\n')
 e=html.escape;details=''
 if q.get('origin'):details+='<p>'+e(q['origin'])+'</p>'
 if q.get('image'):details+=f'<img class="portrait" src="{q["image"]}" alt="Фото к вопросу">'
 if q.get('explain'):details+='<p><b>Пояснение:</b> '+e(q['explain'])+'</p>'
 if q.get('difficulty'):details+='<p class="muted"><b>Стоимость:</b> '+e(q['difficulty'])+'</p>'
 if len(variants)>1:details+='<p><b>Допустимо:</b> '+e('; '.join(variants))+'</p>'
 if q.get('artistAliases'):details+='<p><b>Записи исполнителя:</b> '+e('; '.join(dict.fromkeys(q['artistAliases'])))+'</p>'
 if q.get('track'):details+='<p>Музыка: '+('после ответа, до 30 сек.' if q.get('audioTiming')=='answer' else 'до ответа, '+str(q['clipSeconds'])+' сек.')+' '+e(q['recordingArtist']+' — '+q['recordingTitle'])+'</p>'
 if q.get('year'):details+='<p>Год производства: '+str(q['year'])+'</p>'
 links=''.join('<li><a href="'+e(x['url'],quote=True)+'">'+e(x['label'])+'</a></li>' for x in q['sources'])
 return '<article><h3>'+e(tag)+'</h3><p class="prompt">'+e(prompt).replace('\n','<br>')+'</p><p class="answer"><b>Ответ:</b> '+e(answer)+'</p>'+details+'<ul class="sources">'+links+'</ul></article>'
for b,board in enumerate(D['boards']):
 title=f'РАУНД {b+1}. {board["name"]}';text.append(title+'\n'+'='*65+'\n');sections.append('<h1>'+html.escape(title)+'</h1>')
 for c,cat in enumerate(board['categories']):
  text.append('ТЕМА: '+cat+'\n');sections.append('<h2>'+html.escape(cat)+'</h2>')
  for q in D['questions']:
   if q['board']==b and q['category']==c:sections.append(render_question(q,f'{q["id"]} · {q["value"]} баллов · сложность {q["tier"]}/5'))
text.append('ФИНАЛ — СЛОЖНЫЕ ТЕМЫ\n'+'='*65+'\n');sections.append('<h1>Финал — сложные темы</h1>')
for q in D['finals']:
 q=dict(kind='text',**q);sections.append(render_question(q,q['id']+' · '+q['theme']+' · 180 секунд'))
(out/'Ведущему — вопросы и ответы.txt').write_text('\n'.join(text),encoding='utf-8-sig')
guide='<!doctype html><html lang="ru"><meta charset="utf-8"><title>Ведущему — вопросы и ответы</title><style>body{font:17px/1.5 Segoe UI,Arial;margin:35px auto;max-width:1000px;padding:0 25px;color:#142034}h1{margin-top:45px;padding-top:20px;border-top:3px solid #142034}h2{background:#e8eef6;padding:10px 15px}article{padding:10px 0 25px;border-bottom:1px solid #ccd4df;break-inside:avoid}h3{font-size:15px;color:#52637b}.prompt{font-size:20px}.answer{color:#145c28;background:#e8f5e9;padding:12px}.muted{color:#52637b}.sources{font-size:13px}.portrait{height:170px;max-width:250px;object-fit:contain;float:right;margin:0 0 15px 20px}a{color:#245b96}.warning{padding:16px;background:#fff0d6;border:1px solid #e6bf78}button{padding:10px 20px;font-size:17px}@media print{body{font-size:11pt;max-width:none;margin:0;padding:0}button{display:none}h1{break-before:page}.portrait{height:100px}.prompt{font-size:12pt}.sources{font-size:9pt}}</style><body><h1>Только для ведущего</h1><p class="warning">Здесь раскрыты все ответы. Не выводите этот файл на телевизор во время игры.</p><button onclick="print()">Печать / сохранить в PDF</button><p>'+html.escape(intro).replace('\n','<br>')+'</p>'+''.join(sections)+'</body></html>'
(out/'Ведущему — вопросы и ответы.html').write_text(guide,encoding='utf-8')
print('Built:',len(D['questions']),'questions,',len(images),'embedded portraits, guide TXT + HTML')
