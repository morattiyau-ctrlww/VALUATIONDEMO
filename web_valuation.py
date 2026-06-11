import asyncio
import random
import uvicorn
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from copilot import CopilotClient
from copilot.session import PermissionHandler
from copilot.tools import define_tool
from copilot.generated.session_events import SessionEventType
from pydantic import BaseModel, Field

app = FastAPI()

districts = {
    "tin-hau": {"name": "天后", "avg_psf": 17000},
    "taikoo": {"name": "太古", "avg_psf": 16000},
    "causeway-bay": {"name": "銅鑼灣", "avg_psf": 19000},
    "kowloon-tong": {"name": "九龍塘", "avg_psf": 22000},
    "shatin": {"name": "沙田", "avg_psf": 13000},
}


class ValuationParams(BaseModel):
    district: str = Field(description="District name")
    sqft: int = Field(description="Area in sqft")
    bedrooms: int = Field(description="Number of bedrooms")
    age: int = Field(description="Building age in years")


@define_tool(description="Calculate HK property valuation")
async def hk_valuation(params: ValuationParams) -> dict:
    dist = districts.get(params.district.lower(), districts["kowloon-tong"])
    age_factor = max(0.5, 1.0 - max(0, params.age - 5) * 0.015)
    price = dist["avg_psf"] * params.sqft * age_factor
    return {
        "district": dist["name"],
        "estimated_value_hkd": round(price, -4),
        "estimated_psf": round(dist["avg_psf"] * age_factor),
    }


client = None
session = None


@app.on_event("startup")
async def startup():
    global client, session
    client = CopilotClient()
    await client.start()
    session = await client.create_session(
        on_permission_request=PermissionHandler.approve_all,
        streaming=True,
        tools=[hk_valuation],
    )


