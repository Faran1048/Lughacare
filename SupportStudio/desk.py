import sqlite3, secrets, hashlib, json, re, os, time
from datetime import datetime,timedelta,timezone
from pathlib import Path
from contextlib import closing
from flask import request,abort
from functools import lru_cache
import threading

root=Path(__file__).parent
shops=json.loads((root/'businesses.json').read_text(encoding='utf8'))
dbpath=os.getenv('LUGHA_DB',str(root/'desk.sqlite'))
admin=os.getenv('LUGHA_ADMIN') or secrets.token_urlsafe(16)
zone=timezone(timedelta(hours=5))
now=lambda:datetime.now(zone)
guard=threading.Lock()
limits={}

def connect():
    db=sqlite3.connect(dbpath,timeout=6)
    db.row_factory=sqlite3.Row
    db.executescript("""
    CREATE TABLE IF NOT EXISTS tickets(
    id TEXT PRIMARY KEY, customer TEXT, shop TEXT, lang TEXT, kind TEXT,
    detail TEXT, state TEXT, reply TEXT, created TEXT);
    CREATE UNIQUE INDEX IF NOT EXISTS slot ON tickets(shop,detail)
    WHERE kind='booking' AND state IN ('requested','confirmed');
    """)
    return db

def norm(t):
    return ' '.join(re.sub(r'[^\w ]',' ',t.casefold().replace('ي','ی').replace('ك','ک').replace('آ','ا')).split())

def detect(t,preferred):
    if preferred in ['en','ur','de']: return preferred
    if re.search('[\u0600-\u06ff]',t):return 'ur'
    tokens=set(norm(t).split())
    if tokens & set('aap ap kya kitna kitni kitne kab khula khulte chahiye mujhe hai hain haan kahan salam assalam alaikum baal ke ki ka karna karwani karwa lena hoga waqt qeemat paise paisay timingay'.split()):return 'ur'
    if tokens & set('ich sie ihr ihre ist wie was wo wann haben einen eine der das die den kosten kostet preis preise termin buchen öffnungszeiten geöffnet offen hallo danke bitte ja nein stornieren friseur haarschnitt zahnreinigung adresse leistungen'.split()) or re.search('[äöüß]',t.lower()):return 'de'
    if tokens & set('öffnen schließt schliessen habt kann möchte buchung preisliste verfügbar haar zahnarzt wochenende uhr mitarbeiter standort versicherung gesichtsbehandlung'.split()):return 'de'
    return 'en'

