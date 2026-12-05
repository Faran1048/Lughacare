"""LughaCare chat server.

A WhatsApp-style chat room where every person writes or speaks in their own
language and every other person receives the message in theirs.

create_app(transcribe_fn, translate_fn, speak_fn) builds the FastAPI app:
  transcribe_fn(path, lang)                 -> text
  translate_fn(text, src, tgt, style)       -> text      (style: "casual" | "literal")
  speak_fn(text, lang, gender)              -> path of an .mp3 file
"""
import asyncio
import base64
import json
import os
import sqlite3
import tempfile
import threading
import time

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

LANG_NAMES = {"de": "German", "en": "English", "ur": "Urdu"}

PAGE_HTML = """<!doctype html>
<html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LughaCare Chat</title>
<style>
  :root { color-scheme: dark; }
  body { font-family: system-ui, sans-serif; margin: 0; background: #0b141a; color: #e9edef; }
  .wrap { max-width: 560px; margin: 0 auto; padding: 16px; }
  h2 { margin: 8px 0 16px; }
  label { display: block; margin: 10px 0 4px; font-size: 13px; color: #8696a0; }
  input, select, button { font-size: 16px; padding: 10px; border-radius: 8px; border: 1px solid #2a3942;
                          background: #202c33; color: #e9edef; width: 100%; box-sizing: border-box; }
  button { background: #00a884; border: none; color: #fff; cursor: pointer; margin-top: 14px; }
  #msgs { height: 60vh; overflow-y: auto; padding: 8px; background: #0f1d24; border-radius: 10px; }
  .b { max-width: 82%; margin: 6px 0; padding: 8px 12px; border-radius: 10px; background: #202c33; width: fit-content; }
  .b.me { background: #005c4b; margin-left: auto; }
  .who { font-size: 12px; color: #53bdeb; margin-bottom: 2px; }
  .txt { font-size: 16px; white-space: pre-wrap; }
  .orig { font-size: 12px; color: #8696a0; margin-top: 4px; white-space: pre-wrap; }
  .sys { text-align: center; font-size: 12px; color: #8696a0; margin: 8px 0; }
  audio { margin-top: 6px; height: 34px; max-width: 100%; }
  .row { display: flex; gap: 8px; margin-top: 8px; }
  .row button { margin-top: 0; width: auto; }
  #voice.rec { background: #d93025; }
</style></head>
<body><div class="wrap">
<h2>LughaCare Chat</h2>
<div id="join">
  <label>Your name</label><input id="name" placeholder="Ali">
  <label>Your language</label>
  <select id="lang"><option value="en">English</option><option value="de">German</option><option value="ur">Urdu</option></select>
  <label>Room (share this with your friend)</label><input id="room" value="demo">
  <label>Translation style</label>
  <select id="style"><option value="casual">Casual (like a friend)</option><option value="literal">Literal</option></select>
  <label>Voice of my translated voice notes</label>
  <select id="gender"><option>Female</option><option>Male</option></select>
  <button id="go">Join chat</button>
</div>
<div id="chat" style="display:none">
  <div id="msgs"></div>
  <div class="row">
    <input id="text" placeholder="Type a message, in your own language">
    <button id="send">Send</button>
  </div>
  <button id="voice">Hold to record a voice note</button>
</div>
<script>
const $ = id => document.getElementById(id);
let ws, rec, chunks = [], stream = null;

$("go").onclick = () => {
  const q = new URLSearchParams({name: $("name").value || "Guest", lang: $("lang").value,
    room: $("room").value || "demo", style: $("style").value, gender: $("gender").value});
  ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/ws?" + q);
  ws.onopen = () => { $("join").style.display = "none"; $("chat").style.display = "block"; };
  ws.onmessage = e => show(JSON.parse(e.data));
  ws.onclose = () => sys("Disconnected. Reload the page to join again.");
};

function sys(t) {
  const d = document.createElement("div"); d.className = "sys"; d.textContent = t;
  $("msgs").appendChild(d); $("msgs").scrollTop = 1e9;
}

function show(m) {
  if (m.type === "system") return sys(m.text);
  if (m.type !== "msg") return;
  const d = document.createElement("div"); d.className = "b" + (m.mine ? " me" : "");
  const w = document.createElement("div"); w.className = "who"; w.textContent = m.from + (m.kind === "voice" ? "  (voice note)" : "");
  const t = document.createElement("div"); t.className = "txt"; t.textContent = m.text;
  d.append(w, t);
  if (m.text !== m.original) {
    const o = document.createElement("div"); o.className = "orig"; o.textContent = "Original: " + m.original; d.appendChild(o);
  }
  if (m.audio) {
    const a = document.createElement("audio"); a.controls = true;
    a.src = "data:" + m.mime + ";base64," + m.audio; d.appendChild(a);
    if (!m.mine) { try { a.play().catch(() => {}); } catch (e) {} }
  }
  $("msgs").appendChild(d); $("msgs").scrollTop = 1e9;
}

function sendText() {
  const v = $("text").value.trim();
  if (!v || !ws || ws.readyState !== 1) return;
  ws.send(JSON.stringify({type: "text", text: v}));
  $("text").value = "";
}
$("send").onclick = sendText;
$("text").addEventListener("keydown", e => { if (e.key === "Enter") sendText(); });

async function startRec() {
  try { stream = await navigator.mediaDevices.getUserMedia({audio: true}); }
  catch (e) { sys("Microphone blocked. Allow it in the browser (lock icon), then reload."); return; }
  chunks = []; rec = new MediaRecorder(stream);
  rec.ondataavailable = e => chunks.push(e.data);
  rec.onstop = () => {
    stream.getTracks().forEach(t => t.stop());
    const blob = new Blob(chunks, {type: rec.mimeType});
    const r = new FileReader();
    r.onload = () => ws.send(JSON.stringify({type: "voice", mime: rec.mimeType, audio: r.result.split(",")[1]}));
    r.readAsDataURL(blob);
  };
  rec.start(); $("voice").classList.add("rec"); $("voice").textContent = "Recording... release to send";
}
function stopRec() {
  if (rec && rec.state === "recording") rec.stop();
  $("voice").classList.remove("rec"); $("voice").textContent = "Hold to record a voice note";
}
$("voice").addEventListener("pointerdown", startRec);
$("voice").addEventListener("pointerup", stopRec);
$("voice").addEventListener("pointerleave", stopRec);
</script></div></body></html>
"""


