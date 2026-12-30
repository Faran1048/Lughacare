package pk.lughacare.hotspot;
import android.webkit.*;
import android.content.*;
import android.net.Uri;

import android.app.*;
import android.os.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.text.InputType;
import android.view.*;
import android.widget.*;
import android.media.*;
import android.speech.tts.TextToSpeech;
import android.util.Base64;
import java.io.*;
import java.net.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Consumer;
import java.security.*;
import java.security.cert.*;
import javax.net.ssl.*;
import org.json.*;

public class Main extends Activity {
 final int pine=0xff104938, lime=0xffd6f997, ink=0xff153930, pale=0xffe6efe8, paper=0xfffafbf6, red=0xffaf3d3b;
 final Handler ui=new Handler(Looper.getMainLooper());
 final ExecutorService pool=Executors.newFixedThreadPool(5);
 String ip="",pin="",finger="",device=UUID.randomUUID().toString(),lang="ur",voice="female",shop="salon",number="",peer="",call="",ticket="",mode="pair";
 volatile int generation=0;
 int session=0,failures=0;
 boolean polling=false,muted=false,active=false,waiting=false,playing=false,visible=true,manual=false;
 long joined,submitted;
 LinearLayout box,log;
 ScrollView scroll;
 TextView state,clock,contact;
 EditText input;
 Button mic,dial;
 MediaPlayer player;
 TextToSpeech tts;
 Ringtone ring;
 String lastAudio="",lastText="";
 volatile String fullPin="";
 int dp(int v){return Math.round(v*getResources().getDisplayMetrics().density);}
 GradientDrawable bg(int c,int radius){GradientDrawable g=new GradientDrawable();g.setCornerRadius(dp(radius));g.setColor(c);return g;}
 <T extends View>T add(T v){
  LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.setMargins(0,dp(4),0,dp(4));box.addView(v,p);return v;
 }
 TextView text(String value,int size,int color){
  TextView t=new TextView(this);t.setText(value);t.setTextColor(color);t.setTextSize(size);t.setPadding(dp(5),dp(4),dp(5),dp(4));t.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);return add(t);
 }
 TextView label(String value){TextView t=text(value,14,pine);t.setTypeface(Typeface.DEFAULT_BOLD);return t;}
 Button button(String name,int color,Runnable action){
  Button b=new Button(this);b.setAllCaps(false);b.setText(name);b.setTextSize(16);b.setTextColor(color==pine||color==red?Color.WHITE:ink);b.setBackground(bg(color,17));b.setMinHeight(dp(51));b.setOnClickListener(v->action.run());return add(b);
 }
 EditText field(String hint,int type){
  EditText e=new EditText(this);e.setInputType(type);e.setHint(hint);e.setTextColor(ink);e.setHintTextColor(0xff59776c);e.setTextSize(16);e.setSingleLine(true);e.setBackground(bg(pale,14));e.setPadding(dp(15),dp(13),dp(15),dp(13));e.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);return add(e);
 }
 Spinner options(String title,String... names){
  label(title);Spinner s=new Spinner(this);s.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,names));s.setBackground(bg(pale,14));s.setMinimumHeight(dp(50));return add(s);
 }
 void screen(String id,String title,String sub){
  mode=id;box.removeAllViews();log=null;
  label("◖▥◗   LughaCare     /     HOTSPOT");
  TextView hero=text(title,26,lime);hero.setBackground(bg(pine,23));hero.setTypeface(Typeface.DEFAULT_BOLD);hero.setPadding(dp(20),dp(20),dp(20),dp(20));
  text(sub,14,ink);state=label("");scroll.scrollTo(0,0);
 }
 void note(String s){state.setText(s);}
 public void onCreate(Bundle b){
  super.onCreate(b);getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
  scroll=new ScrollView(this);scroll.setBackgroundColor(paper);scroll.setFillViewport(true);
  scroll.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});
  box=new LinearLayout(this);box.setOrientation(LinearLayout.VERTICAL);box.setPadding(dp(19),dp(12),dp(19),dp(28));scroll.addView(box);setContentView(scroll);
  device=getPreferences(0).getString("device",device);getPreferences(0).edit().putString("device",device).apply();
  reviewVoice=getPreferences(0).getBoolean("review",false);
  tts=new TextToSpeech(this,x->{});pair();
 }
 boolean reviewVoice;
 WebView board;
 Dialog popup;
 JSONObject boardConfig;
 Map<String,JSONObject> appointments=new HashMap<>();
 String reminderRef;
 Button bookingAction;
 String suggested="",view=""; int serviceChoice=0;
 void review(JSONObject body){
  note("Checking speech…");
  request("review",body,v->{
   String raw=v.optString("original"),guess=v.optString("suggestion",raw);
   EditText edit=new EditText(this);edit.setText(guess);edit.setMinLines(2);edit.setTextDirection(View.TEXT_DIRECTION_FIRST_STRONG);
   AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Review speech").setMessage("Heard: "+raw+(raw.equals(guess)?"\nEdit before sending.":"\nSuggested wording below. Check names, dates and numbers.")).setView(edit)
    .setPositiveButton("Send", (d,i)->{if(edit.getText().toString().trim().length()>0)submit("text",edit.getText().toString());else problem("Empty phrase.");})
    .setNegativeButton("Discard",(d,i)->problem("Discarded")).setNeutralButton("Use original",(d,i)->submit("text",raw)).setOnCancelListener(d->problem("Discarded")).create();
   if(visible){popup=dialog;dialog.show();}else problem("Please repeat.");
  },this::problem);
 }
 public static class Reminder extends BroadcastReceiver{
  public void onReceive(Context context,Intent intent){
   NotificationManager nm=context.getSystemService(NotificationManager.class);
   nm.createNotificationChannel(new NotificationChannel("visits","Visit reminders",NotificationManager.IMPORTANCE_HIGH));
   Notification n=new Notification.Builder(context,"visits").setSmallIcon(context.getApplicationInfo().icon)
    .setContentTitle("LughaCare · Demo appointment").setContentText(intent.getStringExtra("text")).setAutoCancel(true)
    .setVisibility(Notification.VISIBILITY_PRIVATE).build();
   try{nm.notify(intent.getDataString().hashCode(),n);}catch(SecurityException ignored){}
  }
 }
 PendingIntent alarm(String ref,String msg){
  Intent i=new Intent(this,Reminder.class).setData(Uri.parse("lughacare://visit/"+ref)).putExtra("text",msg);
  return PendingIntent.getBroadcast(this,0,i,PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE);
 }
 void toast(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
 void remindMe(String ref){
  JSONObject r=appointments.get(ref);
  if(r==null||!r.isNull("cancelled"))return;
  if(Build.VERSION.SDK_INT>=33&&checkSelfPermission(android.Manifest.permission.POST_NOTIFICATIONS)!=0){
   reminderRef=ref;requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS},2);return;
  }
  if(!getSystemService(NotificationManager.class).areNotificationsEnabled()){toast("Enable notifications in app settings.");return;}
  long time=r.optLong("starts")-1800000;
  if(time<=System.currentTimeMillis()){toast("This visit starts in less than 30 minutes.");return;}
  getSystemService(AlarmManager.class).setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP,time,alarm(ref,r.optString("slot")+" PKT · "+r.optString("team")));
  toast("Reminder scheduled about 30 minutes before the visit.");
 }
 void boardReply(JSONObject v,String action){
  if(board==null)return;
  JSONArray arr=v.optJSONArray("visits");
  if(arr!=null){
   appointments.clear();
   for(int i=0;i<arr.length();i++){
    JSONObject r=arr.optJSONObject(i);String ref=r.optString("ref");
    if(r.isNull("cancelled"))appointments.put(ref,r);
    else getSystemService(AlarmManager.class).cancel(alarm(ref,""));
   }
  }
  board.evaluateJavascript("complete("+v.toString()+","+JSONObject.quote(action)+")",null);
 }
 public class Bridge{
  @JavascriptInterface public String config(){return boardConfig.toString();}
  @JavascriptInterface public void run(String payload){
   try{
    JSONObject d=new JSONObject(payload);d.put("shop",shop);
    String action=d.optString("action","list");
    ui.post(()->{if(board!=null)request("visits",d,v->boardReply(v,action),err->boardReply(obj("error",err),action));});
   }catch(Exception e){ui.post(()->toast("Try refreshing."));}
  }
  @JavascriptInterface public void remind(String ref){ui.post(()->remindMe(ref));}
  @JavascriptInterface public void open(String link){
   String url=link.equals("map")?"https://www.google.com/maps/search/?api=1&query=Shaukat+Khanum+Memorial+Cancer+Hospital+Johar+Town+Lahore":"https://shaukatkhanum.org.pk/contact-us/";
   ui.post(()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception ex){toast("No map or browser available.");}});
  }
 }
 void openBoard(){
  if(board!=null||waiting)return;
  generation++;playing=false;stopAudio();
  boardConfig=obj("shop",shop,"lang",lang,"view",view,"slot",suggested,"service",serviceChoice);
  Dialog dlg=new Dialog(this,android.R.style.Theme_Material_Light_NoActionBar);
  LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setFitsSystemWindows(true);
  Button close=new Button(this);close.setText("← Back to LughaCare");close.setOnClickListener(v->dlg.dismiss());panel.addView(close);
  board=new WebView(this);panel.addView(board,new LinearLayout.LayoutParams(-1,0,1));
  board.getSettings().setAllowFileAccess(false);board.getSettings().setAllowContentAccess(false);
  board.getSettings().setBlockNetworkLoads(true);board.getSettings().setJavaScriptEnabled(true);
  board.setWebViewClient(new WebViewClient(){public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest req){return true;}});
  board.addJavascriptInterface(new Bridge(),"LocalDesk");
  dlg.setContentView(panel);dlg.setOnDismissListener(d->{session++;board.destroy();board=null;});
  try(InputStream in=getAssets().open("board.html")){
   ByteArrayOutputStream out=new ByteArrayOutputStream();byte[] buf=new byte[8192];int n;
   while((n=in.read(buf))!=-1)out.write(buf,0,n);
   dlg.show();board.loadDataWithBaseURL("https://board.invalid/",out.toString("UTF-8"),"text/html","UTF-8",null);
  }catch(IOException ex){toast("Could not load booking map.");board=null;}
 }

 void pair(){
  screen("pair","Two voices.\nOne conversation.","Connect to the laptop’s hotspot network. Enter the details from Hotspot.bat on both phones.");
  label("Laptop IPv4 address");EditText host=field("192.168.43.120",InputType.TYPE_CLASS_PHONE);host.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_URI);host.setText(getPreferences(0).getString("ip",""));
  label("Server ID · 16 characters");EditText cert=field("ABCD 1234 ABCD 1234",InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
  label("Room PIN");EditText code=field("6 digits",InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_VARIATION_PASSWORD);
  button("Connect to laptop  →",pine,()->{
   ip=host.getText().toString().trim();finger=cert.getText().toString().replace(" ","").toUpperCase(Locale.US);pin=code.getText().toString().trim();
   if(!ip.matches("(10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])[0-9.]+")||ip.split("[.]").length!=4||!finger.matches("[A-F0-9]{16}")||!pin.matches("[0-9]{6}")){note("Check the private IP, 16-character ID and six-digit PIN.");return;}
   fullPin="";note("Checking laptop…");request("hello",obj(),v->{getPreferences(0).edit().putString("ip",ip).apply();home();},this::note);
  });
  text("Private Wi-Fi demo · No SIM call, tunnel or SMS. Microphone clips go to the laptop. Online translation and voice services may process text. Use sample information.",13,ink);
 }
 void home(){
  screen("home","How can we help?","Connected to "+ip+"  ·  Private Wi-Fi");
  Spinner l=options("I speak and hear","اردو   ·   Urdu","English");l.setSelection(lang.equals("ur")?0:1);
  Spinner g=options("Voice I hear","Female","Male");g.setSelection(voice.equals("female")?0:1);
  Runnable prefs=()->{lang=l.getSelectedItemPosition()==0?"ur":"en";voice=g.getSelectedItemPosition()==0?"female":"male";};
  CheckBox reviewToggle=new CheckBox(this);reviewToggle.setText("Review & correct speech before sending");reviewToggle.setChecked(reviewVoice);
  reviewToggle.setOnCheckedChangeListener((v,x)->{reviewVoice=x;getPreferences(0).edit().putBoolean("review",x).apply();});add(reviewToggle);
  button("Start a translated call",pine,()->{prefs.run();join();});
  Spinner business=options("Business assistant","Noor Salon","Smile Dental","Orbit Repairs");business.setSelection(Arrays.asList("salon","dental","repair").indexOf(shop));
  button("Ask the voice assistant",lime,()->{prefs.run();shop=new String[]{"salon","dental","repair"}[business.getSelectedItemPosition()];chat();});
  button("Rooms, bookings & location",pine,()->{prefs.run();shop=new String[]{"salon","dental","repair"}[business.getSelectedItemPosition()];serviceChoice=0;suggested=view="";openBoard();});
  button("Change laptop",pale,this::pair);
 }
 JSONObject obj(Object... a){
  JSONObject v=new JSONObject();try{for(int i=0;i<a.length;i+=2)v.put((String)a[i],a[i+1]);}catch(Exception ignored){}return v;
 }
 String hash(X509Certificate cert)throws Exception{
  byte[] h=MessageDigest.getInstance("SHA-256").digest(cert.getEncoded());StringBuilder s=new StringBuilder();for(byte b:h)s.append(String.format(Locale.US,"%02X",b&255));return s.toString();
 }
 JSONObject post(String op,JSONObject d)throws Exception{
  final String expected=finger,addr=ip;
  SSLContext sc=SSLContext.getInstance("TLS");
  X509TrustManager tm=new X509TrustManager(){
    public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
    public void checkClientTrusted(X509Certificate[] c,String a)throws CertificateException{throw new CertificateException();}
    public void checkServerTrusted(X509Certificate[] c,String a)throws CertificateException{
     try{String f=hash(c[0]);if(!f.startsWith(expected)||expected.length()!=16||(!fullPin.isEmpty()&&!fullPin.equals(f)))throw new CertificateException("ID mismatch");fullPin=f;}
     catch(Exception e){throw new CertificateException(e);}
    }};
  sc.init(null,new TrustManager[]{tm},null);
  HttpsURLConnection conn=(HttpsURLConnection)new URL("https://"+addr+":8844/api/"+op).openConnection(Proxy.NO_PROXY);
  conn.setSSLSocketFactory(sc.getSocketFactory());
  conn.setHostnameVerifier((h,s)->{try{return h.equals(addr)&&hash((X509Certificate)s.getPeerCertificates()[0]).equals(fullPin);}catch(Exception e){return false;}});
  conn.setConnectTimeout(4500);conn.setReadTimeout(op.equals("assistant")?35000:9000);conn.setInstanceFollowRedirects(false);
  conn.setRequestProperty("Content-Type","application/json");conn.setRequestProperty("X-Room",pin);conn.setRequestProperty("X-Device",device);
  conn.setDoOutput(true);byte[] data=d.toString().getBytes("UTF-8");conn.setFixedLengthStreamingMode(data.length);
  try{
   try(OutputStream out=conn.getOutputStream()){out.write(data);}
   int n=conn.getResponseCode();if(n!=200)throw new IOException(n==403?"Incorrect room PIN.":n==429?"Wait a minute before retrying.":"Server response "+n);
   ByteArrayOutputStream buf=new ByteArrayOutputStream();
   try(InputStream in=conn.getInputStream()){byte[] a=new byte[8192];int read;while((read=in.read(a))!=-1)buf.write(a,0,read);}
   return new JSONObject(buf.toString("UTF-8"));
  }finally{conn.disconnect();}
 }
 void request(String op,JSONObject d,Consumer<JSONObject> ok,Consumer<String> fail){
  int token=session;
  pool.execute(()->{try{JSONObject res=post(op,d);ui.post(()->{if(token!=session)return;if(res.has("error"))fail.accept(res.optString("error"));else ok.accept(res);});}
   catch(Exception e){String msg=e instanceof SSLException?"Server ID changed. Recheck the laptop.":e instanceof SocketException||e instanceof java.net.UnknownHostException||e instanceof java.net.SocketTimeoutException?"Cannot reach laptop. Check hotspot, IP and firewall.":e.getMessage();
    ui.post(()->{if(token==session)fail.accept(msg==null?"Request failed. Retry.":msg);});}});
 }
 void join(){
  screen("join","Join the call","Two places per room. Use a different demo number on each phone. You can also enter your own number.");
  label("My room number");EditText n=field("03XXXXXXXXX",InputType.TYPE_CLASS_PHONE);
  n.setText(lang.equals("ur")?"03000000001":"03000000002");
  button("Join room",pine,()->{note("Joining…");request("register",obj("lang",lang,"gender",voice,"number",n.getText().toString()),v->{
   number=v.optString("number");screen("lobby","Ready to call",number+"  ·  "+lang.toUpperCase(Locale.US));contact=label("Waiting for the second phone…");
   dial=button("Call partner",pine,()->{dial.setEnabled(false);request("dial",obj("number",peer),r->{call=r.optString("id");ringScreen(false);},s->{dial.setEnabled(true);note(s);});});
   dial.setEnabled(false);button("Leave room",pale,this::leave);polling=true;failures=0;poll();
  },this::note);});button("Back",pale,this::home);
 }
 void ringScreen(boolean incoming){
  screen("ring",incoming?"Incoming call":"Calling…",peer+" · Audio is translated through the laptop. Take turns.");
  if(incoming){
    try{ring=RingtoneManager.getRingtone(this,RingtoneManager.getDefaultUri(RingtoneManager.TYPE_RINGTONE));ring.play();}catch(Exception ignored){}
    button("Accept",pine,()->{silence();request("accept",obj("id",call),r->live(),this::note);});
  }
  button(incoming?"Decline":"Cancel",red,this::leave);
 }
 void silence(){if(ring!=null)ring.stop();ring=null;}
 void poll(){
  if(!polling)return;
  String current=ticket;
  request("poll",obj("ticket",current),r->{
   failures=0;JSONObject p=r.optJSONObject("peer");
   if(p!=null)peer=p.optString("number");
   if(mode.equals("lobby")){contact.setText(p==null?"Waiting for the second phone…":peer+" · "+p.optString("lang").toUpperCase(Locale.US));dial.setEnabled(p!=null);}
   JSONArray ev=r.optJSONArray("events");
   for(int i=0;ev!=null&&i<ev.length();i++){
    JSONObject e=ev.optJSONObject(i);if(e==null)continue;String action=e.optString("type");
    if(action.equals("ring")){call=e.optString("id");peer=e.optString("number");ringScreen(true);}
    if(!call.equals(e.optString("id")))continue;
    if(action.equals("ended")){String why=e.optString("reason");leave();note(why);return;}
    if(action.equals("accepted"))live();
    if(action.equals("relay")&&active)showReply(e.optJSONObject("data"),false);
   }
   if(!ticket.isEmpty()&&ticket.equals(r.optString("ticket"))){
    JSONObject v=r.optJSONObject("result");
    if(v!=null){ticket="";waiting=false;if(v.has("error"))problem(v.optString("error"));else showReply(v,true);}
    else note(r.optString("stage")+"…");
   }
   if(active){long sec=(SystemClock.elapsedRealtime()-joined)/1000;clock.setText(String.format(Locale.US,"%02d:%02d    •    %s",sec/60,sec%60,peer));}
   if(waiting&&!ticket.isEmpty()&&SystemClock.elapsedRealtime()-submitted>35000)problem("Translation timed out. Please try again.");
   if(polling)ui.postDelayed(this::poll,650);
  },s->{if(++failures>=3){leave();note(s);}else{note(s);ui.postDelayed(this::poll,1200);}});
 }
 void leave(){
  if(popup!=null)popup.dismiss();popup=null;boolean was=polling;session++;polling=active=waiting=playing=false;call=ticket="";generation++;silence();stopAudio();
  if(was)pool.execute(()->{try{post("leave",obj());}catch(Exception ignored){}});
  home();
 }
 void live(){
  if(active)return;
  silence();active=true;muted=false;joined=SystemClock.elapsedRealtime();
  screen("live","Live translation",lang.equals("ur")?"اردو  →  English":"English  →  اردو");clock=label(peer);
  controls();button("End call",red,this::leave);listen();
 }
 void chat(){
  screen("chat","Business assistant",shop.toUpperCase(Locale.US)+"   ·   Local demo visits only. No hospital appointments.");
  serviceChoice=0;suggested=view="";bookingAction=button("Rooms, bookings & location",pine,this::openBoard); controls();button("Back to home",pale,this::leave);note("Tap Speak and ask one question.");
 }
 void controls(){
  mic=button(active?"Mute microphone":"Speak",lime,()->{
    if(active){muted=!muted;generation++;mic.setText(muted?"Unmute":"Mute microphone");if(muted)note("Muted");else listen();}
    else if(!waiting&&!playing){generation++;listen();}
  });
  input=field("Or type a message…",InputType.TYPE_CLASS_TEXT);
  button("Send text",pine,()->{String s=input.getText().toString().trim();if(s.length()>0&&!waiting&&!playing){input.setText("");submit("text",s);}});
  button("Replay last voice",pale,()->{if(!lastText.isEmpty()&&!playing)play(lastAudio,lastText);});
  lastText="";log=new LinearLayout(this);log.setOrientation(LinearLayout.VERTICAL);add(log);
 }
 void problem(String msg){waiting=false;ticket="";note(msg);if(active)ui.postDelayed(this::listen,2200);}
 void submit(String key,String value){
  generation++;waiting=true;note("Sending to laptop…");
  JSONObject body=obj(key,value,"lang",lang,"gender",voice,"shop",shop,"android",true,"id",call);
  if(key.equals("audio")&&reviewVoice){review(body);return;}
  if(active)request("turn",body,r->{ticket=r.optString("ticket");submitted=SystemClock.elapsedRealtime();note("Recognizing…");},this::problem);
  else request("assistant",body,r->{waiting=false;showReply(r,false);},this::problem);
 }
 void showReply(JSONObject v,boolean mine){
  if(v==null||log==null)return;
  if(!active){
   serviceChoice=v.optInt("service",0);suggested=v.optString("suggested");view=v.optString("intent");
   bookingAction.setText(view.equals("location")?"View location & map":view.equals("visits")?"My visits · Cancel or remind":view.equals("schedule")?"Select a time & room":"Rooms, bookings & location");
  }
  String t=v.optString("out"),orig=v.optString("original");
  TextView a=new TextView(this);a.setText((mine?"YOU":active?"PARTNER":v.optString("source"))+"\n"+orig+"\n\n"+t+"\n");a.setTextSize(17);a.setTextColor(ink);a.setBackground(bg(mine?lime:pale,16));a.setPadding(dp(15),dp(12),dp(15),dp(10));log.addView(a,0);
  if(log.getChildCount()>12)log.removeViewAt(12);
  if(!mine){lastAudio=v.optString("audio");lastText=t;play(lastAudio,t);}else if(!playing){note("Sent");ui.postDelayed(this::listen,400);}
 }
 void stopAudio(){if(player!=null){player.release();player=null;}if(tts!=null)tts.stop();}
 void done(){if(!playing)return;playing=false;stopAudio();note(active?(muted?"Muted":"Ready"):"Tap Speak for another question.");if(active)ui.postDelayed(this::listen,550);}
 void play(String data,String text){
  generation++;stopAudio();playing=true;note("Playing voice…");
  try{
   if(data.isEmpty())throw new IOException();
   File f=File.createTempFile("play",".mp3",getCacheDir());
   try(FileOutputStream o=new FileOutputStream(f)){o.write(Base64.decode(data,Base64.DEFAULT));}
   player=new MediaPlayer();try(FileInputStream in=new FileInputStream(f)){player.setDataSource(in.getFD());}finally{f.delete();}
   player.setOnPreparedListener(p->p.start());player.setOnCompletionListener(p->done());player.setOnErrorListener((p,x,y)->{done();note("Use Replay or read the captions.");return true;});player.prepareAsync();
  }catch(Exception e){
   if(tts!=null&&tts.setLanguage(Locale.forLanguageTag(lang.equals("ur")?"ur-PK":"en-US"))>=0){
    tts.speak(text,TextToSpeech.QUEUE_FLUSH,null,"reply");ui.postDelayed(this::watchSpeech,700);
   }else{done();note("Voice unavailable. Read the caption.");}
  }
 }
 void watchSpeech(){if(!playing)return;if(tts.isSpeaking())ui.postDelayed(this::watchSpeech,250);else done();}
 void listen(){
  if(board!=null||!visible||waiting||playing||(!active&&!mode.equals("chat"))||(active&&muted))return;
  if(checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)!=0){requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO},1);return;}
  final int serial=++generation;
  note("Listening · Speak, then pause");
  pool.execute(()->record(serial));
 }
 public void onRequestPermissionsResult(int r,String[] p,int[] g){
  if(r==2){if(g.length>0&&g[0]==0)remindMe(reminderRef);else toast("Reminder permission declined.");return;}
  if(g.length>0&&g[0]==0)ui.postDelayed(this::listen,350);
  else{note("Microphone permission needed. You can type instead.");if(active){muted=true;mic.setText("Retry microphone");}}
 }
 void record(int serial){
  AudioRecord recorder=null;ByteArrayOutputStream pcm=new ByteArrayOutputStream();
  int voiced=0,quiet=0,run=0,longest=0;double ambient=100;
  try{
   int n=AudioRecord.getMinBufferSize(16000,16,2);
   recorder=new AudioRecord(MediaRecorder.AudioSource.VOICE_RECOGNITION,16000,16,2,Math.max(8192,n*2));recorder.startRecording();
   short[] a=new short[800];byte[] pre=new byte[9600];int pos=0;
   while(serial==generation&&pcm.size()<384000){
    int count=recorder.read(a,0,a.length);if(count<=0)throw new IOException();
    double sum=0;for(int j=0;j<count;j++)sum+=(double)a[j]*a[j];
    double level=Math.sqrt(sum/count);
    boolean loud=level>Math.max(370,ambient*2.7);
    if(!loud&&voiced==0)ambient=ambient*.94+level*.06;
    run=loud?run+count:0;longest=Math.max(longest,run);
    if(loud&&voiced==0){pcm.write(pre,pos,pre.length-pos);pcm.write(pre,0,pos);}
    if(loud){voiced+=count;quiet=0;}else quiet+=count;
    for(int j=0;j<count;j++){
     if(voiced>0){pcm.write(a[j]);pcm.write(a[j]>>8);}
     else{pre[pos++]=(byte)a[j];pre[pos++]=(byte)(a[j]>>8);pos%=pre.length;}
    }
    if(voiced>0&&quiet>14400){if(voiced>=4000&&longest>=1600)break;voiced=quiet=longest=run=0;pcm.reset();}
    if(voiced==0&&quiet>192000)break;
   }
  }catch(Exception e){ui.post(()->{if(serial==generation)note("Mic unavailable. Close other audio apps or type.");});return;}
  finally{if(recorder!=null)recorder.release();}
  if(serial!=generation)return;
  if(voiced<4000||longest<1600){ui.post(()->{if(serial==generation){if(active)listen();else note("No voice detected. Tap Speak again.");}});return;}
  byte[] raw=pcm.toByteArray();
  java.nio.ByteBuffer wav=java.nio.ByteBuffer.allocate(raw.length+44).order(java.nio.ByteOrder.LITTLE_ENDIAN);
  wav.put("RIFF".getBytes()).putInt(raw.length+36).put("WAVEfmt ".getBytes()).putInt(16).putShort((short)1).putShort((short)1).putInt(16000).putInt(32000).putShort((short)2).putShort((short)16).put("data".getBytes()).putInt(raw.length).put(raw);
  String encoded=Base64.encodeToString(wav.array(),Base64.NO_WRAP);
  ui.post(()->{if(serial==generation)submit("audio",encoded);});
 }
 protected void onPause(){visible=false;generation++;if(playing)done();super.onPause();}
 protected void onResume(){super.onResume();visible=true;if(active&&checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)==0)ui.postDelayed(this::listen,450);}
 public void onBackPressed(){if(mode.equals("pair")||mode.equals("home"))super.onBackPressed();else leave();}
 protected void onDestroy(){session++;generation++;polling=false;silence();stopAudio();if(tts!=null)tts.shutdown();pool.shutdownNow();super.onDestroy();}
}