def answer(t,lang,b,context):
    i=['en','ur','de'].index(lang)
    pick=lambda *a:a[i]
    msg=' '+norm(t)+' '
    def has(pattern):
        return any(' '+norm(x)+' ' in msg for x in pattern.split('|') if norm(x))
    services=b['services']
    idx=next((j for j,s in enumerate(services) if has(s[4]+'|'+'|'.join(s[:3]))),None)
    previous=context if type(context)==int and 0<=context<len(services) else None
    def result(text,intent='info',service=None):
        return dict(text=text,intent=intent,service=service if service!=None else idx,lang=lang)
    if has('cancel|cancelled|منسوخ|کینسل|stornieren|absagen'):
        return result(pick('Choose Cancel beside your appointment below.','نیچے اپنی بکنگ کے ساتھ منسوخ کریں دبائیں۔','Wählen Sie unten bei Ihrem Termin Stornieren.'),'history')
    if has('human|person|staff|agent|manager|complaint|انسان|نمائندے|نمائندہ|شکایت|عملہ|mitarbeiter|beschwerde|mensch') or ('dental' in b['name'].lower() and has('pain|hurt|bleeding|medicine|درد|خون|دوا|schmerzen|medikament')):
        return result(pick('I can forward your question to staff. Please leave out private and medical details.','میں آپ کا سوال عملے تک پہنچا سکتا ہوں۔ ذاتی یا طبی معلومات شامل نہ کریں۔','Ich kann Ihre Frage weiterleiten. Bitte keine privaten oder medizinischen Angaben.'),'handoff')
    if has('وقت لینا|وقت چاہیے|وقت چاہئے|اپائنٹمنٹ|اپوائنٹمنٹ|بکنگ|بک|appointment|book|booking|termin|buchen|reserve|slot|اپائنٹ منٹ|ملاقات|reservieren') and not has('price|cost|کتنے|کتنی|قیمت|kostet'):
        return result(pick('Choose a service and time below. Staff must confirm your request.','سروس اور دستیاب وقت منتخب کریں۔ عملہ درخواست کی تصدیق کرے گا۔','Wählen Sie Leistung und Uhrzeit. Das Team muss die Anfrage bestätigen.'),'booking',idx if idx!=None else previous)
    for q,*a in b['faq']:
        if has(q):return result(a[i])
    if has('hours|open|opens|close|closed|timings|timing|sunday|کھلتا|کھلتے|کھلا|کھلی|اوقات|ٹائمنگ|بند|وقت|بجے|اتوار|khula|khulte|band|öffnungszeiten|geöffnet|offen|schließen|sonntag|öffnen|schließt|auf'):
        h='%02d:00–%02d:00'%tuple(b['hours'])
        return result(pick(f'Monday to Saturday, {h} Pakistan time. Closed Sunday.',f'پیر سے ہفتہ، پاکستانی وقت کے مطابق {h}۔ اتوار کو بند ہے۔',f'Montag bis Samstag {h} Uhr pakistanischer Zeit. Sonntags geschlossen.'))
    if has('where|location|address|directions|پتہ|پتا|کہاں|ایڈریس|لوکیشن|kahan|wo|adresse|standort'):
        return result(pick('Our address is ','ہمارا پتہ ہے ','Unsere Adresse ist ')+b['address'])
    price=has('price|prices|rate|rates|cost|much|charge|charges|fee|fees|kitna|kitni|kitne|قیمت|ریٹ|خرچہ|کتنا|کتنی|کتنے|فیس|پیسے|چارجز|preis|preise|kosten|kostet|teuer')
    if price and idx==None:idx=previous
    if idx!=None or price or has('menu|services|service|offer|list|سروس|سروسز|خدمات|leistungen|angebot'):
        rows=services if idx==None else [services[idx]]
        return result(' · '.join(f'{s[i]} — {s[3]} '+pick('rupees','روپے','Rupien') for s in rows),'prices')
    if has('hello|hi|hey|salam|سلام|ہیلو|اسلام علیکم|السلام علیکم|hallo|guten tag|thanks|thank you|شکریہ|danke'):
        return result(pick('Welcome! Ask about prices, hours or appointments.','خوش آمدید! قیمتوں، اوقات یا بکنگ کے بارے میں پوچھیں۔','Willkommen! Fragen Sie nach Preisen, Öffnungszeiten oder Terminen.'))
    return result(pick('I couldn’t verify that from our FAQ. Would you like to ask staff?','اس سوال کا جواب دستیاب نہیں۔ کیا آپ عملے سے پوچھنا چاہیں گے؟','Dazu habe ich keine gesicherte Auskunft. Möchten Sie das Team fragen?'),'handoff')

def slots(db,shop):
    start,end=shops[shop]['hours']
    used={r[0][:16] for r in db.execute("SELECT detail FROM tickets WHERE shop=? AND kind='booking' AND state IN ('requested','confirmed')",(shop,))}
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='visits'").fetchone():
        used.update(r[0] for r in db.execute('SELECT slot FROM visits WHERE shop=? AND seat=0 AND cancelled IS NULL',(shop,)))
    n=now()
    return [dt.strftime('%Y-%m-%d %H:%M') for d in range(8) for h in range(start,end)
            if (dt:=(n+timedelta(days=d)).replace(hour=h,minute=0,second=0,microsecond=0))>n and dt.weekday()!=6 and dt.strftime('%Y-%m-%d %H:%M') not in used]