def create_app(transcribe_fn, translate_fn, speak_fn, db_path="chat.db"):
    app = FastAPI()
    rooms = {}  # room name -> {websocket: {"name", "lang", "gender", "style"}}
    db = sqlite3.connect(db_path, check_same_thread=False)
    db_lock = threading.Lock()
    with db_lock:
        db.execute(
            "CREATE TABLE IF NOT EXISTS messages("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, room TEXT, sender TEXT, "
            "src_lang TEXT, kind TEXT, original TEXT, translations TEXT, seconds REAL)")
        db.commit()
    gpu_lock = asyncio.Lock()  # one model call at a time on the GPU

    async def safe_send(ws, payload):
        try:
            await ws.send_json(payload)
            return True
        except Exception:
            return False

    async def send_all(room, payload):
        for w in list(rooms.get(room, {})):
            if not await safe_send(w, payload):
                rooms[room].pop(w, None)

    def read_and_delete(path):
        try:
            with open(path, "rb") as f:
                return base64.b64encode(f.read()).decode()
        finally:
            try:
                os.remove(path)
            except OSError:
                pass

    async def handle(ws, room, data):
        me = rooms[room][ws]
        t0 = time.time()
        kind = data.get("type")
        orig_audio, orig_mime = None, None
        if kind == "voice":
            orig_audio = data.get("audio", "")
            orig_mime = data.get("mime", "audio/webm")
            suffix = (".webm" if "webm" in orig_mime else ".ogg" if "ogg" in orig_mime
                      else ".mp4" if "mp4" in orig_mime else ".wav")
            fd, path = tempfile.mkstemp(suffix=suffix)
            with os.fdopen(fd, "wb") as f:
                f.write(base64.b64decode(orig_audio))
            try:
                async with gpu_lock:
                    text = await asyncio.to_thread(transcribe_fn, path, me["lang"])
            finally:
                try:
                    os.remove(path)
                except OSError:
                    pass
        elif kind == "text":
            text = (data.get("text") or "").strip()
        else:
            return
        text = (text or "").strip()
        if not text:
            await safe_send(ws, {"type": "system", "text": "(could not hear anything, try again)"})
            return

        targets = {m["lang"] for m in rooms[room].values() if m["lang"] != me["lang"]}
        translations, audios = {}, {}
        for tl in targets:
            async with gpu_lock:
                translations[tl] = await asyncio.to_thread(
                    translate_fn, text, me["lang"], tl, me["style"])
                if kind == "voice":
                    path = await asyncio.to_thread(speak_fn, translations[tl], tl, me["gender"])
                    audios[tl] = read_and_delete(path)

        for w, m in list(rooms[room].items()):
            payload = {"type": "msg", "from": me["name"], "src_lang": me["lang"], "kind": kind,
                       "original": text, "mine": w is ws}
            if m["lang"] == me["lang"]:
                payload["text"] = text
                if orig_audio:
                    payload["audio"], payload["mime"] = orig_audio, orig_mime
            else:
                payload["text"] = translations[m["lang"]]
                if m["lang"] in audios:
                    payload["audio"], payload["mime"] = audios[m["lang"]], "audio/mpeg"
            await safe_send(w, payload)

        with db_lock:
            db.execute(
                "INSERT INTO messages(ts, room, sender, src_lang, kind, original, translations, seconds) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (time.time(), room, me["name"], me["lang"], kind, text,
                 json.dumps(translations, ensure_ascii=False), time.time() - t0))
            db.commit()

    @app.get("/", response_class=HTMLResponse)
    def home():
        return PAGE_HTML

    @app.get("/history")
    def history(room: str = "demo", limit: int = 50):
        with db_lock:
            rows = db.execute(
                "SELECT ts, sender, src_lang, kind, original, translations, seconds "
                "FROM messages WHERE room=? ORDER BY id DESC LIMIT ?", (room, limit)).fetchall()
        return [{"ts": r[0], "sender": r[1], "src_lang": r[2], "kind": r[3],
                 "original": r[4], "translations": json.loads(r[5]), "seconds": round(r[6], 2)}
                for r in rows]

    @app.websocket("/ws")
    async def ws_endpoint(ws: WebSocket, name: str = "Guest", lang: str = "en",
                          room: str = "demo", style: str = "casual", gender: str = "Female"):
        await ws.accept()
        if lang not in LANG_NAMES:
            lang = "en"
        if style not in ("casual", "literal"):
            style = "casual"
        if gender not in ("Female", "Male"):
            gender = "Female"
        rooms.setdefault(room, {})[ws] = {"name": name[:30], "lang": lang, "gender": gender, "style": style}
        await send_all(room, {"type": "system", "text": f"{name[:30]} joined ({LANG_NAMES[lang]})"})
        try:
            while True:
                raw = await ws.receive_text()
                try:
                    data = json.loads(raw)
                except ValueError:
                    continue
                try:
                    await handle(ws, room, data)
                except Exception as e:  # keep the chat alive if one message fails
                    await safe_send(ws, {"type": "system", "text": f"(error: {type(e).__name__})"})
        except WebSocketDisconnect:
            pass
        finally:
            rooms.get(room, {}).pop(ws, None)
            await send_all(room, {"type": "system", "text": f"{name[:30]} left"})

    return app
