"""Reviewed bilingual replies for a teaching demo. CSV contains prompts, not policies."""
import csv,re,unicodedata,difflib
from pathlib import Path
from functools import lru_cache
with Path(__file__).with_name('urdu_business_sentences_casual.csv').open(encoding='utf-8-sig') as f:
    rows={int(r['id'][1:]):(r['urdu_text'],r['english_meaning']) for r in csv.DictReader(f)}
def norm(s):
    s=unicodedata.normalize('NFKC',s.lower()).translate(str.maketrans({'ي':'ی','ك':'ک','ى':'ی','آ':'ا','أ':'ا','ے':'ی'}))
    s=''.join(c for c in s if unicodedata.category(c)!='Mn')
    return ''.join(re.findall(r'\w+',s)).replace('اپوائنٹ','اپائنٹ').replace('چاہئیے','چاہیے')
pairs=[{norm(v[i]):k for k,v in rows.items()} for i in (0,1)]
@lru_cache(maxsize=512)
def match(text,lang):
    if lang not in ('ur','en'):return None,0
    s=norm(text); table=pairs[int(lang=='en')]
    if s in table:return table[s],1
    if len(s)<9:return None,0
    best=difflib.get_close_matches(s,table,2,cutoff=.77)
    if not best:return None,0
    scores=[difflib.SequenceMatcher(None,s,v).ratio() for v in best]
    if len(scores)>1 and scores[0]-scores[1]<.045:return None,0
    if scores[0]<(.85 if len(s)<16 else .79):return None,0
    return table[best[0]],scores[0]
extras=[
 ('آپ کی دکان کل کتنے بجے کھلے گی؟','What time do you open tomorrow?'),
 ('ہم صبح دس بجے کھلتے ہیں۔','We open at ten in the morning.'),
 ('ہم کل صبح دس بجے کھلیں گے۔','We open tomorrow at ten.'),
 ('آپ کیسے ہیں؟','How are you?'),
 ('السلام علیکم','Hello'),
 ('میں ٹھیک ہوں، شکریہ۔','I am fine, thank you.'),
 ('میں آپ کی کیسے مدد کر سکتا ہوں؟','How can I help you?'),
 ('آپ کا شکریہ','Thank you'),
 ('آپ کا نام کیا ہے؟','What is your name?'),
 ('آپ کی دکان کہاں ہے؟','Where is your shop?'),
 ('آج کتنے بجے بند کریں گے؟','What time do you close today?'),
 ('کیا میں کل آ سکتا ہوں؟','Can I come tomorrow?'),
 ('جی، آپ کل آ سکتے ہیں۔','Yes, you can come tomorrow.'),
 ('بال کٹوانے کی قیمت کتنی ہے؟','How much is a haircut?'),
 ('بال کٹوانے کے بارہ سو روپے ہیں۔','A haircut costs twelve hundred rupees.')]
def phrase(text,src,dst):
    if {src,dst}!={'ur','en'}:return
    for row in extras:
        if norm(row[int(src=='en')])==norm(text):return row[int(dst=='en')]
    k,score=match(text,src)
    if k and score==1:return rows[k][int(dst=='en')]
    if k==26 and src=='ur' and norm(text).startswith('ابکی') and score>.9:return rows[26][1]
