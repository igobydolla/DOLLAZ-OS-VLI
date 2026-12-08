#!/usr/bin/env python3
"""Local-only VLI vertical slice. No paid endpoints, no automatic outreach."""
import json, os, pathlib, secrets, subprocess, threading, urllib.request, uuid, shutil
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
ROOT=pathlib.Path(os.environ.get("VLI_WORKSPACE",os.getcwd())).resolve()
HOME=pathlib.Path.home()/".dollaz-vli"
HOME.mkdir(mode=0o700,exist_ok=True)
TOKEN=secrets.token_urlsafe(32)
CHAT_LOCK=threading.Lock()
LOCK=threading.RLock()
JOBS={}
HISTORY=HOME/"conversation.json"
MODEL=os.environ.get("VLI_MODEL","qwen3:4b")
def history():
    try:return json.loads(HISTORY.read_text())
    except (OSError,ValueError):return []
def save(rows):
    p=HOME/"conversation.tmp"
    p.write_text(json.dumps(rows[-100:]))
    p.chmod(0o600)
    p.replace(HISTORY)
def chat(prompt):
    with CHAT_LOCK: return chat_serial(prompt)
def chat_serial(prompt):
    with LOCK: rows=history()
    messages=[{"role":"system","content":"You are VLI, a concise conversational assistant. Discuss goals and help plan revenue-generating work. Never claim to execute tasks or confirm payment. Actual execution is separately authorized."}]+rows[-16:]+[{"role":"user","content":prompt}]
    req=urllib.request.Request("http://127.0.0.1:11434/api/chat",data=json.dumps({"model":MODEL,"messages":messages,"stream":False,"think":False}).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=120) as f: answer=json.load(f)["message"]["content"]
    with LOCK: save(history()+[{"role":"user","content":prompt},{"role":"assistant","content":answer}])
    return answer
def run(job,prompt):
    try:
        executable=shutil.which("opencode") or str(pathlib.Path.home()/".opencode/bin/opencode")
        if not pathlib.Path(executable).is_file(): raise RuntimeError("OpenCode not installed")
        model=os.environ.get("VLI_EXEC_MODEL","ollama/qwen3:4b")
        # The project is explicitly selected by the operator, never by model output.
        result=subprocess.run([executable,"run","-m",model,"Work only in this project. Do not deploy, spend money, contact buyers, access credentials or make destructive changes. "+prompt],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=600)
        with LOCK:JOBS[job].update(status="completed" if result.returncode==0 else "failed",output=result.stdout[-16000:],exit_code=result.returncode)
    except Exception as e:
        with LOCK:JOBS[job].update(status="failed",output=str(e))
