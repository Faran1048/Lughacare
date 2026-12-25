async function build(){
 const fontName={family:'Inter',style:'Regular'}
 await figma.loadFontAsync(fontName)
 const fill=h=>[{type:'SOLID',color:{r:parseInt(h.slice(0,2),16)/255,g:parseInt(h.slice(2,4),16)/255,b:parseInt(h.slice(4),16)/255}}]
 let frames=[],buttons=[]
 for(let n=0;n<4;n++){
 let f=figma.createFrame();frames.push(f);f.name=['Join room','Listening','Translated reply','Microphone muted'][n];f.resize(1050,715);f.x=n*1120;f.fills=fill('F1F5F3')
 function box(x,y,w,h,c,r=20){let a=figma.createRectangle();f.appendChild(a);a.resize(w,h);a.x=x;a.y=y;a.cornerRadius=r;a.fills=fill(c);return a}
 function label(x,y,t,size=16,c='142E30'){let a=figma.createText();f.appendChild(a);a.fontName=fontName;a.fontSize=size;a.characters=t;a.x=x;a.y=y;a.fills=fill(c);return a}
 label(42,30,'LughaCare',26);label(820,40,'VOICE STUDIO    /    01',13)
 box(40,100,345,570,'10393A');box(405,100,605,570,'FFFFFF')
 label(68,134,n?'URDU    ↔    ENGLISH':'LIVE TRANSLATION',14,'A1F2CE')
 for(let i=0;i<32;i++){let h=9+Math.abs(Math.sin(i*.6))*52*Math.sin(i/32*Math.PI);box(68+i*9,213-h/2,5,h,'A1F2CE',2)}
 label(68,272,n?'Call connected':'Two languages.\nOne call.',32,'FFFFFF')
 if(!n){label(68,370,'I speak and hear',15,'FFFFFF');box(68,400,289,48,'FFFFFF');label(86,414,'Urdu');box(68,464,289,48,'FFFFFF');label(86,478,'Room code')}
 else{label(68,345,n===3?'Microphone off':'Listening…',18,'FFFFFF');label(68,400,'Speak one sentence, then pause.\nWait for the reply.',15,'FFFFFF')}
 box(68,543,289,55,'A1F2CE');buttons.push(label(102,560,['Join room →','Mute microphone','Mute microphone','Start microphone'][n],18))
 label(437,137,n?'CONNECTED':'OFFLINE',13);label(437,167,'Conversation',26)
 if(n>=2){box(468,246,510,118,'DAF7EB');label(492,267,'YOU · SENT',13);label(492,302,'When will my order arrive?',22);label(492,335,'Original',14)}
 else label(437,240,'Translated captions will appear here.')
 box(437,575,400,54,'EFF4F3');label(458,592,'Type a message…');box(850,575,126,54,'A1F2CE');label(878,592,'Send ↑')
 }
 for(let i=0;i<4;i++){
 let link=(node,j,trigger)=>node.setReactionsAsync([{trigger,actions:[{type:'NODE',destinationId:frames[j].id,navigation:'NAVIGATE',transition:null}]}])
 await link(buttons[i],[1,3,3,1][i],{type:'ON_CLICK'})
 if(i===1)await link(frames[i],2,{type:'AFTER_TIMEOUT',timeout:2})
 }
 const links=[]
 for(let j=0;j<4;j++){
  const frame=figma.createFrame();frames.push(frame);frame.resize(1050,715);frame.x=j*1120;frame.y=810;frame.fills=fill('FCFCFE')
  frame.name=['Support home','Service price','Request appointment','Awaiting staff'][j]
  function rect(x,y,w,h,color,r=14){const a=figma.createRectangle();frame.appendChild(a);a.resize(w,h);a.x=x;a.y=y;a.fills=fill(color);a.cornerRadius=r;return a}
  function txt(x,y,t,s=16,c='252443',target){const a=figma.createText();frame.appendChild(a);a.fontName=fontName;a.characters=t;a.fontSize=s;a.x=x;a.y=y;a.fills=fill(c);if(target!==undefined)links.push([a,target]);return a}
  rect(0,0,244,715,'F0F0F7',0);txt(26,24,'LughaCare',25)
  rect(16,80,212,48,'5646CF');txt(30,94,'+ New conversation',16,'FFFFFF',4)
  txt(30,156,'Live translation',16,'252443',0);txt(30,204,'My requests',16,'252443',7)
  txt(30,275,'RECENT CHATS',12,'686883');if(j)txt(30,312,'Facial price',15,'5646CF',5)
  txt(30,610,'Staff inbox');txt(30,657,'Chat settings');txt(280,26,'Noor Salon',20);txt(915,30,'Auto / EN',14)
  if(!j){
   for(let k=-19;k<=19;k++){let h=7+Math.exp(-k*k/160)*(17+55*Math.cos(k*.66)**2);rect(646+k*8,203-h/2,5,h,'7566EF',2)}
   txt(448,270,'How can I help you?',41);txt(457,336,'Ask Noor Salon in Urdu, English or German.',17,'686883')
   for(let k=0;k<3;k++){rect(303+231*k,409,216,102,'EFEDFF');txt(318+231*k,448,['Services and prices','Opening hours','Book appointment'][k],16,'403581',[5,5,6][k])}
  }else{
   rect(686,120,319,58,'EEEBFF');txt(704,137,'How much is a facial?',18)
   txt(308,218,'NOOR SALON    /    BUSINESS GUIDE',12,'5646CF');txt(308,250,'A facial costs 2,500 rupees.',22)
   rect(305,313,668,173,'F2EFFF')
   txt(330,340,['','Would you like to book a facial?','Facial   /   Saturday, 11 AM PKT','Your request is waiting for staff confirmation.'][j],19)
   rect(330,392,250,56,'5646CF');txt(345,410,['','View available times','Request appointment','New conversation'][j],17,'FFFFFF',[4,6,7,4][j])
  }
  rect(301,552,690,123,'F0EFF9');txt(325,574,'Ask about services, prices or bookings…',17,'686883');txt(325,626,'Speak replies',14);txt(864,626,'Speak   ↑',17,'5646CF',5)
 }
 for(const [node,i] of links)await node.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:[{type:'NODE',destinationId:frames[i].id,navigation:'NAVIGATE',transition:null}]}])
 figma.viewport.scrollAndZoomIntoView(frames);figma.closePlugin()
}
build().catch(e=>figma.closePlugin(String(e)))
