const chat = document.getElementById('chat');
const form = document.getElementById('chat-form');
const question = document.getElementById('question');
const trace = document.getElementById('trace');
const resetBtn = document.getElementById('reset-btn');
const micBtn = document.getElementById('mic-btn');
const stopVoiceBtn = document.getElementById('stop-voice-btn');
const ttsToggle = document.getElementById('tts-toggle');
const voiceStatus = document.getElementById('voice-status');

function addMessage(text, role) {
  const row = document.createElement('div');
  row.className = `message ${role}`;
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.textContent = text;
  row.appendChild(bubble);
  chat.appendChild(row);
  chat.scrollTop = chat.scrollHeight;
}

function speakText(text) {
  if (!ttsToggle.checked || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const cleanText = text.replace(/[•—]/g, ', ');
  const utterance = new SpeechSynthesisUtterance(cleanText);
  utterance.lang = 'en-IN';
  utterance.rate = 1.0;
  utterance.onstart = () => {
    voiceStatus.textContent = 'Voice status: Speaking response…';
  };
  utterance.onend = () => {
    voiceStatus.textContent = 'Voice status: Ready.';
  };
  window.speechSynthesis.speak(utterance);
}

async function ask(text, mode = 'text') {
  text = text.trim();
  if (!text) return;
  window.speechSynthesis.cancel();
  addMessage(mode === 'voice' ? `🎤 ${text}` : text, 'user');
  question.value = '';
  question.disabled = true;
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({message: text, mode})
    });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    const ans = data.answer || 'No answer returned.';
    addMessage(ans, 'bot');
    speakText(ans);
    trace.textContent = JSON.stringify({
      input_mode: data.mode,
      tts_enabled: ttsToggle.checked,
      parsed: data.debug,
      dialogue_state: data.state || {}
    }, null, 2);
  } catch (error) {
    addMessage(`Error: ${error.message}`, 'bot');
  } finally {
    question.disabled = false;
    question.focus();
  }
}

// Web Speech API (Speech-to-Text)
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
let recognition = null;

if (SpeechRecognition) {
  recognition = new SpeechRecognition();
  recognition.lang = 'en-IN';
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;

  recognition.onstart = () => {
    window.speechSynthesis.cancel();
    micBtn.textContent = '🔴 Listening…';
    voiceStatus.textContent = 'Voice status: Listening… Speak now.';
  };

  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    voiceStatus.textContent = `Voice status: Heard "${transcript}"`;
    ask(transcript, 'voice');
  };

  recognition.onerror = (event) => {
    voiceStatus.textContent = `Voice status: Mic error (${event.error}). You can type below.`;
    micBtn.textContent = '🎤 Start Listening';
  };

  recognition.onend = () => {
    micBtn.textContent = '🎤 Start Listening';
  };

  micBtn.addEventListener('click', () => {
    try {
      recognition.start();
    } catch (e) {
      recognition.stop();
    }
  });
} else {
  micBtn.disabled = true;
  micBtn.textContent = '🎤 Mic Unsupported';
  voiceStatus.textContent = 'Voice status: Browser does not support SpeechRecognition; text mode active.';
}

stopVoiceBtn.addEventListener('click', () => {
  if ('speechSynthesis' in window) {
    window.speechSynthesis.cancel();
    voiceStatus.textContent = 'Voice status: Speech stopped (barge-in).';
  }
});

form.addEventListener('submit', e => {
  e.preventDefault();
  ask(question.value, 'text');
});

resetBtn.addEventListener('click', async () => {
  window.speechSynthesis.cancel();
  await fetch('/api/reset', {method: 'POST'});
  trace.textContent = 'Dialogue state cleared.';
  addMessage('Conversation context has been reset.', 'bot');
});

addMessage('Hello! I am Version 5. Click "Start Listening" to ask by voice, or type your question below.', 'bot');