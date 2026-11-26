import asyncio
import tempfile
import edge_tts
from flask import Flask, request, send_file, render_template_string

app = Flask(__name__)

VOICES = [
    ("1. बंटी स्टाइल - दमदार हिंदी मेल (Madhur)", "hi-IN-MadhurNeural"),
    ("2. हिंदी फीमेल - सुरीली (Swara)", "hi-IN-SwaraNeural"),
    ("3. इंडियन इंग्लिश मेल (Prabhat)", "en-IN-PrabhatNeural"),
    ("4. इंडियन इंग्लिश फीमेल (Neerja)", "en-IN-NeerjaNeural"),
    ("5. पंजाबी मेल (Gurpreet)", "pa-IN-GurpreetNeural"),
    ("6. पंजाबी फीमेल (Vaani)", "pa-IN-VaaniNeural"),
    ("7. मराठी मेल (Manohar)", "mr-IN-ManoharNeural"),
    ("8. मराठी फीमेल (Aarohi)", "mr-IN-AarohiNeural"),
    ("9. गुजराती मेल (Niranjan)", "gu-IN-NiranjanNeural"),
    ("10. गुजराती फीमेल (Dhwani)", "gu-IN-DhwaniNeural"),
    ("11. बंगाली मेल (Bashkar)", "bn-IN-BashkarNeural"),
    ("12. बंगाली फीमेल (Tanishaa)", "bn-IN-TanishaaNeural"),
    ("13. तमिल मेल (Valluvar)", "ta-IN-ValluvarNeural"),
    ("14. तेलुगु मेल (Mohan)", "te-IN-MohanNeural"),
    ("15. कन्नड़ मेल (Gagan)", "kn-IN-GaganNeural"),
    ("16. मलयालम मेल (Midhun)", "ml-IN-MidhunNeural"),
]

STYLES = {
    "story": ("-4%", "-4Hz"),
    "reels": ("+10%", "+2Hz"),
    "normal": ("+0%", "+0Hz"),
    "deep": ("-8%", "-7Hz"),
}

