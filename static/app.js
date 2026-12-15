const $ = (selector) => document.querySelector(selector);
const form = $("#chatForm");
const input = $("#prompt");
const send = $("#send");
const messages = $("#messages");
const drawer = $("#drawer");
const scrim = $("#scrim");
const modal = $("#modalBackdrop");

const translations = {
  en: {
    eyebrow:"YOUR CREATIVE AI COMPANION", headline:"What can I help you with?",
    subtitle:"Your ideas. Your intelligence. Your AIMAX.", chat:"Smart Chat",
    game:"Game Builder", website:"Website Builder", image:"Image Generator",
    video:"Video Generator", app:"App Builder", footer:"AIMAX · Built for your ideas",
    menuCaption:"Explore your AI workspace", creationTools:"MORE CREATION TOOLS",
    accountSection:"ACCOUNT & SETTINGS", programming:"Programming",
    translation:"Smart Translation", files:"File Analysis", voice:"Voice Assistant",
    music:"Music Creator", research:"Research & Analysis", settings:"Settings",
    subscription:"Premium Subscription", history:"Chat History", admin:"Admin Panel",
    account:"Login / Sign Up", personalize:"PERSONALIZE", chooseTheme:"Choose your theme",
    purpleTheme:"Black & Deep Purple", purpleDesc:"Dark plum with a subtle violet glow",
    blueTheme:"Black & Neon Blue", blueDesc:"Deep black with electric blue light",
    themeSaved:"Your choice is saved on this device.", placeholder:"Ask AIMAX anything...",
    waiting:"AIMAX is thinking...", send:"Send message", openMenu:"Open menu",
    closeMenu:"Close menu", selected:"Selected: ", toolNotice:" is selected. Describe what you want to create below.",
    unavailable:"This section is part of the interface preview. Its service will be connected in a later development step.",
    empty:"Please enter a message first.", connection:"Could not connect: "
  },
  fa: {
    eyebrow:"همراه خلاق و هوشمند تو", headline:"چه کمکی از دستم برمیاد؟",
    subtitle:"ایده‌های تو، هوش تو، AIMAX تو", chat:"چت هوشمند",
    game:"ساخت بازی", website:"ساخت وب‌سایت", image:"ساخت عکس",
    video:"ساخت ویدیو", app:"ساخت اپلیکیشن", footer:"AIMAX · برای ایده‌های تو ساخته شده",
    menuCaption:"فضای هوشمند خودت را کشف کن", creationTools:"ابزارهای بیشتر ساخت",
    accountSection:"حساب کاربری و تنظیمات", programming:"برنامه‌نویسی",
    translation:"ترجمه هوشمند", files:"تحلیل فایل", voice:"دستیار صوتی",
    music:"ساخت موسیقی", research:"تحقیق و تحلیل", settings:"تنظیمات",
    subscription:"اشتراک ویژه", history:"تاریخچه چت", admin:"پنل مدیریت",
    account:"ورود / ثبت‌نام", personalize:"شخصی‌سازی", chooseTheme:"انتخاب پوسته",
    purpleTheme:"مشکی و ارغوانی تیره", purpleDesc:"مشکی عمیق با درخشش ارغوانی ملایم",
    blueTheme:"مشکی و آبی نئونی", blueDesc:"مشکی عمیق با نور آبی نئونی",
    themeSaved:"انتخاب تو روی همین دستگاه ذخیره می‌شود.", placeholder:"از AIMAX هر چیزی بپرس...",
    waiting:"AIMAX در حال فکر کردن است...", send:"ارسال پیام", openMenu:"باز کردن منو",
    closeMenu:"بستن منو", selected:"انتخاب شد: ", toolNotice:" انتخاب شد. خواسته‌ات را در کادر پایین بنویس.",
    unavailable:"این بخش فعلاً فقط در رابط کاربری آماده شده و اتصال سرویس آن در مرحله بعد انجام می‌شود.",
    empty:"لطفاً ابتدا پیامت را بنویس.", connection:"ارتباط برقرار نشد: "
  }
};

let language = localStorage.getItem("aimax-language") || "en";
let activeTool = "chat";

function applyLanguage() {
  const t = translations[language];
  document.documentElement.lang = language;
  document.documentElement.dir = language === "fa" ? "rtl" : "ltr";
  document.body.dir = language === "fa" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach(el => {
    const key = el.dataset.i18n;
    if (t[key]) el.textContent = t[key];
  });
  $("#languageToggle").innerHTML = `${language.toUpperCase()} <span>⌄</span>`;
  $("#languageToggle").setAttribute("aria-label", language === "en" ? "Switch language to Persian" : "تغییر زبان به انگلیسی");
  input.placeholder = t.placeholder;
  send.setAttribute("aria-label", t.send);
  $("#menuToggle").setAttribute("aria-label", t.openMenu);
  $("#closeMenu").setAttribute("aria-label", t.closeMenu);
  document.title = "AIMAX";
  localStorage.setItem("aimax-language", language);
}

