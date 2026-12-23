"""Локальные телефонные кнопки. Python 3, без сторонних пакетов."""
import argparse,json,pathlib,secrets,socket,threading,time,webbrowser,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer

ROOT=pathlib.Path(__file__).resolve().parent
HOST_KEY=secrets.token_urlsafe(24)
LOCK=threading.Lock()
PUBLIC={'phase':'lobby','players':[],'revision':0}
EVENTS=[]
SEQ=0
BUZZ_LOCK=None
URLS=[]

class QuizServer(ThreadingHTTPServer):
 allow_reuse_address=False
 def server_bind(self):
  if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):
   self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
  super().server_bind()

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send_json(self,data,status=200):
  body=json.dumps(data,ensure_ascii=False).encode('utf-8')
  self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def authorised(self):return secrets.compare_digest(self.headers.get('X-Host-Key',''),HOST_KEY)
 def do_GET(self):
  parsed=urllib.parse.urlparse(self.path);path=parsed.path
  if path=='/api/meta':return self.send_json({'familyQuiz':True,'urls':URLS})
  if path=='/api/state':
   with LOCK:data=dict(PUBLIC)
   return self.send_json(data)
  if path=='/api/events':
   if not self.authorised():return self.send_json({'error':'Нет доступа к управлению'},403)
   try:after=int(urllib.parse.parse_qs(parsed.query).get('after',['0'])[0])
   except ValueError:after=0
   with LOCK:data=[e for e in EVENTS if e['seq']>after]
   return self.send_json({'events':data})
  # Сервер раздаёт только один игровой файл, без доступа к другим папкам.
  if path in ['/','/phone','/Свой круг.html',urllib.parse.quote('/Свой круг.html')]:
   token=urllib.parse.parse_qs(parsed.query).get('host',[''])[0]
   host_view=path!='/phone' and secrets.compare_digest(token,HOST_KEY)
   body=(ROOT/('Свой круг.html' if host_view else 'Кнопка.html')).read_bytes();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
  if path=='/favicon.ico':self.send_response(204);self.end_headers();return
  self.send_json({'error':'Страница не найдена'},404)
 def do_POST(self):
  global PUBLIC,SEQ,BUZZ_LOCK
  path=urllib.parse.urlparse(self.path).path
  try:
   length=int(self.headers.get('Content-Length','0'))
   if length<1 or length>20000:return self.send_json({'error':'Некорректный запрос'},400)
   data=json.loads(self.rfile.read(length))
  except (ValueError,json.JSONDecodeError):return self.send_json({'error':'Некорректные данные'},400)
  if path=='/api/host_state':
   if not self.authorised():return self.send_json({'error':'Нет доступа к управлению'},403)
   if not isinstance(data,dict) or not isinstance(data.get('players'),list):return self.send_json({'error':'Некорректное состояние'},400)
   # Ответов в этом объекте нет: их не присылает игровой клиент.
   allowed={'phase','players','revision','qid','paused','mode','turnPlayer','locked','forced','respondent','chooser','label','value','artistRequired','kind','finalEligible','betsDone','answersDone','maxBets'}
   with LOCK:
    new={k:v for k,v in data.items() if k in allowed}
    if (new.get('qid'),new.get('revision'),new.get('phase'))!=(PUBLIC.get('qid'),PUBLIC.get('revision'),PUBLIC.get('phase')):BUZZ_LOCK=None
    PUBLIC=new
   return self.send_json({'ok':True})
  if path!='/api/action':return self.send_json({'error':'Неизвестное действие'},404)
  with LOCK:
   ids=[p['id'] for p in PUBLIC.get('players',[])]
   pid=data.get('player');kind=data.get('type');phase=PUBLIC.get('phase')
   if pid not in ids:return self.send_json({'error':'Выберите игрока'},400)
   if kind=='buzz':
    if PUBLIC.get('mode')=='turn':return self.send_json({'error':'Режим по очереди: выбирайте отвечающего на телевизоре'},409)
    if phase!='question' or PUBLIC.get('paused'):return self.send_json({'error':'Кнопка сейчас закрыта'},409)
    if data.get('qid')!=PUBLIC.get('qid') or data.get('revision')!=PUBLIC.get('revision'):return self.send_json({'error':'Этот вопрос уже изменился'},409)
    if pid in PUBLIC.get('locked',[]) or PUBLIC.get('forced') and PUBLIC['forced']!=pid:return self.send_json({'error':'На этот вопрос сейчас отвечают другие'},409)
    if BUZZ_LOCK is not None:return self.send_json({'error':'Другой игрок нажал раньше'},409)
    BUZZ_LOCK=pid
   elif kind=='answer':
    if phase!='buzz' or PUBLIC.get('respondent')!=pid or data.get('qid')!=PUBLIC.get('qid'):return self.send_json({'error':'Сейчас отвечает другой игрок'},409)
   elif kind=='bet':
    if phase!='finalBet' or pid not in PUBLIC.get('finalEligible',[]) or pid in PUBLIC.get('betsDone',[]):return self.send_json({'error':'Ставка уже принята или пока не открыта'},409)
    try:value=int(data.get('value'))
    except (ValueError,TypeError):return self.send_json({'error':'Нужна целая ставка'},400)
    if value<0 or value>PUBLIC.get('maxBets',{}).get(pid,0):return self.send_json({'error':'Ставка превышает доступный счёт'},400)
   elif kind=='finalAnswer':
    if phase!='finalQuestion' or pid not in PUBLIC.get('finalEligible',[]) or pid in PUBLIC.get('answersDone',[]):return self.send_json({'error':'Ответ уже закрыт или ещё не открыт'},409)
   else:return self.send_json({'error':'Неизвестное действие'},400)
   SEQ+=1
   event={k:str(v)[:200] if k in {'text','artist'} else v for k,v in data.items() if k in {'type','player','qid','revision','text','artist','value'}}
   event['seq']=SEQ;EVENTS.append(event)
   if len(EVENTS)>1000:del EVENTS[:500]
  self.send_json({'ok':True})

def addresses(port):
 found=set()
 try:
  for result in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
   ip=result[4][0]
   if not ip.startswith(('127.','169.254.')):found.add(ip)
 except OSError:pass
 return [f'http://{ip}:{port}' for ip in sorted(found,key=lambda ip:(0 if ip.startswith('192.168.') else 1 if ip.startswith('10.') else 2,ip))] or [f'http://127.0.0.1:{port}']

if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('--port',type=int,default=8766);parser.add_argument('--bind',default='0.0.0.0');parser.add_argument('--no-browser',action='store_true');args=parser.parse_args()
 URLS=addresses(args.port)
 try:server=QuizServer((args.bind,args.port),Handler)
 except OSError as e:
  print('Не удалось запустить сервер:',e)
  print('Возможно, игра уже запущена. Закройте предыдущее окно запуска или выберите другой порт.')
  raise SystemExit(1)
 local=f'http://127.0.0.1:{args.port}/?host={HOST_KEY}'
 print('\nСВОЙ КРУГ — семейная игра\n')
 print('Телевизор / компьютер:',local)
 print('\nАдреса для телефонов:')
 for url in URLS:print(' ',url+'/phone')
 print('\nВсе устройства должны быть в одной домашней Wi-Fi-сети.')
 print('Оставьте это окно открытым. Для остановки нажмите Ctrl+C.\n')
 if not args.no_browser:webbrowser.open(local)
 try:server.serve_forever()
 except KeyboardInterrupt:print('\nИгра остановлена.')
 finally:server.server_close()
