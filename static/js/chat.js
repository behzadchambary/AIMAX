(() => {
  const history = [];
  const text = {
    en: {eyebrow:"AIMAX CONVERSATION",title:"Your friendly AI companion",intro:"Ask anything, think out loud, or bring a wild idea. I’ll keep it warm, clear, and lightly funny — without turning every answer into a comedy show.",welcome:"Hey! 👋 Good to see you. What are we figuring out today? I promise to keep the brainpower high and the dad jokes at a medically reasonable level. 😄",placeholder:"Write your message… (Enter to send, Shift + Enter for a new line)",send:"Send ↗",newChat:"New chat",tone:"Conversation style",playful:"Friendly + playful",balanced:"Friendly + balanced",serious:"Serious",privacy:"Live replies need a configured chat API and AI provider. If they aren’t connected, AIMAX will tell you — no pretend answers.",thinking:"Thinking…",failed:"I couldn’t reach the live chat service. Your message is still visible above; no AI reply was fabricated.",empty:"Write a message first 🙂",prompt1:"Help me plan an idea",prompt2:"Explain something simply",prompt3:"Let’s brainstorm"},
    fa: {eyebrow:"گفت‌وگوی AIMAX",title:"هم‌صحبت هوشمند و صمیمی تو",intro:"هر سؤالی داری بپرس، با صدای بلند فکر کن یا حتی عجیب‌ترین ایده‌ات را رو کن! گرم و روشن جواب می‌دهم و کمی هم شوخی می‌کنم؛ نه آن‌قدر که چت تبدیل به استندآپ کمدی شود!",welcome:"سلام رفیق! 👋 خوش اومدی. امروز قراره چه گره‌ای رو باز کنیم؟ قول می‌دم هوش مصنوعی‌ام روشن باشه و شوخی‌هام هم از حد مجاز بابابزرگی فراتر نره! 😄",placeholder:"پیامت رو بنویس… (Enter برای ارسال، Shift + Enter برای خط جدید)",send:"ارسال ↗",newChat:"گفت‌وگوی تازه",tone:"سبک گفتگو",playful:"صمیمی و شوخ‌طبع",balanced:"صمیمی و متعادل",serious:"جدی",privacy:"پاسخ زنده به API چت و اتصال یک ارائه‌دهنده هوش مصنوعی نیاز دارد. اگر اتصال برقرار نباشد، AIMAX صادقانه اعلام می‌کند و پاسخ ساختگی نمی‌سازد.",thinking:"دارم فکر می‌کنم…",failed:"به سرویس گفت‌وگوی زنده وصل نشدم. پیامت در گفتگو باقی مانده؛ اما پاسخ هوش مصنوعیِ ساختگی نمایش نمی‌دهم.",empty:"اول یه پیام بنویس 🙂",prompt1:"برای ایده‌ام برنامه‌ریزی کن",prompt2:"یه موضوع رو ساده توضیح بده",prompt3:"بیا ایده‌پردازی کنیم"}
  };
  const lang = () => document.documentElement.lang === "fa" ? "fa" : "en";
  const token = () => document.querySelector('meta[name="csrf-token"]')?.content || "";
  function bubble(log, role, content) {
    const node = document.createElement("div");
    node.className = "chat-bubble " + (role === "user" ? "user" : "assistant");
    node.textContent = content;
    log.appendChild(node);
    log.scrollTop = log.scrollHeight;
    return node;
  }
  function renderChat() {
    const t = text[lang()], root = document.getElementById("view");
    if (!root) return;
    root.innerHTML =
      '<section class="chat-hero"><p class="eyebrow">' + t.eyebrow + '</p><h1>' + t.title + '</h1><p>' + t.intro + '</p></section>' +
      '<section class="aimax-chat panel" aria-label="' + t.title + '">' +
      '<div class="aimax-chat-top"><div class="chat-avatar" aria-hidden="true">✦</div><div class="chat-identity"><strong>AIMAX</strong><small>Friendly AI companion</small></div><button type="button" class="chat-new" id="chatNew">' + t.newChat + '</button></div>' +
      '<div class="chat-settings"><label for="chatTone">' + t.tone + '</label><select id="chatTone" class="field"><option value="playful" selected>' + t.playful + '</option><option value="balanced">' + t.balanced + '</option><option value="serious">' + t.serious + '</option></select></div>' +
      '<div class="aimax-chat-log" id="chatLog" aria-live="polite" aria-relevant="additions"></div>' +
      '<div class="chat-prompts"><button type="button" data-chat-prompt="1">' + t.prompt1 + '</button><button type="button" data-chat-prompt="2">' + t.prompt2 + '</button><button type="button" data-chat-prompt="3">' + t.prompt3 + '</button></div>' +
      '<form class="chat-composer" id="chatForm"><textarea id="chatInput" rows="2" maxlength="12000" placeholder="' + t.placeholder + '" aria-label="' + t.placeholder + '"></textarea><button class="primary" id="chatSend" type="submit">' + t.send + '</button></form>' +
      '<p class="chat-hint" id="chatStatus">' + t.privacy + '</p></section>';
    const log = root.querySelector("#chatLog");
    if (!history.length) bubble(log, "assistant", t.welcome);
    else history.forEach(item => bubble(log, item.role, item.content));
    root.querySelector("#chatInput")?.focus();
  }
  async function sendMessage(raw) {
    const value = raw.trim(), t = text[lang()];
    const input = document.getElementById("chatInput"), log = document.getElementById("chatLog"), status = document.getElementById("chatStatus");
    if (!value || !log || !status) { if (status) status.textContent = t.empty; return; }
    history.push({role:"user", content:value});
    bubble(log, "user", value);
    input.value = "";
    const pending = bubble(log, "assistant", t.thinking);
    const button = document.getElementById("chatSend");
    if (button) button.disabled = true;
    try {
      const response = await fetch("/api/chat", {
        method:"POST",
        headers:{"Content-Type":"application/json","X-CSRFToken":token()},
        body:JSON.stringify({message:value, conversation:history, tone:document.getElementById("chatTone")?.value || "balanced", language:lang(), response_style:"warm, respectful, naturally conversational; use light situational humor when appropriate; never force jokes; switch to serious and direct when requested"})
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok || data.ok === false) throw new Error(data.message || data.error || "Chat API unavailable");
      const reply = data.reply || data.message || data.response;
      if (typeof reply !== "string" || !reply.trim()) throw new Error("The chat service returned no reply");
      pending.textContent = reply;
      history.push({role:"assistant", content:reply});
      status.textContent = "";
    } catch (error) {
      pending.remove();
      status.textContent = t.failed;
    } finally {
      if (button) button.disabled = false;
      input?.focus();
    }
  }
  const baseRender = window.render;
  if (typeof baseRender === "function") {
    window.render = function(page, sub) {
      page = page || "home";
      if (page === "chat") {
        document.querySelectorAll("nav a").forEach(a => a.classList.toggle("active", a.dataset.page === "chat"));
        renderChat();
        location.hash = "chat";
      } else baseRender(page, sub);
    };
  }
  document.addEventListener("submit", event => {
    if (event.target?.id !== "chatForm") return;
    event.preventDefault();
    sendMessage(document.getElementById("chatInput")?.value || "");
  });
  document.addEventListener("keydown", event => {
    if (event.target?.id === "chatInput" && event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage(event.target.value);
    }
  });
  document.addEventListener("click", event => {
    if (event.target.closest("#lang") && location.hash.replace("#", "") === "chat") {
      Promise.resolve().then(renderChat);
    }
    const prompt = event.target.closest("[data-chat-prompt]");
    if (prompt && document.getElementById("chatInput")) {
      const t = text[lang()], values = {1:t.prompt1,2:t.prompt2,3:t.prompt3};
      document.getElementById("chatInput").value = values[prompt.dataset.chatPrompt] || "";
      document.getElementById("chatInput").focus();
    }
    if (event.target.closest("#chatNew")) {
      history.length = 0;
      renderChat();
    }
  });
})();