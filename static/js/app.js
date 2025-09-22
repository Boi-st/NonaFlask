
const chat = document.getElementById('chat');
const msgInput = document.getElementById('msg');
const sendBtn = document.getElementById('send');
const speakingGif = document.getElementById('speaking-gif');

function addMessage(text, who='nona') {
  const wrapper = document.createElement('div');
  wrapper.className = 'msg ' + (who==='user' ? 'user' : 'nona');
  const b = document.createElement('div');
  b.className = 'bubble ' + (who==='nona' ? 'nona' : 'user');
  b.textContent = text;
  wrapper.appendChild(b);
  chat.appendChild(wrapper);
  chat.scrollTop = chat.scrollHeight;
}

async function sendMessage() {
  const text = msgInput.value.trim();
  if(!text) return;
  addMessage(text, 'user');
  msgInput.value = '';
  speakingGif.style.display = 'block';
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({message: text})
    });
    const j = await res.json();
    if(j.reply) {
      addMessage(j.reply, 'nona');
    } else if (j.error) {
      addMessage('Error: ' + j.error, 'nona');
    } else {
      addMessage('No hubo respuesta.', 'nona');
    }
  } catch(err) {
    addMessage('Error de conexión: ' + err.message, 'nona');
  } finally {
    speakingGif.style.display = 'none';
  }
}

sendBtn.addEventListener('click', sendMessage);
msgInput.addEventListener('keydown', e => { if(e.key === 'Enter') sendMessage(); });

function sendQuick(text) {
  msgInput.value = text;
  sendMessage();
}
