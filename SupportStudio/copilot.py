"""Conservative local language-model routing. Never permits model-generated SQL or actions."""
import json,os,requests,re
from desk import answer
from threading import BoundedSemaphore
gate=BoundedSemaphore(1)
def chat(t,lang,b,context,turns):
    base=answer(t,lang,b,context)
    base['source']='Business guide'
    if base['intent'] in ('booking','history') or re.search('pain|hurt|bleeding|medicine|درد|دوا|خون|schmerz|complaint|manager|human|agent|staff|شکایت|عملہ|نمائند|mitarbeiter',t.lower()):
        return base
    if not gate.acquire(False):return base
    try:
        fields=['hours','location','services','booking','cancel','staff','greeting','unknown','thanks','goodbye']
        options={k:k for k in fields}
        options.update({f'service{i}':s[0] for i,s in enumerate(b['services'])})
        options.update({f'faq{i}':s[0].split('|')[0] for i,s in enumerate(b['faq'])})
        system='Classify the latest customer request in the context of the prior dialogue. Business: '+b['name']+'. Match one or two topics from '+json.dumps(options,ensure_ascii=False)+'. For prices use the specific service if known. For an unsupported service, a medical question or unrelated information choose unknown. Never invent data. Return JSON {"topics":["hours"],"language":"en"} where language is the latest user language ur,en,de. Roman Urdu is ur.'
        history=[{'role':'user' if x.get('mine') else 'assistant','content':str(x.get('t',''))[:300]} for x in turns[-6:] if isinstance(x,dict)]
        payload=dict(model=os.getenv('LUGHA_MODEL','llama3.2:3b'),stream=False,format='json',options=dict(temperature=0,num_predict=60,num_ctx=2048,num_thread=4),messages=[dict(role='system',content=system),*history,dict(role='user',content=t)])
        r=requests.post('http://127.0.0.1:11434/api/chat',json=payload,timeout=(1,45))
        obj=json.loads(r.json()['message']['content'])
        topics=list(dict.fromkeys(obj.get('topics',[])))[:2]
        if not topics or any(x not in options for x in topics):return base
        if 'unknown' in topics:return base
        if 'booking' in topics:
            idx=next((int(x[7:]) for x in topics if x.startswith('service')),base.get('service'))
            v=answer('book',lang,b,idx if idx is not None else context)
            v['source']='Llama · booking';return v
        results=[]
        for tag in topics:
            if tag.startswith('service') and tag!='services':
                idx=int(tag[7:])
                v=answer('price',lang,b,idx)
            elif tag.startswith('faq'):
                v=answer(options[tag],lang,b,context)
            elif tag in ['thanks','goodbye','greeting']:
                v=answer('hello',lang,b,context)
                if tag!='greeting':v['text']={'en':'You’re welcome! Have a lovely day.','ur':'آپ کا شکریہ! آپ کا دن اچھا گزرے۔','de':'Sehr gerne! Einen schönen Tag noch.'}[lang]
            else:v=answer(tag,lang,b,None)
            results.append(v)
        if base['intent']=='prices' and base.get('service') is not None and all(v.get('service')!=base['service'] for v in results):return base
        if not results:return base
        res=results[0].copy()
        res['text']='\n'.join(dict.fromkeys(v['text'] for v in results))
        res['source']='Llama · business guide'
        return res
    except (ValueError,TypeError,AttributeError,KeyError,IndexError,requests.RequestException):
        return base
    finally:gate.release()
