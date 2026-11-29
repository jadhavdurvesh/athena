const form=document.getElementById("chat-form");
const input=document.getElementById("prompt");
const sendButton=document.getElementById("send");
const messagesEl=document.getElementById("messages");
const newChatButton=document.getElementById("new-chat");
const themeToggle=document.getElementById("theme-toggle");
const themeGlyph=document.getElementById("theme-glyph");
const STORAGE_KEY="athena-chat-v2";
const THEME_KEY="athena-theme";
let history=[];let busy=false;

function setTheme(theme){document.documentElement.dataset.theme=theme;themeGlyph.textContent=theme==="dark"?"☼":"☾";document.querySelector('meta[name="theme-color"]').content=theme==="dark"?"#171816":"#f4f1e9";try{localStorage.setItem(THEME_KEY,theme)}catch(_){}}
function saveHistory(){try{localStorage.setItem(STORAGE_KEY,JSON.stringify(history.slice(-30)))}catch(_){}}
function loadHistory(){try{const saved=JSON.parse(localStorage.getItem(STORAGE_KEY)||"[]");if(Array.isArray(saved))history=saved.filter(x=>x&&["user","assistant"].includes(x.role)&&typeof x.content==="string").slice(-30)}catch(_){history=[]}}
function markdownToHtml(text){if(!window.marked||!window.DOMPurify)return null;const raw=window.marked.parse(text,{gfm:true,breaks:true});return window.DOMPurify.sanitize(raw,{USE_PROFILES:{html:true}})}
function renderMessage(role,content,extraClass=""){
 const welcome=document.getElementById("welcome");if(welcome)welcome.remove();
 const row=document.createElement("div");row.className=`message ${role} ${extraClass}`.trim();
 const avatar=document.createElement("div");avatar.className="avatar";avatar.textContent=role==="user"?"YOU":"Α";
 const body=document.createElement("div");body.className="message-body";
 const html=role==="assistant"&&!extraClass?markdownToHtml(content):null;
 if(html!==null){body.innerHTML=html;body.querySelectorAll("pre code").forEach(block=>{if(window.hljs)window.hljs.highlightElement(block)});body.querySelectorAll("a").forEach(a=>{a.target="_blank";a.rel="noopener noreferrer"})}else body.textContent=content;
 row.append(avatar,body);messagesEl.appendChild(row);
 if(role==="assistant"&&!extraClass){const actions=document.createElement("div");actions.className="message-actions";const copy=document.createElement("button");copy.className="copy-button";copy.type="button";copy.textContent="Copy response";copy.addEventListener("click",async()=>{try{await navigator.clipboard.writeText(content);copy.textContent="Copied"}catch(_){copy.textContent="Copy unavailable"}setTimeout(()=>copy.textContent="Copy response",1400)});actions.appendChild(copy);messagesEl.appendChild(actions)}
 messagesEl.scrollTop=messagesEl.scrollHeight;return row;
}
function showWelcomeIfEmpty(){if(messagesEl.children.length)return;messagesEl.innerHTML=`<div id="welcome" class="welcome"><div class="welcome-crest"><span>Α</span><i></i></div><div class="eyebrow">A QUIETER KIND OF INTELLIGENCE</div><h1>Good to have you here.</h1><p>Ask freely. Explore deeply. Let curiosity lead.</p><div class="suggestions"><button class="suggestion" data-prompt="Calculate 125 multiplied by 48."><span class="suggestion-icon">⌗</span><span><b>Make a calculation</b><small>125 × 48</small></span><span class="suggestion-arrow">↗</span></button><button class="suggestion" data-prompt="What time is it right now in India?"><span class="suggestion-icon">◷</span><span><b>Ask the time</b><small>Current local time</small></span><span class="suggestion-arrow">↗</span></button><button class="suggestion" data-prompt="Explain how an AI agent uses tools."><span class="suggestion-icon">✧</span><span><b>Explore an idea</b><small>How AI agents work</small></span><span class="suggestion-arrow">↗</span></button></div></div>`}
function renderHistory(){messagesEl.innerHTML="";if(!history.length){showWelcomeIfEmpty();return}history.forEach(x=>renderMessage(x.role,x.content))}
async function sendMessage(text){if(busy||!text.trim())return;busy=true;sendButton.disabled=true;input.disabled=true;const clean=text.trim();history.push({role:"user",content:clean});history=history.slice(-30);renderMessage("user",clean);saveHistory();const typing=renderMessage("assistant","ATHENA is thinking…","typing");
 try{const response=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({messages:history})});const data=await response.json();typing.remove();if(!response.ok){renderMessage("assistant",data.error||"The request failed.","error");history.pop();saveHistory()}else{history.push({role:"assistant",content:data.reply});history=history.slice(-30);renderMessage("assistant",data.reply);saveHistory()}}
 catch(_){typing.remove();renderMessage("assistant","Could not reach ATHENA's server. Check your connection and try again.","error");history.pop();saveHistory()}
 finally{busy=false;sendButton.disabled=false;input.disabled=false;input.focus()}}
form.addEventListener("submit",event=>{event.preventDefault();const message=input.value;input.value="";input.style.height="auto";sendMessage(message)});
input.addEventListener("input",()=>{input.style.height="auto";input.style.height=Math.min(input.scrollHeight,180)+"px"});
input.addEventListener("keydown",event=>{if(event.key==="Enter"&&!event.shiftKey){event.preventDefault();form.requestSubmit()}});
messagesEl.addEventListener("click",event=>{const button=event.target.closest("[data-prompt]");if(button)sendMessage(button.dataset.prompt)});
newChatButton.addEventListener("click",()=>{history=[];saveHistory();renderHistory();input.focus()});
themeToggle.addEventListener("click",()=>setTheme(document.documentElement.dataset.theme==="dark"?"light":"dark"));
loadHistory();let initialTheme="light";try{initialTheme=localStorage.getItem(THEME_KEY)||"light"}catch(_){}setTheme(initialTheme);renderHistory();