def reply(t,lang,b,context=None):
    k,score=match(t,lang)
    if not k:return
    i=int(lang=='en')
    def say(u,e):return (u,e)[i]
    def answer(u,e,intent='info',service=None):
        return dict(text=say(u,e),lang=lang,intent=intent,service=service,source=f'Demo guide · S{k:03}'+(' · approximate' if score<1 else ''))
    prices=' · '.join(f'{s[1-i]} {s[3]}' for s in b['services'])+say(' روپے',' PKR')
    h='%02d:00 – %02d:00'%tuple(b['hours'])
    addr=b['address']
    if k in (1,2,3,5,8,9,10,18,19,23,25,131):
        return answer('پیر سے ہفتہ '+h+'۔ بکنگ کے لیے سروس اور وقت منتخب کریں۔ حتمی تصدیق عملہ کرے گا۔','Monday to Saturday '+h+'. Choose a service and time in Bookings. Staff must confirm availability.','booking')
    if k in (4,6,12,13,16,186):return answer('براہ کرم افراد کی تعداد، سروس اور مطلوبہ وقت عملے کو بتائیں تاکہ مناسب وقت کی تصدیق ہو سکے۔','Tell staff your group size, services and preferred time so they can check capacity.','handoff')
    if k in (7,17,24,73,152,153,168):return answer('یہ ڈیمو فون کال یا ایس ایم ایس نہیں بھیجتا۔ اپنی درخواست کا جواب ایپ میں دیکھیں۔','This demo does not send SMS or place callbacks. Check your request in the app.','history')
    if k in (11,20,21,169):return answer('اپنی درخواستوں میں بکنگ دیکھیں۔ صرف عملے کی تصدیق کے بعد وقت پکا ہوتا ہے۔','See My requests for booking status. Only staff can confirm it.','history')
    if k in (14,22):return answer('پہلے سروس اور وقت منتخب کریں۔ آمد پر بکنگ کی تصدیق دکھائیں۔ ضروری دستاویزات عملے سے پوچھیں۔','Select a service and time, then bring your confirmation. Ask staff which documents are required.','booking')
    if k in (15,58):return answer('ایپ میں پیشگی ادائیگی نہیں ہوتی۔ رقم دینے سے پہلے عملے سے ادائیگی کا وقت پوچھیں۔','No advance payment is taken in this app. Confirm payment timing with staff.')
    if k in (26,27,28,30,31,33,34,35,182):return answer('معمول کے اوقات پیر سے ہفتہ '+h+' ہیں۔ اتوار کو بند ہے۔','Regular hours are Monday through Saturday, '+h+' Pakistan time. Closed Sunday.')
    if k in (29,32,36):return answer('رمضان، عید اور سرکاری تعطیلات کے خصوصی اوقات درج نہیں ہیں۔ آنے سے پہلے عملے سے پوچھیں۔','Ramadan, Eid and holiday hours are unlisted. Confirm with staff before visiting.','handoff')
    if k in (37,38,39,124,134):return answer('موجودہ انتظار اور ڈاکٹر کی ڈیوٹی کا شیڈول میرے پاس نہیں۔ استقبالیہ سے تصدیق کریں۔','I cannot see the live queue or dentist roster. Reception can check the wait and clinician availability.','handoff')
    if k==40:return answer('یہ ہنگامی سروس نہیں ہے۔ ہنگامی صورت میں مقامی ایمرجنسی سروس سے رابطہ کریں۔','This is not an emergency service. In an emergency contact local emergency services.')
    if k in (41,42,51,53,54,59,189,195):return answer('درج شدہ قیمتیں: '+prices,'Listed services and prices: '+prices,'prices')
    if k==43:return answer('سمائل ڈینٹل میں عام معائنے کی فیس 1500 روپے ہے۔','A checkup at Smile Dental is PKR 1,500.')
    if k in (44,45,52,60):return answer('کارڈ، آن لائن ادائیگی، اقساط یا کھلے پیسوں کی دستیابی کیش کاؤنٹر سے پوچھیں۔ یہاں رقم یا بینک کی تفصیل نہ بھیجیں۔','Check card, transfer, installment or change availability with reception. Do not send money or bank details here.','handoff')
    if k in (46,57,146):return answer('رسید یا بل کی درستگی کے لیے کاؤنٹر سے تفصیلی بل مانگیں۔','Ask the billing desk for an itemized receipt or a correction.','handoff')
    if k in (47,48,50):return answer('رعایت اور ٹیکس کی تفصیل درج نہیں۔ ادائیگی سے پہلے حتمی رقم معلوم کریں۔','Discounts and tax details are unlisted. Ask for the final price before paying.','handoff')
    if k==49:return answer('کل لاگت معائنے اور علاج کے منصوبے پر منحصر ہے۔ پہلے تحریری تخمینہ مانگیں۔','Total cost depends on the examination and treatment plan. Ask for a written estimate.')
    if k in (55,56):return answer('سمائل ڈینٹل میں فیس خود ادا کرنی ہوتی ہے۔ واپسی کی رقم انشورنس کمپنی سے پوچھیں۔','Smile Dental accepts self-payment only. Ask your insurer about reimbursement.')
    if k in (61,64,70):return answer('اپنی درخواستوں میں متعلقہ بکنگ کے ساتھ منسوخ کریں دبائیں۔ ابھی کوئی بکنگ منسوخ نہیں ہوئی۔','Use Cancel beside the booking in My requests. Nothing has been cancelled yet.','history')
    if k in (62,66,67,68,69,72,75):return answer('نئی تاریخ اور وقت استقبالیہ کو دیں۔ تصدیق تک پرانی بکنگ تبدیل نہیں ہوئی۔','Send reception your preferred date and time. The original booking remains unchanged until confirmed.','handoff')
    if k in (63,74,86):return answer('تاخیر کی اطلاع استقبالیہ کو دیں اور پوچھیں کہ وقت برقرار ہے یا نہیں۔','Tell reception your expected arrival time and ask if your slot can be held.','handoff')
    if k in (65,71,145):return answer('منسوخی کی فیس یا رقم کی واپسی عملہ چیک کرے گا۔ کوئی رقم واپس نہیں ہوئی۔','Staff must review cancellation fees or refund eligibility. No refund has been issued.','handoff')
    if k==79 and b['name']=='Noor Salon':return answer('سیلون کے پیچھے مفت پارکنگ ہے۔','Free parking is behind the salon.')
    if 76<=k<=90:
        detail=say('راستے، منزل یا داخلی سہولت کی مزید تفصیل استقبالیہ سے پوچھیں۔','Ask reception for route and access details.') if k not in (76,77,88) else ''
        return answer('پتہ: '+addr+'۔ '+detail,'Address: '+addr+'. '+detail)
    if k in (91,92,112,114):return answer('نور سیلون میں بال کٹوانے کے 1200 روپے ہیں۔ اسٹائلسٹ کو مطلوبہ لمبائی یا تصویر دکھائیں۔','A haircut at Noor Salon costs PKR 1,200. Show the stylist the desired length or photo.')
    if k==95:return answer('فیشل کی قیمت 2500 روپے ہے۔ دورانیہ منتخب فیشل کے مطابق عملہ بتائے گا۔','A facial costs PKR 2,500. Staff can confirm the duration for the chosen facial.')
    if k in (96,97,110):return answer('دلہن کے میک اپ کی قیمت 15000 روپے ہے۔ پیکیج یا ٹرائل الگ سے پوچھیں۔','Bridal makeup is PKR 15,000. Confirm package and trial options separately.')
    if k in (105,106,108):return answer('اپنی حساسیت پہلے اسٹائلسٹ کو بتائیں۔ بال یا جلد کی طبی شکایت کے لیے ماہر سے مشورہ کریں۔','Explain sensitivities to the stylist. Consult a clinician for hair or skin concerns.')
    if 91<=k<=115:
        topic={93:('ہیئر کلر','colouring'),94:('لائٹ براؤن رنگ','light brown colour'),98:('مہندی','henna'),99:('داڑھی','beard trimming'),100:('بال سیدھے کرنے','straightening'),101:('مساج','massage'),102:('ناخن','nail care'),103:('خواتین کے حصے','a separate women’s section'),104:('بال خشک کرنے','blow drying'),107:('ابرو','eyebrow shaping'),109:('بچوں کے ریٹ','child pricing'),111:('گھر پر سروس','home visits'),113:('اسٹائلسٹ','the stylist'),115:('تحریری ہدایات','written instructions')}[k][i]
        return answer(topic+' کے بارے میں نور سیلون کے عملے سے تصدیق درکار ہے۔','Please check with Noor Salon about '+topic+'. This is not specified in the service list.','handoff')
    if k==118:return answer('سمائل ڈینٹل میں دانتوں کی صفائی 3500 روپے ہے۔','Cleaning at Smile Dental costs PKR 3,500.')
    if k in (116,117,120,122,132):return answer('براہ کرم جلد دندان ساز سے معائنہ کروائیں۔ سمائل ڈینٹل میں معائنہ 1500 روپے ہے۔ میں تشخیص نہیں کر سکتا۔','Please arrange a dental assessment promptly. A checkup is PKR 1,500 at Smile Dental. I cannot diagnose symptoms.','handoff')
    if k in (128,129,137):return answer('دوا کی الرجی اپنے ڈاکٹر کو بتائیں۔ دوا کی مدت اور کھانے کے ساتھ استعمال کی تصدیق ڈاکٹر یا فارماسسٹ سے کریں۔','Tell the clinician about medication allergies. Check timing and duration with your prescriber or pharmacist.')
    if k==135:return answer('رپورٹ کی نقل کے لیے کلینک سے براہ راست رابطہ کریں۔ یہاں نجی معلومات نہ لکھیں۔','Request a report copy directly from the clinic. Keep private records out of this chat.')
    if k in (138,139):return answer('صفائی اور آلات کی جراثیم کشی کا طریقہ کلینک سے تصدیق کریں۔ میرے پاس تصدیق شدہ ریکارڈ نہیں۔','Ask the clinic about its cleaning and instrument sterilization procedure. I cannot verify it.','handoff')
    if k in (119,125,126,127):return answer('ایکس رے، دانت نکالنے، بریسز اور سفیدی کی قیمت اور دستیابی درج نہیں۔ کلینک سے پوچھیں۔','Extraction, X-rays, braces and whitening are unlisted. Ask the clinic for availability and a quote.','handoff')
    if 116<=k<=140:return answer('اپنے دندان ساز سے طریقہ علاج، بعد کی احتیاط اور اگلی ملاقات کی مخصوص ہدایات لیں۔','Ask your dentist for the procedure, aftercare and follow-up instructions specific to your visit.','handoff')
    if k in (142,143,151,155):return answer('تاخیر پر معذرت۔ عملے سے تازہ صورت حال پوچھیں۔ میں آج حل کی ضمانت نہیں دے سکتا۔','Sorry about the delay. Ask staff for a status update. I cannot guarantee resolution today.','handoff')
    if 141<=k<=155 or k in (191,194):return answer('آپ عملے سے بات کرنے کے لیے درخواست بھیج سکتے ہیں۔ مسئلہ مختصر لکھیں، نجی تفصیل شامل نہ کریں۔','Send a staff request describing the issue briefly without private details. It has not been submitted yet.','handoff')
    if k==156:return answer('وعلیکم السلام! فرمائیے، میں کیسے مدد کر سکتا ہوں؟','Hello! What would you like to ask?')
    if k in (157,163,165,166,170,200,201):return answer('آپ کا شکریہ۔ خوش رہیے، اللہ حافظ!','You are welcome. Have a good day!')
    if k in (160,164,167):return answer('ضرور، جب تیار ہوں تو پیغام بھیج دیں۔','Of course. Send a message when ready.')
    if k in (161,162,198):return answer('براہ کرم وہ بات دوبارہ لکھ دیں۔ میں آسان الفاظ میں سمجھانے کی کوشش کروں گا۔','Please repeat the part you want explained in simpler words.')
    if k==158:return answer('شکریہ، مزید کیا جاننا چاہیں گے؟','Thanks for clarifying. What else would you like to know?')
    if k==159:return answer('ٹھیک ہے، کوئی تبدیلی نہیں کی گئی۔','Understood. No changes were made.')
    if k in (171,190):return answer('فون یا شناختی کارڈ نمبر یہاں نہ لکھیں۔','Please leave telephone and identity numbers out of chat.')
    if k in (172,175,178,179,180,183,184,185,188):return answer('تاریخ اور وقت کی تصدیق استقبالیہ سے کریں۔ اس پیغام سے بکنگ درج نہیں ہوئی۔','Please verify that date and time with reception. This message has not made a booking.')
    if k in (174,177,181):return answer('یہ رقم بل سے چیک کریں۔ درج شدہ قیمتیں: '+prices,'Check that amount against the invoice. Listed prices: '+prices)
    if k in (173,176,187):return answer('آرڈر اور تکمیل کے وقت کی تصدیق عملے سے کریں۔','Verify the order and completion time with staff.')
    if k==192:return answer('جی، آپ اردو میں بات کر سکتے ہیں۔','Yes, I can reply in English.')
    if k==193:return answer('جی، یہ خودکار کاروباری معاون کا جواب ہے۔','Yes, this reply was generated by an automated assistant.')
    if k==196:return answer('آپ کے الفاظ موصول ہوئے۔ آواز کی صفائی کا فیصلہ نہیں کر سکتا۔','I received your words, but cannot assess audio clarity.')
    if k==197:return answer('دوبارہ کال ملائیں یا اپنا سوال لکھیں۔','Please reconnect the call or type your question.')
    if k==199:return answer('جی، سوال مختصر لکھ کر بھیج دیں۔','Yes, please type a short question.')
    raise ValueError(k)

def suggest(t,lang):
    k,score=match(t,lang)
    if not k or score<.82 or score==1:return ''
    return rows[k][int(lang=='en')]
