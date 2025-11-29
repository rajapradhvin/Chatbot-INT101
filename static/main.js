const chatEl = document.getElementById('chat');
const formEl = document.getElementById('chat-form');
const inputEl = document.getElementById('chat-input');

let history = [];

function addMessage(role, content){
  const msg = document.createElement('div');
  msg.className = 'msg ' + (role === 'user' ? 'user' : 'assistant');
  const avatar = document.createElement('div');
  avatar.className = 'avatar';
  const img = document.createElement('img'); img.alt = role === 'user' ? 'User' : 'AIPC'; img.src = role === 'user' ? '/static/user.png' : '/static/logo.png'; avatar.appendChild(img);
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  const header = document.createElement('h4');
  header.textContent = role === 'user' ? 'You' : 'AIPC Assistant';
  const body = document.createElement('div');
  body.className = 'content';
  body.textContent = content || '';
  bubble.appendChild(header);
  bubble.appendChild(body);
  msg.appendChild(avatar);
  msg.appendChild(bubble);
  chatEl.appendChild(msg);
  chatEl.scrollTop = chatEl.scrollHeight;
  return {msg, body};
}

async function streamChat(message){
  // add user message
  addMessage('user', message);
  inputEl.value = '';
  inputEl.style.height = 'auto';

  // add assistant placeholder
  const { body } = addMessage('assistant', '');

  const res = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message, history })
  });
  const reader = res.body.getReader();
  const decoder = new TextDecoder('utf-8');
  let buff = '';
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buff += decoder.decode(value, { stream: true });
    let lines = buff.split('\n');
    buff = lines.pop() || '';
    for (const line of lines) {
      if (!line.trim()) continue;
      try {
        const obj = JSON.parse(line);
        if (obj.delta) {
          body.textContent += obj.delta;
          chatEl.scrollTop = chatEl.scrollHeight;
        }
        if (obj.done) {
          // push turns into history
          history.push({ role: 'user', content: message });
          history.push({ role: 'assistant', content: body.textContent });
        }
        if (obj.error) {
          body.textContent = '⚠️ ' + obj.error;
        }
      } catch (e) {
        console.error('bad json line', line);
      }
    }
  }
}

formEl.addEventListener('submit', async (e) => {
  e.preventDefault();
  const text = inputEl.value.trim();
  if (!text) return;
  await streamChat(text);
});

// Auto-grow textarea
inputEl.addEventListener('input', () => {
  inputEl.style.height = 'auto';
  inputEl.style.height = Math.min(inputEl.scrollHeight, 180) + 'px';
});

// Starter message
addMessage('assistant', 'Hi! I can answer questions about this course. Try: "What’s due next week?" or "When is Assignment 2 due?"');


// Send on Enter (no Shift)
inputEl.addEventListener('keydown', async (e) => {
  if (e.key === 'Enter' && !e.shiftKey){
    e.preventDefault();
    const text = inputEl.value.trim();
    if (!text) return;
    await streamChat(text);
  }
});