def install(app,voice,remote):
    import visits
    @app.get('/appointments')
    def appointments():return (root/'Android/assets/board.html').read_text('utf8')
    @app.post('/visits')
    def board_data():
        d=request.get_json()
        if not re.fullmatch('[a-z0-9-]{32,64}',str(d.get('token',''))):abort(400)
        if remote():
            import requests
            r=requests.post(remote()+'/visits',json=d,timeout=12)
            return r.content,r.status_code,{'Content-Type':'application/json'}
        return visits.schedule(d,d['token'])

    @app.get('/assistant')
    def assistant():
        return (root/'assistant.html').read_text(encoding='utf8')
    @app.post('/desk/api')
    def desk():
        d=request.get_json()
        if not isinstance(d,dict) or request.content_length>12000:abort(400)
        op=d.get('op')
        if remote():
            if op in ('staff','update'):abort(403)
            import requests
            r=requests.post(remote()+'/desk/api',json=d,timeout=60)
            return r.content,r.status_code,{'Content-Type':'application/json'}
        with guard:
            stamp=int(time.time()/60)
            k=(request.remote_addr,stamp)
            if len(limits)>500:limits.clear()
            limits[k]=limits.get(k,0)+1
            if limits[k]>180:abort(429)
        shop=d.get('shop')
        if shop not in shops:abort(400)
        b=shops[shop]
        token=d.get('token','')
        if not re.fullmatch('[a-z0-9-]{32,64}',token):abort(400)
        user=hashlib.sha256(token.encode()).hexdigest()
        t=str(d.get('text','')).strip()[:400]
        lang=detect(t,d.get('lang'))
        if op=='ask':
            import guide
            action=visits.action_reply(t,lang,shop,token)
            if action:return action
            guided=guide.reply(t,lang,b,d.get('context'))
            if guided:return guided
            if d.get('smart') and isinstance(d.get('turns'),list):
                from copilot import chat
                return chat(t,lang,b,d.get('context'),d['turns'])
            return answer(t,lang,b,d.get('context'))
        if op=='voice':
            return dict(audio=voice(t,lang,"male" if d.get("gender")=="male" else "female"))
        if op=='init':return dict(shops=shops)
        with closing(connect()) as db,db:
            if op in ('staff','update'):
                if request.remote_addr not in ['127.0.0.1','::1'] or not secrets.compare_digest(str(d.get('password','')).encode(),admin.encode()):abort(403)
                if op=='update':
                    state=d.get('state')
                    if state not in ('confirmed','declined','answered'):abort(400)
                    if state=='answered' and not t:abort(400)
                    kind='question' if state=='answered' else 'booking'
                    if not db.execute("UPDATE tickets SET state=?,reply=? WHERE id=? AND shop=? AND state='requested' AND kind=?",(state,t,d['id'],shop,kind)).rowcount:abort(409)
                return dict(rows=[dict(r) for r in db.execute("SELECT id,lang,kind,detail,state,reply,created FROM tickets WHERE shop=? ORDER BY created DESC LIMIT 100",(shop,))])
            if op=='create':
                db.execute('BEGIN IMMEDIATE')
                kind=d.get('kind')
                if kind=='booking':
                    if d.get('slot') not in slots(db,shop):abort(409)
                    svc=d.get('service')
                    if type(svc)!=int or not 0<=svc<len(b['services']):abort(400)
                    t=d['slot']+' · '+b['services'][svc][0]
                elif kind!='question' or not t:abort(400)
                if db.execute("SELECT COUNT(*) FROM tickets WHERE customer=? AND shop=? AND state='requested'",(user,shop)).fetchone()[0]>=5:abort(429)
                db.execute('INSERT INTO tickets VALUES(?,?,?,?,?,?,?,?,?)',(secrets.token_hex(8),user,shop,lang,kind,t,'requested','',now().isoformat()))
            elif op=='cancel':
                if not db.execute("UPDATE tickets SET state='cancelled' WHERE id=? AND customer=? AND shop=? AND state IN ('requested','confirmed')",(d['id'],user,shop)).rowcount:abort(409)
            elif op!='list':abort(400)
            return dict(slots=slots(db,shop),rows=[dict(r) for r in db.execute("SELECT id,lang,kind,detail,state,reply FROM tickets WHERE customer=? AND shop=? ORDER BY created DESC LIMIT 40",(user,shop))])