HTML=r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DOLLAZ.OS</title><style>
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 50% 0,#202936,#090a0d 55%);color:#f0f1f3;font:16px system-ui;min-height:100vh}main{max-width:760px;margin:auto;padding:32px 22px}header{display:flex;justify-content:space-between;align-items:center;font-size:12px;letter-spacing:2px}small{color:#a6aab3}h1{font-size:clamp(34px,7vw,58px);letter-spacing:-2px;margin:32px 0 12px}.orb{width:128px;height:128px;margin:38px auto;border-radius:50%;background:radial-gradient(circle at 32% 24%,#f2f6ff,#77869d 24%,#202735 60%,#080a0f 80%);box-shadow:0 0 48px #77869d44;transition:transform .25s}.orb.active{animation:pulse 1.2s ease-in-out infinite alternate}@keyframes pulse{to{transform:scale(1.12)}}@media(prefers-reduced-motion:reduce){.orb.active{animation:none}}section{border:1px solid #333842;border-radius:18px;padding:18px;margin:14px 0;background:#101217}button,input,textarea{font:inherit}button{border:1px solid #414752;border-radius:12px;background:#20242b;color:white;padding:13px 16px;cursor:pointer}button.primary{background:#f0f1f3;color:#101217;font-weight:650}button:disabled{opacity:.5}textarea{width:100%;resize:vertical;border:1px solid #414752;border-radius:12px;padding:14px;color:white;background:#0b0d11;min-height:84px}input{width:100%;padding:12px;background:#0b0d11;color:white;border:1px solid #414752;border-radius:12px}.row{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px system-ui;color:#d4d8df}#transcript{max-height:35vh;overflow:auto}.msg{white-space:pre-wrap;margin:12px 0;line-height:1.5}.label{font-size:11px;letter-spacing:2px;color:#aab1bd}.hidden{display:none}</style><main><header><b>DOLLAZ.OS / VLI</b><small id="status">Local workspace</small></header><div class="orb" id="orb"></div><h1>Think out loud.</h1><p>One conversation. Real work. Verified results.</p><section id="setup"><div class="label">01 / CONNECT</div><p>Enter the session token printed by your VLI server. The workspace is fixed when the server starts.</p><input id="token" type="password" autocomplete="off" placeholder="Session token"><div class="row"><button class="primary" id="connect">Connect workspace</button></div></section><div id="workspace" class="hidden"><section><div class="label">CONVERSATION</div><div id="transcript" aria-live="polite"></div><textarea id="prompt" placeholder="What are we doing today?"></textarea><div class="row"><button id="mic">Speak</button><button id="send" class="primary">Discuss</button><button id="execute">Authorize task</button><button id="stop">Stop audio</button></div></section><section><div class="label">COMMERCIAL OBJECTIVE</div><p>Find a qualified buyer → agree scope → funded milestone → verified payment.</p><small>Funding is not confirmed by this application. No external messages or payments are sent.</small><div class="row"><button id="buyer">Plan next buyer action</button></div></section><section><div class="label">EXECUTION / LIVE RESULTS</div><div id="jobs" aria-live="polite">No jobs yet.</div></section></div><p id="error" role="status"></p></main><script>
const $=id=>document.getElementById(id);let token="",recognition=null;const api=async(path,body)=>{let r=await fetch(path,{method:body===undefined?"GET":"POST",headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body)});let data=await r.json();if(!r.ok)throw Error(data.error||"Request failed");return data};function err(e){$("error").textContent=e.message}function add(role,text){let d=document.createElement("div");d.className="msg";d.textContent=role+": "+text;$("transcript").append(d);d.scrollIntoView({block:"nearest"})}function speak(text){if(!("speechSynthesis" in window))return; speechSynthesis.cancel();let u=new SpeechSynthesisUtterance(text);u.onstart=()=>$("orb").classList.add("active");u.onend=u.onerror=()=>$("orb").classList.remove("active");speechSynthesis.speak(u)}$("connect").onclick=async()=>{try{token=$("token").value;let data=await api("/api/state");$("status").textContent=data.workspace;$("setup").classList.add("hidden");$("workspace").classList.remove("hidden");for(let m of data.history)add(m.role,m.content);poll()}catch(e){err(e)}};$("send").onclick=async()=>{let p=$("prompt").value.trim();if(!p)return;$("prompt").value="";add("You",p);$("send").disabled=true;try{let d=await api("/api/chat",{prompt:p});add("VLI",d.answer);speak(d.answer)}catch(e){err(e)}finally{$("send").disabled=false}};$("execute").onclick=async()=>{let p=$("prompt").value.trim();if(!p||!confirm("Authorize OpenCode to modify the selected workspace? "+p))return;try{await api("/api/jobs",{prompt:p});$("prompt").value="";poll()}catch(e){err(e)}};$("mic").onclick=()=>{let R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R){err(Error("Speech recognition unavailable here. Type instead."));return}speechSynthesis.cancel();if(recognition)recognition.abort();recognition=new R();recognition.onresult=e=>{$("prompt").value=e.results[0][0].transcript};recognition.onerror=e=>err(Error(e.error));recognition.start()};$("stop").onclick=()=>{speechSynthesis.cancel();$("orb").classList.remove("active")};$("buyer").onclick=()=>{$("prompt").value="Help me identify the next action to obtain a qualified funded buyer. Separate verified evidence from assumptions; draft only.";$("send").click()};async function poll(){try{let d=await api("/api/state");let box=$("jobs");box.replaceChildren();for(let j of d.jobs){let p=document.createElement("pre");p.textContent=j.status+" | "+j.prompt+"\n"+j.output;box.append(p)}if(!d.jobs.length)box.textContent="No jobs yet."}catch(e){err(e)}}setInterval(()=>{if(token)poll()},2500);
</script></html>"""
class Handler(BaseHTTPRequestHandler):
    def reply(self,obj,status=200):
        data=json.dumps(obj).encode();self.send_response(status);self.send_header("Content-Type","application/json");self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(data)
    def auth(self):
        if not secrets.compare_digest(self.headers.get("Authorization",""),"Bearer "+TOKEN):
            self.reply({"error":"Invalid session token"},401);return False
        return True
    def do_GET(self):
        if urlparse(self.path).path=="/":
            self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(HTML.encode());return
        if not self.auth():return
        if urlparse(self.path).path=="/api/health":
            self.reply({"model":MODEL,"workspace":ROOT.name,"execution_enabled":bool(os.environ.get("VLI_WORKSPACE")),"opencode_installed":bool(shutil.which("opencode") or (pathlib.Path.home()/".opencode/bin/opencode").is_file())});return
        if urlparse(self.path).path=="/api/state":
            with LOCK:self.reply({"workspace":ROOT.name,"history":history(),"jobs":list(JOBS.values())})
        else:self.reply({"error":"Not found"},404)
    def do_POST(self):
        if not self.auth():return
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=16000:raise ValueError("Invalid request size")
            prompt=json.loads(self.rfile.read(n))["prompt"].strip()
            if not prompt or len(prompt)>8000:raise ValueError("Invalid prompt")
            if self.path=="/api/chat":self.reply({"answer":chat(prompt)})
            elif self.path=="/api/jobs":
                if not os.environ.get("VLI_WORKSPACE") or not (ROOT/".git").exists():raise ValueError("Select a Git workspace using VLI_WORKSPACE")
                with LOCK:
                    if any(j["status"]=="running" for j in JOBS.values()):raise ValueError("A task is already running")
                    job=uuid.uuid4().hex;JOBS[job]={"id":job,"prompt":prompt,"status":"running","output":""}
                threading.Thread(target=run,args=(job,prompt),daemon=True).start();self.reply({"id":job},202)
            else:self.reply({"error":"Not found"},404)
        except Exception as e:self.reply({"error":str(e)},400)
if __name__=="__main__":
    print("DOLLAZ.OS http://127.0.0.1:8765",flush=True)
    print("Session token:",TOKEN,flush=True)
    ThreadingHTTPServer(("127.0.0.1",8765),Handler).serve_forever()