function applyTheme(theme) {
  const safeTheme = theme === "purple" ? "purple" : "blue";
  document.body.dataset.theme = safeTheme;
  document.querySelector('meta[name="theme-color"]').content = safeTheme === "purple" ? "#050308" : "#05060b";
  localStorage.setItem("aimax-theme", safeTheme);
  document.querySelectorAll("[data-theme-choice]").forEach(button => {
    button.classList.toggle("active", button.dataset.themeChoice === safeTheme);
  });
}

function openDrawer() {
  drawer.classList.add("open"); scrim.classList.add("open");
  drawer.setAttribute("aria-hidden", "false");
  $("#menuToggle").setAttribute("aria-expanded", "true");
}
function closeDrawer() {
  drawer.classList.remove("open"); scrim.classList.remove("open");
  drawer.setAttribute("aria-hidden", "true");
  $("#menuToggle").setAttribute("aria-expanded", "false");
}
function openSettings() { closeDrawer(); modal.classList.add("open"); }
function closeSettings() { modal.classList.remove("open"); }

function addBubble(text, kind, label) {
  const el = document.createElement("div");
  el.className = `msg ${kind}`;
  if (label) {
    const tag = document.createElement("div");
    tag.className = "provider"; tag.textContent = label; el.appendChild(tag);
  }
  const body = document.createElement("div");
  body.textContent = text; el.appendChild(body);
  messages.appendChild(el);
  el.scrollIntoView({behavior:"smooth", block:"end"});
  return el;
}

function chooseTool(tool) {
  activeTool = tool;
  const t = translations[language];
  const labels = {
    chat:t.chat, game:t.game, website:t.website, image:t.image, video:t.video, app:t.app,
    programming:t.programming, translation:t.translation, files:t.files, voice:t.voice,
    music:t.music, research:t.research
  };
  if (tool !== "chat") {
    addBubble(t.selected + (labels[tool] || tool) + t.toolNotice, "ai", "AIMAX");
    input.focus();
  } else {
    input.focus();
  }
  closeDrawer();
}

$("#menuToggle").addEventListener("click", openDrawer);
$("#closeMenu").addEventListener("click", closeDrawer);
scrim.addEventListener("click", closeDrawer);
$("#languageToggle").addEventListener("click", () => {
  language = language === "en" ? "fa" : "en";
  applyLanguage();
});
$("#closeModal").addEventListener("click", closeSettings);
modal.addEventListener("click", e => { if (e.target === modal) closeSettings(); });
document.querySelectorAll("[data-theme-choice]").forEach(button => {
  button.addEventListener("click", () => applyTheme(button.dataset.themeChoice));
});
document.querySelectorAll("[data-tool]").forEach(button => {
  button.addEventListener("click", () => chooseTool(button.dataset.tool));
});
document.querySelectorAll("[data-action]").forEach(button => {
  button.addEventListener("click", () => {
    const action = button.dataset.action;
    if (action === "settings") openSettings();
    else {
      closeDrawer();
      const labels = {subscription:translations[language].subscription,history:translations[language].history,admin:translations[language].admin,account:translations[language].account};
      addBubble(translations[language].unavailable, "ai", labels[action] || "AIMAX");
    }
  });
});
$("#attachButton").addEventListener("click", () => {
  addBubble(translations[language].unavailable, "ai", language === "fa" ? "پیوست فایل" : "Attachments");
});

form.addEventListener("submit", async event => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  if (activeTool !== "chat") {
    addBubble(translations[language].unavailable, "ai", "AIMAX");
    return;
  }
  addBubble(message, "user");
  input.value = "";
  send.disabled = true;
  const waiting = addBubble(translations[language].waiting, "ai", "AIMAX");
  try {
    const response = await fetch("/api/chat", {
      method:"POST", headers:{"Content-Type":"application/json"},
      body:JSON.stringify({message})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Server error");
    waiting.replaceChildren();
    const answer = document.createElement("div");
    answer.textContent = data.answer || "No response received.";
    waiting.appendChild(answer);
    (data.results || []).forEach(item => {
      const section = document.createElement("div"); section.style.marginTop = "14px";
      const title = document.createElement("div"); title.className = "provider";
      title.textContent = item.provider + (item.ok ? "" : " · unavailable");
      const content = document.createElement("div"); content.textContent = item.text;
      section.append(title, content); waiting.appendChild(section);
    });
  } catch (error) {
    waiting.textContent = translations[language].connection + error.message;
  } finally {
    send.disabled = false; input.focus();
  }
});
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault(); form.requestSubmit();
  }
});

applyLanguage();
applyTheme(localStorage.getItem("aimax-theme") || "blue");
