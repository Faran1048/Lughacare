"""Local demo schedule. Staff, rooms, policies and slots are fictional."""
import secrets,hashlib,re,sqlite3,time
from datetime import timedelta,datetime
from contextlib import closing
from pathlib import Path
from flask import Flask,request,abort
import desk,guide
from functools import lru_cache

ROOT=Path(__file__).resolve().parent
teams={
 'dental':[('Room A','Chair 1','Dr Sara'),('Room B','Chair 2','Dr Hamza'),('Room C','Bed 1','Dr Noor')],
 'salon':[('Studio A','Chair 1','Maya'),('Studio B','Chair 2','Zara'),('Studio C','Bed 1','Sana')],
 'repair':[('Desk A','Chair 1','Asad'),('Desk B','Chair 2','Bilal'),('Desk C','Chair 3','Kim')]}
address='Shaukat Khanum Memorial Cancer Hospital, 7-A Block R-3, Johar Town, Lahore'
phone='+92 42 3590 5000'
def initialise(db):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS visits(
      ref TEXT PRIMARY KEY,owner TEXT,shop TEXT,slot TEXT,seat INTEGER,service INTEGER,created TEXT,cancelled TEXT);
    CREATE UNIQUE INDEX IF NOT EXISTS occupied ON visits(shop,slot,seat) WHERE cancelled IS NULL;
    CREATE UNIQUE INDEX IF NOT EXISTS one_visit ON visits(owner,slot) WHERE cancelled IS NULL;
    """)
def hours(shop):
    return (9,21) if shop=='dental' else desk.shops[shop]['hours']
def grid(shop,now):
    start,end=hours(shop)
    return [f'{day} {h:02d}:00' for i in range(8) if (day:=now.date()+timedelta(days=i)).weekday()!=6 for h in range(start,end) if f'{day} {h:02d}:00'>now.strftime('%Y-%m-%d %H:%M')]
def stamp(slot):return int(datetime.strptime(slot,'%Y-%m-%d %H:%M').replace(tzinfo=desk.zone).timestamp()*1000)
def schedule(d,device,staff=False):
    shop=d.get('shop','dental')
    if shop not in teams or not device:abort(400)
    user=hashlib.sha256(device.encode()).hexdigest()
    op=d.get('action','list')
    now=desk.now()
    times=grid(shop,now)
    services=desk.shops[shop]['services']
    date=now.strftime('%Y-%m-%d')
    current=now.strftime('%Y-%m-%d %H:%M')
    with closing(desk.connect()) as db,db:
        initialise(db)
        db.execute('BEGIN IMMEDIATE')
        legacy={row[0][:16] for row in db.execute("SELECT detail FROM tickets WHERE shop=? AND kind='booking' AND state IN ('requested','confirmed')",(shop,))}
        def cancel(ref):
            if not db.execute("UPDATE visits SET cancelled=? WHERE ref=? AND shop=? AND (owner=? OR ?=1) AND cancelled IS NULL AND slot>?",(current,ref,shop,user,int(staff),current)).rowcount:raise ValueError('This booking is unavailable or has started.')
        try:
            if op=='cancel':cancel(d.get('ref'))
            elif op in ('book','move'):
                slot=d.get('slot'); seat=d.get('seat');svc=d.get('service')
                if staff or slot not in times or type(seat)!=int or seat not in range(3) or type(svc)!=int or svc not in range(len(services)):raise ValueError('Choose a future time and service.')
                if seat==0 and slot in legacy:raise ValueError('Already reserved.')
                if op=='move':cancel(d.get('ref'))
                if db.execute("SELECT COUNT(*) FROM visits WHERE owner=? AND cancelled IS NULL AND slot>?",(user,current)).fetchone()[0]>=8:raise ValueError('Up to eight upcoming visits.')
                db.execute("INSERT INTO visits VALUES (?,?,?,?,?,?,?,NULL)",(secrets.token_hex(6),user,shop,slot,seat,svc,current))
            elif op!='list':raise ValueError('Unknown action.')
        except (ValueError,sqlite3.IntegrityError) as e:
            db.rollback()
            return dict(error=str(e) if isinstance(e,ValueError) else 'Seat taken or overlapping appointment. Refresh and choose another time.')
        occupied=[dict(slot=s,seat=0) for s in legacy if s in times]
        visits=[];released=[]
        for row in db.execute('SELECT * FROM visits WHERE shop=? AND slot>=? ORDER BY slot,seat',(shop,date)):
            r=dict(row)
            mine=r.pop('owner')==user
            if r['cancelled']:released.append(dict(slot=r['slot'],seat=r['seat'],at=r['cancelled']))
            else:occupied.append(dict(slot=r['slot'],seat=r['seat']))
            if staff or mine:
                r.update(starts=stamp(r['slot']),name=services[r['service']][0],team=teams[shop][r['seat']][2])
                visits.append(r)
        return dict(shop=shop,label=desk.shops[shop]['name'],today=date,now=current,services=[s[:2] for s in services],rooms=teams[shop],times=times,occupied=occupied,visits=visits,released=released,place=desk.shops[shop]['address'],hospital=address,phone=phone)
def action_reply(t,lang,shop,device):
    if lang not in ('ur','en'):return
    k,_=guide.match(t,lang)
    s=t.lower()
    ur=lang=='ur'
    def result(u,e,intent='schedule'):
        return dict(text=u if ur else e,lang=lang,intent=intent,source='Local demo · PKT')
    hospital=bool(re.search('shaukat|shokat|شوکت|hospital|ہسپتال|stairs?|lift|floor|سیڑھ|لفٹ|منزل|room|کمرہ|کمرے',s))
    if hospital or k in (82,83,89):
        return result('شوکت خانم لاہور، ۷ اے بلاک آر تھری، جوہر ٹاؤن۔ اصل کمرے، سیڑھیوں اور لفٹ کے لیے استقبالیہ سے پوچھیں۔ '+phone,address+'. For actual room, stair and lift directions, ask reception at '+phone+'. The diagram is fictional.','location')
    if k in (76,77,78,80,81,84,85,87,88,90) or re.search('location|address|directions|لوکیشن|پتہ|ایڈریس',s):
        a=desk.shops[shop]['address']
        return result('ہمارا پتہ '+a+'۔ نقشہ کھولیں۔','Our demo address is '+a+'. Open the location card.','location')
    if k in (24,17,73) or re.search('remind|یاد دہانی|یاد دلا',s):
        return result('میری بکنگ سے یاد دہانی لگائیں۔ ایپ میں فون یا ایس ایم ایس کی سہولت نہیں۔','Use My visits to set a reminder. SMS and calls are unavailable.','visits')
    if k in (65,71):return
    if k in (11,20,21,61,62,64,67,68,69,70,72,75) or re.search('cancel|reschedul|my booking|منسوخ|کینسل|میری بکنگ',s):
        data=schedule(dict(shop=shop),device)
        nxt=next((r['slot'] for r in data['visits'] if not r['cancelled'] and r['slot']>data['now']),None)
        if not nxt:return result('اس آلے پر آنے والی بکنگ موجود نہیں۔','No upcoming booking on this device for this business.','visits')
        return result('اگلی بکنگ '+nxt+'۔ وقت شروع ہونے سے پہلے بدل یا منسوخ کر سکتے ہیں۔','Your next visit is '+nxt+' PKT. Move or cancel before it starts.','visits')
    if k in (91,118) and shop!=('salon' if k==91 else 'dental'):return
    if k in (1,2,3,5,6,8,9,10,12,18,19,23,25,91,118,131,175) or (not k and re.search(r'\b(book|booking|appointment|slots?|available|availability)\b|بکنگ|اپائنٹ|اپوائنٹ|خالی وقت|وقت لینا|بک کر',s)):
        data=schedule(dict(shop=shop),device)
        used={(r['slot'],r['seat']) for r in data['occupied']}
        def fits(slot):
            day=datetime.fromisoformat(slot).date();h=int(slot[11:13])
            if k in (1,2,19,131) and day!=desk.now().date()+timedelta(days=int(k==1)):return False
            if k in (3,5,9) and day.weekday()!={3:4,5:0,9:5}[k]:return False
            if k==5 and day<=desk.now().date():return False
            return not ((k==3 and h>=12) or (k==2 and h<17) or (k==10 and h!=17) or k==175)
        times=[s for s in data['times'] if fits(s) and any((s,j) not in used for j in range(3))]
        if not times:return result('مطلوبہ وقت دستیاب نہیں۔ نقشے سے دوسرا وقت منتخب کریں۔','No matching time is available. Choose another time on the room map.')
        intro=guide.reply(t,lang,desk.shops[shop])['text']+' ' if k in (91,118) else ''
        return result(intro+'دستیاب وقت '+times[0]+'۔ کمرہ اور وقت منتخب کرکے تصدیق کریں۔',intro+'Available from '+times[0]+' PKT. Choose a room and confirm your time.')|{'suggested':times[0],'service':1 if k==118 else 0}
admin_app=Flask('lughacare_staff',static_folder=None)
@admin_app.get('/')
def board():return (ROOT/'Android/assets/board.html').read_text('utf8')
@admin_app.post('/staff')
def admin_data():
    if request.remote_addr!='127.0.0.1' or not request.is_json:abort(403)
    d=request.get_json()
    if not secrets.compare_digest(str(d.get('password','')).encode(),desk.admin.encode()):
        time.sleep(.6);abort(403)
    return schedule(d,'admin',True)
def launch():
    from waitress import serve
    import threading
    threading.Thread(target=serve,args=(admin_app,),kwargs=dict(host='127.0.0.1',port=8845,threads=4),daemon=True).start()
    print('Staff dashboard http://127.0.0.1:8845   Password',desk.admin,flush=True)