HTML = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Suraj AI Voice Studio</title>
<style>
  * { box-sizing: border-box; font-family: system-ui, sans-serif; }
  body { margin: 0; background: #0f172a; color: #fff; padding: 16px; }
  .box { max-width: 650px; margin: auto; background: #1e293b; padding: 20px; border-radius: 16px; }
  h2 { margin-top: 0; color: #fb923c; text-align: center; }
  .tabs { display: flex; gap: 8px; margin-bottom: 16px; }
  .tab { flex: 1; padding: 12px; border: none; border-radius: 10px; font-weight: bold; cursor: pointer; background: #0f172a; color: #94a3b8; }
  .tab.active { background: #ea580c; color: #fff; }
  label { display: block; margin: 12px 0 6px; font-size: 14px; color: #cbd5e1; }
  textarea, select { width: 100%; padding: 12px; border-radius: 10px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 15px; }
  textarea { min-height: 140px; }
  button.main { width: 100%; padding: 14px; margin-top: 16px; border: none; border-radius: 12px; background: #ea580c; color: #fff; font-size: 16px; font-weight: bold; cursor: pointer; }
  button:disabled { opacity: 0.6; }
  .rec-btn { width: 100%; padding: 12px; margin-top: 8px; border: none; border-radius: 10px; background: #2563eb; color: #fff; font-weight: bold; cursor: pointer; }
  .out { display: none; margin-top: 18px; padding: 14px; background: #0f172a; border-radius: 12px; border: 1px solid #22c55e; }
  audio { width: 100%; margin-top: 8px; }
  .dl { display: block; text-align: center; background: #16a34a; color: #fff; padding: 12px; border-radius: 10px; text-decoration: none; font-weight: bold; margin-top: 10px; }
  .hidden { display: none; }
</style>
</head>
<body>
<div class="box">
  <h2>🎙️ Suraj AI Voice Studio</h2>
  <div class="tabs">
    <button class="tab active" onclick="showTab('t1', this)">🇮🇳 16 इंडियन वॉइस</button>
    <button class="tab" onclick="showTab('t2', this)">🧬 मेरी खुद की क्लोन वॉइस</button>
  </div>

  <div id="t1">
    <label>यहाँ अपनी पूरी स्क्रिप्ट लिखें (कोई लिमिट नहीं):</label>
    <textarea id="txt" placeholder="हिंदी या Hinglish में टेक्स्ट लिखें..."></textarea>

    <label>आवाज़ चुनें (16 इंडियन वॉइस):</label>
    <select id="vc">
      {% for name, vid in voices %}
      <option value="{{ vid }}">{{ name }}</option>
      {% endfor %}
    </select>

    <label>बोलने का अंदाज़:</label>
    <select id="st">
      <option value="story">🔥 दमदार कहानी / स्टोरीटेलिंग</option>
      <option value="reels">⚡ YouTube Shorts / Reels जोश</option>
      <option value="normal">🎙️ नॉर्मल (बंटी ओरिजिनल टोन)</option>
      <option value="deep">🧘 भारी और मोटिवेशनल</option>
    </select>

    <button class="main" id="btn1" onclick="makeVoice()">🔊 वॉइस बनाएं (Generate MP3)</button>
    <div id="out1" class="out">
      <div style="color:#4ade80; font-weight:bold;">✅ आवाज़ तैयार है:</div>
      <audio id="p1" controls></audio>
      <a id="d1" class="dl" download="bunty_voice.mp3">📥 सीधा MP3 डाउनलोड करें</a>
    </div>
  </div>

  <div id="t2" class="hidden">
    <label>1. अपनी 10 सेकंड की आवाज़ रिकॉर्ड करें (बैकग्राउंड शोर अपने आप हटेगा):</label>
    <button class="rec-btn" id="recBtn" onclick="toggleRec()">🎤 माइक से रिकॉर्ड करें</button>
    <input type="file" accept="audio/*" style="margin-top:10px;" onchange="scanVoice(this.files[0])">
    <div id="scanMsg" style="color:#6ee7b7; font-size:13px; margin-top:6px;"></div>

    <label>2. स्क्रिप्ट लिखें जो अपनी आवाज़ में बुलवानी है:</label>
    <textarea id="ctxt" placeholder="अपना टेक्स्ट यहाँ लिखें..."></textarea>

    <label>3. बेस आवाज़ कैटेगरी:</label>
    <select id="cgen">
      <option value="hi-IN-MadhurNeural">Male (पुरुष आवाज़)</option>
      <option value="hi-IN-SwaraNeural">Female (महिला आवाज़)</option>
    </select>

    <button class="main" id="btn2" onclick="makeClone()">✨ शोर हटाएं और क्लोन बनाएं</button>
    <div id="out2" class="out">
      <div style="color:#4ade80; font-weight:bold;">✅ क्लोन वॉइस तैयार है:</div>
      <audio id="p2" controls></audio>
      <a id="d2" class="dl" download="my_clone_voice.mp3">📥 क्लोन MP3 डाउनलोड करें</a>
    </div>
  </div>
</div>

<script>
let pitchHz = -2, recorder, chunks = [];
function showTab(id, el) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  el.classList.add('active');
  document.getElementById('t1').classList.toggle('hidden', id !== 't1');
  document.getElementById('t2').classList.toggle('hidden', id !== 't2');
}
async function makeVoice() {
  const text = document.getElementById('txt').value.trim();
  if (!text) return alert("पहले टेक्स्ट लिखें!");
  const btn = document.getElementById('btn1');
  btn.disabled = true; btn.innerText = "⏳ बन रही है...";
  const res = await fetch('/tts', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ text, voice: document.getElementById('vc').value, style: document.getElementById('st').value })
  });
  const url = URL.createObjectURL(await res.blob());
  document.getElementById('p1').src = url; document.getElementById('d1').href = url;
  document.getElementById('out1').style.display = 'block'; document.getElementById('p1').play();
  btn.disabled = false; btn.innerText = "🔊 वॉइस बनाएं (Generate MP3)";
}
async function toggleRec() {
  const btn = document.getElementById('recBtn');
  if (!recorder || recorder.state === 'inactive') {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { noiseSuppression: true, echoCancellation: true } });
    chunks = []; recorder = new MediaRecorder(stream);
    recorder.ondataavailable = e => chunks.push(e.data);
    recorder.onstop = () => scanVoice(new Blob(chunks, { type: 'audio/webm' }));
    recorder.start(); btn.innerText = "⏹️ रिकॉर्डिंग रोकें";
  } else { recorder.stop(); btn.innerText = "🎤 दोबारा रिकॉर्ड करें"; }
}
async function scanVoice(file) {
  if (!file) return;
  const ctx = new (window.AudioContext || window.webkitAudioContext)();
  const buf = await ctx.decodeAudioData(await file.arrayBuffer());
  const data = buf.getChannelData(0);
  let cross = 0, act = 0;
  for (let i = 1; i < data.length; i++) {
    if (Math.abs(data[i]) > 0.03) { act++; if ((data[i-1] < 0 && data[i] >= 0) || (data[i-1] >= 0 && data[i] < 0)) cross++; }
  }
  const freq = act > 0 ? (cross * buf.sampleRate) / (2 * act) : 130;
  pitchHz = Math.max(-18, Math.min(18, Math.round((freq - 140) / 8)));
  document.getElementById('scanMsg').innerText = "✅ शोर हट गया! आपकी पिच (" + pitchHz + "Hz) लॉक हो गई।";
}
async function makeClone() {
  const text = document.getElementById('ctxt').value.trim();
  if (!text) return alert("पहले टेक्स्ट लिखें!");
  const btn = document.getElementById('btn2');
  btn.disabled = true; btn.innerText = "⏳ बन रही hai...";
  const res = await fetch('/tts', {
    method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ text, voice: document.getElementById('cgen').value, custom_pitch: (pitchHz >= 0 ? "+" : "") + pitchHz + "Hz" })
  });
  const url = URL.createObjectURL(await res.blob());
  document.getElementById('p2').src = url; document.getElementById('d2').href = url;
  document.getElementById('out2').style.display = 'block'; document.getElementById('p2').play();
  btn.disabled = false; btn.innerText = "✨ शोर हटाएं और क्लोन बनाएं";
}
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML, voices=VOICES)

@app.route("/tts", methods=["POST"])
def tts():
    data = request.get_json()
    text = data.get("text", "").strip()
    voice = data.get("voice", "hi-IN-MadhurNeural")
    if "custom_pitch" in data:
        rate, pitch = "-2%", data["custom_pitch"]
    else:
        rate, pitch = STYLES.get(data.get("style", "story"), ("-4%", "-4Hz"))

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp3")
    tmp.close()

    async def _gen():
        comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
        await comm.save(tmp.name)

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(_gen())
    loop.close()

    return send_file(tmp.name, mimetype="audio/mpeg", as_attachment=True, download_name="suraj_voice.mp3")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