@app.get("/")
async def get():
    return HTMLResponse("""
    <!DOCTYPE html>
    <html>
    <head><title>HK Property Valuation</title>
    <style>
      body { font-family: 'Segoe UI', system-ui, sans-serif; max-width: 640px; margin: 30px auto; padding: 20px; background: linear-gradient(135deg, #e8f0fe 0%, #d4e4f7 100%); min-height: 100vh; }
      .header { position: relative; overflow: hidden; height: 200px; border-radius: 16px; margin-bottom: 16px; box-shadow: 0 4px 20px rgba(0,0,0,0.1); }
      .sky { width: 100%; height: 100%; }
      .sky-gradient { stop-color: #87ceeb; }
      .sky-gradient-end { stop-color: #e0f0ff; }
      .sun { animation: pulse 4s ease-in-out infinite; }
      @keyframes pulse { 0%,100% { opacity: 0.8; } 50% { opacity: 1; } }
      .cloud { animation: drift linear infinite; }
      .cloud1 { animation-duration: 25s; }
      .cloud2 { animation-duration: 35s; animation-delay: -10s; }
      .cloud3 { animation-duration: 20s; animation-delay: -5s; }
      @keyframes drift { from { transform: translateX(-250px); } to { transform: translateX(750px); } }
      .title-overlay { position: absolute; bottom: 16px; left: 20px; color: #fff; text-shadow: 2px 2px 8px rgba(0,0,0,0.5); font-size: 26px; font-weight: bold; z-index: 2; }
      .title-overlay small { font-size: 13px; font-weight: normal; display: block; opacity: 0.85; }
      .bird { animation: flap 1s ease-in-out infinite; }
      @keyframes flap { 0%,100% { d: path("M0,0 Q5,-4 10,0 Q15,-4 20,0"); } 50% { d: path("M0,0 Q5,2 10,0 Q15,2 20,0"); } }
      .ferry { animation: rock 3s ease-in-out infinite; }
      @keyframes rock { 0%,100% { transform: rotate(0deg); } 50% { transform: rotate(1deg); } }
      .water { animation: shimmer 4s ease-in-out infinite; }
      @keyframes shimmer { 0%,100% { opacity: 0.3; } 50% { opacity: 0.6; } }
      #chatbox { background: rgba(255,255,255,0.85); -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); border-radius: 16px; box-shadow: 0 8px 32px rgba(0,0,0,0.08); padding: 16px; border: 1px solid rgba(255,255,255,0.5); }
      #messages { height: 350px; overflow-y: auto; padding: 8px 4px; scroll-behavior: smooth; }
      #messages::-webkit-scrollbar { width: 6px; }
      #messages::-webkit-scrollbar-track { background: transparent; }
      #messages::-webkit-scrollbar-thumb { background: #c0c8d0; border-radius: 3px; }
      .msg-row { display: flex; align-items: flex-start; margin-bottom: 12px; animation: msgIn 0.3s ease-out; }
      @keyframes msgIn { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }
      .msg-row.user-row { justify-content: flex-end; }
      .avatar { width: 32px; height: 32px; border-radius: 50%; flex-shrink: 0; display: flex; align-items: center; justify-content: center; font-size: 16px; margin-top: 2px; }
      .avatar.user-av { background: linear-gradient(135deg, #667eea, #764ba2); margin-left: 10px; order: 1; }
      .avatar.bot-av { background: linear-gradient(135deg, #f093fb, #f5576c); margin-right: 10px; }
      .bubble { max-width: 75%; padding: 10px 14px; border-radius: 18px; font-size: 14px; line-height: 1.5; word-wrap: break-word; white-space: pre-wrap; }
      .bubble.user-bub { background: linear-gradient(135deg, #667eea, #764ba2); color: #fff; border-bottom-right-radius: 4px; }
      .bubble.bot-bub { background: #f0f4f8; color: #1a2332; border-bottom-left-radius: 4px; border: 1px solid #e0e8f0; }
      .bubble.bot-bub .label { font-size: 11px; font-weight: 600; color: #f5576c; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 2px; }
      .typing { display: flex; align-items: center; gap: 4px; padding: 12px 16px; }
      .typing span { width: 6px; height: 6px; background: #888; border-radius: 50%; animation: typingDot 1.4s infinite; }
      .typing span:nth-child(2) { animation-delay: 0.2s; }
      .typing span:nth-child(3) { animation-delay: 0.4s; }
      @keyframes typingDot { 0%,60%,100% { opacity: 0.3; } 30% { opacity: 1; } }
      .input-row { display: flex; gap: 8px; margin-top: 12px; padding-top: 12px; border-top: 1px solid #e8ecf0; }
      #input { flex: 1; padding: 12px 16px; border: 1px solid #d0d8e0; border-radius: 24px; font-size: 14px; outline: none; transition: border-color 0.2s; background: #f8fafc; }
      #input:focus { border-color: #667eea; background: #fff; }
      button { width: 44px; height: 44px; background: linear-gradient(135deg, #667eea, #764ba2); color: #fff; border: none; border-radius: 50%; cursor: pointer; font-size: 18px; display: flex; align-items: center; justify-content: center; transition: transform 0.15s, box-shadow 0.15s; flex-shrink: 0; }
      button:hover { transform: scale(1.05); box-shadow: 0 4px 12px rgba(102,126,234,0.4); }
      button:active { transform: scale(0.95); }
      .label-row { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
      .label-row span { font-size: 13px; font-weight: 600; color: #556; }
    </style></head>
    <body>
      <div class="header">
        <svg class="sky" viewBox="0 0 600 200" preserveAspectRatio="none">
          <defs>
            <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#4a90d9"/>
              <stop offset="60%" stop-color="#87ceeb"/>
              <stop offset="100%" stop-color="#c6e6f7"/>
            </linearGradient>
            <linearGradient id="waterGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#2d7ba0"/>
              <stop offset="100%" stop-color="#1a5276"/>
            </linearGradient>
            <linearGradient id="mountainGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stop-color="#4a6741"/>
              <stop offset="100%" stop-color="#2d4a2e"/>
            </linearGradient>
          </defs>
          <rect width="600" height="200" fill="url(#skyGrad)"/>

          <!-- Sun -->
          <circle cx="520" cy="40" r="22" fill="#ffe066" class="sun"/>
          <circle cx="520" cy="40" r="30" fill="#ffe066" opacity="0.15" class="sun"/>

          <!-- Clouds -->
          <g class="cloud cloud1">
            <ellipse cx="100" cy="35" rx="45" ry="16" fill="white" opacity="0.85"/>
            <ellipse cx="140" cy="28" rx="35" ry="14" fill="white" opacity="0.85"/>
            <ellipse cx="65" cy="32" rx="28" ry="12" fill="white" opacity="0.85"/>
          </g>
          <g class="cloud cloud2">
            <ellipse cx="350" cy="50" rx="40" ry="14" fill="white" opacity="0.7"/>
            <ellipse cx="385" cy="44" rx="30" ry="11" fill="white" opacity="0.7"/>
            <ellipse cx="320" cy="48" rx="22" ry="9" fill="white" opacity="0.7"/>
          </g>
          <g class="cloud cloud3">
            <ellipse cx="500" cy="55" rx="35" ry="12" fill="white" opacity="0.6"/>
            <ellipse cx="530" cy="50" rx="22" ry="9" fill="white" opacity="0.6"/>
          </g>

          <!-- Birds -->
          <g fill="none" stroke="#555" stroke-width="1.2" opacity="0.5">
            <path d="M160,60 Q165,56 170,60 Q175,56 180,60" class="bird"/>
            <path d="M190,55 Q194,52 198,55 Q202,52 206,55" class="bird"/>
            <path d="M145,65 Q149,62 153,65 Q157,62 161,65" class="bird"/>
          </g>

          <!-- Far mountains (Kowloon Peak / Victoria Peak) -->
          <polygon points="0,95 40,45 80,65 120,30 170,55 200,40 240,60 280,35 320,50 360,42 400,65 440,55 480,70 520,60 560,75 600,65 600,120 0,120" fill="url(#mountainGrad)" opacity="0.6"/>

          <!-- Near mountains -->
          <polygon points="0,110 50,75 100,90 150,65 200,80 260,60 310,78 370,70 420,85 470,72 520,82 570,70 600,80 600,125 0,125" fill="#3d5a3e" opacity="0.8"/>

          <!-- Hong Kong skyline buildings -->
          <!-- ICC (tallest) -->
          <rect x="420" y="72" width="14" height="55" fill="#2c3e50" rx="1"/>
          <rect x="422" y="68" width="10" height="6" fill="#2c3e50" rx="1"/>
          <line x1="427" y1="68" x2="427" y2="72" stroke="#fff" stroke-width="0.5"/>

          <!-- IFC -->
          <rect x="280" y="80" width="12" height="47" fill="#34495e" rx="1"/>
          <rect x="280" y="78" width="12" height="4" fill="#34495e" rx="1"/>

          <!-- Bank of China Tower -->
          <polygon points="200,82 208,82 208,88 215,88 215,82 222,82 222,127 214,127 214,100 208,100 208,127 200,127" fill="#4a6fa5"/>
          <polygon points="208,88 208,100 215,100 215,88" fill="#6b8ec4"/>

          <!-- Lippo Centre -->
          <rect x="240" y="90" width="10" height="37" fill="#5d6d7e" rx="1"/>
          <rect x="253" y="95" width="10" height="32" fill="#5d6d7e" rx="1"/>

          <!-- Central Plaza -->
          <rect x="340" y="85" width="9" height="42" fill="#4a5a6a" rx="1"/>
          <circle cx="344.5" cy="88" r="2" fill="#f1c40f" opacity="0.8"/>

          <!-- Standard building blocks (Hong Kong style) -->
          <rect x="310" y="97" width="18" height="30" fill="#7f8c8d" rx="1"/>
          <rect x="370" y="95" width="15" height="32" fill="#6c7a7a" rx="1"/>
          <rect x="388" y="100" width="12" height="27" fill="#7f8c8d" rx="1"/>
          <rect x="150" y="100" width="16" height="27" fill="#5d6d7e" rx="1"/>
          <rect x="170" y="105" width="14" height="22" fill="#6c7a7a" rx="1"/>
          <rect x="450" y="95" width="20" height="32" fill="#7f8c8d" rx="1"/>
          <rect x="475" y="104" width="14" height="23" fill="#6c7a7a" rx="1"/>
          <rect x="100" y="108" width="20" height="19" fill="#5d6d7e" rx="1"/>
          <rect x="125" y="105" width="16" height="22" fill="#7f8c8d" rx="1"/>

          <!-- Water (Victoria Harbour) -->
          <rect x="0" y="118" width="600" height="25" fill="url(#waterGrad)" opacity="0.9"/>
          <path d="M0,125 Q20,122 40,125 Q60,128 80,125 Q100,122 120,125 Q140,128 160,125 Q180,122 200,125 Q220,128 240,125 Q260,122 280,125 Q300,128 320,125 Q340,122 360,125 Q380,128 400,125 Q420,122 440,125 Q460,128 480,125 Q500,122 520,125 Q540,128 560,125 Q580,122 600,125" fill="none" stroke="#4a9bc7" stroke-width="1.5" class="water"/>
          <path d="M0,130 Q25,127 50,130 Q75,133 100,130 Q125,127 150,130 Q175,133 200,130 Q225,127 250,130 Q275,133 300,130 Q325,127 350,130 Q375,133 400,130 Q425,127 450,130 Q475,133 500,130 Q525,127 550,130 Q575,133 600,130" fill="none" stroke="#4a9bc7" stroke-width="1" class="water" style="animation-delay: 1s;"/>

          <!-- Traditional junk boat -->
          <g class="ferry" transform="translate(320, 115)">
            <path d="M-20,8 L-15,-5 L15,-5 L20,8 Z" fill="#8b4513"/>
            <rect x="-2" y="-12" width="4" height="10" fill="#a0522d"/>
            <path d="M0,-12 L0,-22 Q5,-18 10,-15 L0,-12" fill="#f5f5dc"/>
            <path d="M-25,8 L25,8" stroke="#5d4037" stroke-width="1.5"/>
            <rect x="-8" y="-3" width="3" height="0.5" fill="#fff" opacity="0.5"/>
            <rect x="5" y="-3" width="3" height="0.5" fill="#fff" opacity="0.5"/>
          </g>

          <!-- Foreground / land -->
          <rect x="0" y="135" width="600" height="65" fill="#2d5016"/>
          <path d="M0,135 Q30,130 60,135 Q90,138 120,135 Q150,130 180,135 Q210,138 240,135 Q270,130 300,135 Q330,138 360,135 Q390,130 420,135 Q450,138 480,135 Q510,130 540,135 Q570,138 600,135 L600,140 L0,140 Z" fill="#3a6b1e"/>
        </svg>
        <div class="title-overlay">🇭🇰 香港物業估價 <small>AI-powered Hong Kong property valuation</small></div>
      </div>
      <div id="chatbox">
        <div id="messages">
          <div class="msg-row">
            <div class="avatar bot-av">🤖</div>
            <div class="bubble bot-bub">
              <div class="label">Assistant</div>
              👋 Hello! Ask me about Hong Kong property valuation.<br>e.g. <i>"估值 太古 700呎 2房 15年樓"</i>
            </div>
          </div>
        </div>
        <div class="input-row">
          <input id="input" placeholder="Type your question..." />
          <button onclick="send()">➤</button>
        </div>
      </div>
      <script>
        const ws = new WebSocket("ws://localhost:8080/ws");
        let typingEl = null;
        let botBubble = null;

        ws.onmessage = (e) => {
          const div = document.getElementById("messages");
          if (e.data === "[DONE]") {
            if (typingEl) { typingEl.remove(); typingEl = null; }
            botBubble = null;
            return;
          }
          if (typingEl) { typingEl.remove(); typingEl = null; }
          if (!botBubble) {
            const row = document.createElement("div"); row.className = "msg-row";
            const av = document.createElement("div"); av.className = "avatar bot-av"; av.textContent = "🤖";
            const bubble = document.createElement("div"); bubble.className = "bubble bot-bub";
            const label = document.createElement("div"); label.className = "label"; label.textContent = "Assistant";
            bubble.appendChild(label);
            row.appendChild(av); row.appendChild(bubble);
            div.appendChild(row);
            botBubble = bubble;
          }
          botBubble.textContent += e.data;
          div.scrollTop = div.scrollHeight;
        };

        function send() {
          const input = document.getElementById("input");
          if (!input.value.trim()) return;
          const div = document.getElementById("messages");

          const row = document.createElement("div"); row.className = "msg-row user-row";
          const bubble = document.createElement("div"); bubble.className = "bubble user-bub"; bubble.textContent = input.value;
          const av = document.createElement("div"); av.className = "avatar user-av"; av.textContent = "👤";
          row.appendChild(bubble); row.appendChild(av);
          div.appendChild(row);

          const tRow = document.createElement("div"); tRow.className = "msg-row";
          const tAv = document.createElement("div"); tAv.className = "avatar bot-av"; tAv.textContent = "🤖";
          const tBubble = document.createElement("div"); tBubble.className = "bubble bot-bub";
          const typing = document.createElement("div"); typing.className = "typing";
          for (let i = 0; i < 3; i++) { const dot = document.createElement("span"); typing.appendChild(dot); }
          tBubble.appendChild(typing); tRow.appendChild(tAv); tRow.appendChild(tBubble);
          div.appendChild(tRow); typingEl = tRow;

          botBubble = null;
          ws.send(input.value); input.value = "";
          div.scrollTop = div.scrollHeight;
        }
        document.getElementById("input").addEventListener("keypress", (e) => { if (e.key === "Enter") send(); });
      </script>
    </body></html>
    """)


@app.websocket("/ws")
async def websocket(ws: WebSocket):
    await ws.accept()
    event_queue = asyncio.Queue()

    def handle_event(event):
        if event.type == SessionEventType.ASSISTANT_MESSAGE_DELTA:
            event_queue.put_nowait(event.data.delta_content)

    unsub = session.on(handle_event)

    async def send_loop():
        while True:
            content = await event_queue.get()
            await ws.send_text(content)

    send_task = asyncio.create_task(send_loop())
    try:
        while True:
            msg = await ws.receive_text()
            await session.send_and_wait(msg)
            await ws.send_text("[DONE]")
    except Exception:
        pass
    finally:
        send_task.cancel()
        unsub()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8080)
