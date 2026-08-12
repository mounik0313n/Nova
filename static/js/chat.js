const messagesEl = document.getElementById('messages');
const inputEl = document.getElementById('input');
const form = document.getElementById('composer');

function el(tag, cls, txt){
  const e = document.createElement(tag);
  if(cls) e.className = cls;
  if(txt) e.textContent = txt;
  return e;
}

function appendMessage(role, text){
  const m = el('div', 'msg ' + role);
  m.textContent = text;
  messagesEl.appendChild(m);
  // trigger show animation
  requestAnimationFrame(()=> m.classList.add('shown'));
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function createMsgNode(role, initial=''){
  const m = document.createElement('div');
  m.className = 'msg ' + role;
  m.textContent = initial;
  messagesEl.appendChild(m);
  // trigger animation
  requestAnimationFrame(()=> m.classList.add('shown'));
  messagesEl.scrollTop = messagesEl.scrollHeight;
  return m;
}

async function send(message){
  appendMessage('user', message);
  inputEl.value = '';
  // create assistant message node and stream into it
  const node = createMsgNode('assistant', '');
  try{
    const engine = document.getElementById('engine') ? document.getElementById('engine').value : 'ollama';
    const model = document.getElementById('model') ? document.getElementById('model').value : '';
    const res = await fetch('/api/stream', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message, engine, model})});
    if(!res.body){ node.textContent = '(no streaming support)'; return }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let partial = '';
    while(true){
      const {done,value} = await reader.read();
      if(done) break;
      // append decoded text chunk
      const chunkText = decoder.decode(value, {stream:true});
      partial += chunkText;
      node.textContent = partial;
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }
    // small pulse when message finished streaming
    if(window.scenePulse) window.scenePulse(1.8);
  }catch(err){
    node.textContent = 'Error: ' + err.message;
  }
}

form.addEventListener('submit', (e)=>{e.preventDefault(); const v = inputEl.value.trim(); if(!v) return; send(v);});

async function loadHistory(){
  try{
    const res = await fetch('/api/history');
    const data = await res.json();
    messagesEl.innerHTML = '';
    // dedupe consecutive identical messages for a cleaner history
    let last = null;
    for(const m of data){
      if(last && last.role === m.role && last.content === m.content) continue;
      appendMessage(m.role === 'user' ? 'user' : 'assistant', m.content);
      last = m;
    }
  }catch(e){console.error(e)}
}

loadHistory();
