(() => {
  const state={conversationId:null,history:[],conversations:[],busy:false,recorder:null,recordedChunks:[],mediaStream:null};
  const text={
    fa:{eyebrow:"گفت‌وگوی AIMAX",title:"چه چیزی در ذهنته؟",welcome:"سلام! چطور می‌تونم کمکت کنم؟",placeholder:"پیامت رو بنویس…",send:"ارسال",newChat:"گفت‌وگوی جدید",history:"تاریخچه گفتگوها",empty:"هنوز گفتگویی ذخیره نشده است.",loading:"در حال بارگذاری…",failed:"ارتباط با سرویس هوش مصنوعی برقرار نشد. پیام در تاریخچه باقی ماند.",privacy:"گفتگوها به حساب کاربری تو متصل و در پایگاه داده AIMAX ذخیره می‌شوند.",delete:"حذف",rename:"تغییر نام",confirmDelete:"این گفتگو حذف شود؟",thinking:"در حال دریافت پاسخ…",login:"برای ذخیره و مشاهده تاریخچه باید وارد حساب کاربری شوی."},
    en:{eyebrow:"AIMAX CONVERSATION",title:"What’s on your mind?",welcome:"Hello! How can I help you today?",placeholder:"Write your message…",send:"Send",newChat:"New chat",history:"Chat history",empty:"No saved conversations yet.",loading:"Loading…",failed:"Could not reach the AI service. Your message remains in history.",privacy:"Conversations are linked to your account and saved in AIMAX storage.",delete:"Delete",rename:"Rename",confirmDelete:"Delete this conversation?",thinking:"Thinking…",login:"Sign in to save and view your chat history."},
    tr:{eyebrow:"AIMAX SOHBET",title:"Aklında ne var?",welcome:"Merhaba! Sana nasıl yardımcı olabilirim?",placeholder:"Mesajını yaz…",send:"Gönder",newChat:"Yeni sohbet",history:"Sohbet geçmişi",empty:"Henüz kayıtlı sohbet yok.",loading:"Yükleniyor…",failed:"Yapay zekâ hizmetine ulaşılamadı. Mesajın geçmişte kaldı.",privacy:"Sohbetler hesabına bağlıdır ve AIMAX veritabanında saklanır.",delete:"Sil",rename:"Yeniden adlandır",confirmDelete:"Bu sohbet silinsin mi?",thinking:"Düşünüyorum…",login:"Geçmişi kaydetmek ve görmek için giriş yap."}
  };
  const lang=()=>["fa","en","tr"].includes(document.documentElement.lang)?document.documentElement.lang:"fa";
  const t=()=>text[lang()];
  const token=()=>document.querySelector('meta[name="csrf-token"]')?.content||"";
  async function api(url,options={}){const response=await fetch(url,{...options,headers:{"Content-Type":"application/json","X-CSRFToken":token(),...(options.headers||{})}});const data=await response.json().catch(()=>({}));if(!response.ok||data.ok===false)throw new Error(data.message||data.error||"Request failed");return data;}
  function esc(value){return String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
  function renderMessages(){const host=document.getElementById("chatThread");if(!host)return;host.innerHTML="";if(!state.history.length){host.innerHTML='<div class="chat-welcome"><div class="chat-big-mark">✦</div><h2>'+esc(t().welcome)+'</h2></div>';return;}state.history.forEach(item=>{const row=document.createElement("article");row.className="main-chat-message "+(item.role==="user"?"user":"assistant");const avatar=document.createElement("div");avatar.className="main-chat-avatar";avatar.textContent=item.role==="user"?"YOU":"AI";const body=document.createElement("div");body.className="main-chat-content";if(item.mediaUrl){if(item.mediaType==="image"){const media=document.createElement("img");media.src=item.mediaUrl;media.alt="AIMAX locally generated image";media.loading="lazy";media.style.maxWidth="100%";media.style.borderRadius="14px";body.appendChild(media);}else{const media=document.createElement("audio");media.src=item.mediaUrl;media.controls=true;media.preload="metadata";body.appendChild(media);}}else{body.textContent=item.content;}row.append(avatar,body);host.appendChild(row);});host.scrollTop=host.scrollHeight;}
  function renderList(){const host=document.getElementById("chatHistoryList");if(!host)return;host.innerHTML=state.conversations.length?state.conversations.map(c=>'<div class="chat-history-row '+(c.id===state.conversationId?"active":"")+'"><button class="chat-history-open" data-open-chat="'+c.id+'">'+esc(c.title)+'</button><button class="chat-history-delete" data-delete-chat="'+c.id+'" aria-label="'+esc(t().delete)+'">×</button></div>').join(""):'<p class="chat-history-empty">'+esc(t().empty)+'</p>';}
  async function refreshList(){try{const d=await api("/api/chat/conversations");state.conversations=d.conversations;renderList();}catch(e){const host=document.getElementById("chatHistoryList");if(host)host.textContent=t().login;}}
  async function openConversation(id){try{const d=await api("/api/chat/conversations/"+id);state.conversationId=d.conversation.id;state.history=d.messages.map(x=>({role:x.role,content:x.content}));renderMessages();renderList();}catch(e){alert(e.message);}}
  function renderChat(){const root=document.getElementById("view");if(!root)return;root.innerHTML='<section class="chat-page"><header class="chat-page-head"><div><p class="eyebrow">'+t().eyebrow+'</p><h1>'+t().title+'</h1></div><button class="chat-new" id="chatNew">'+t().newChat+'</button></header><div class="chat-workspace"><aside class="chat-history-panel"><h3>'+t().history+'</h3><div id="chatHistoryList">'+t().loading+'</div></aside><section class="chat-conversation-panel"><main class="chat-main" id="chatMain"><div class="chat-thread" id="chatThread"></div></main><form class="chat-compose-main" id="chatForm"><input id="chatImages" type="file" accept="image/jpeg,image/png,image/webp" multiple hidden><input id="chatVideo" type="file" accept="video/mp4,video/webm,video/quicktime" hidden><input id="chatAudio" type="file" accept="audio/*" hidden><div class="chat-tools-wrap"><button class="chat-attach-main" id="chatToolsToggle" type="button" aria-label="Tools">+</button><div class="chat-tools-menu" id="chatToolsMenu" hidden><button type="button" data-chat-action="chatImages">▧ '+mediaLabels().images+'</button><button type="button" data-chat-action="chatVideo">▣ '+mediaLabels().video+'</button><button type="button" data-chat-action="chatAudio">♫ '+mediaLabels().audio+'</button><button type="button" id="chatImageGen">▧ '+mediaLabels().imageGen+'</button><button type="button" id="chatMusicGen">♫ '+mediaLabels().musicGen+'</button><button type="button" id="chatSpeak">◖ '+mediaLabels().speak+'</button></div></div><textarea id="chatInput" rows="1" maxlength="12000" placeholder="'+t().placeholder+'"></textarea><button class="chat-voice-main" id="chatVoice" type="button" aria-label="'+mediaLabels().voice+'">🎙</button><button class="chat-send-main" id="chatSend" type="submit" aria-label="'+t().send+'">◖</button></form><p class="chat-disclaimer" id="chatStatus">'+t().privacy+'</p></section></div></section>';renderMessages();refreshList();syncComposer();}
  async function newConversation(){state.conversationId=null;state.history=[];renderMessages();renderList();document.getElementById("chatInput")?.focus();}
  async function sendMessage(raw){const value=raw.trim();if(!value||state.busy)return;const input=document.getElementById("chatInput"),status=document.getElementById("chatStatus"),button=document.getElementById("chatSend");state.history.push({role:"user",content:value});renderMessages();input.value="";syncComposer();state.busy=true;button.disabled=true;status.textContent=t().thinking;try{const d=await api("/api/chat",{method:"POST",body:JSON.stringify({message:value,conversation_id:state.conversationId,language:lang(),tone:"balanced"})});state.conversationId=d.conversation_id;state.history.push({role:"assistant",content:d.reply});status.textContent=t().privacy;renderMessages();await refreshList();}catch(e){status.textContent=e.message||t().failed;await refreshList();}finally{state.busy=false;button.disabled=false;syncComposer();input.focus();}}
  const mediaText={fa:{images:"افزودن تصویر",video:"تحلیل ویدئو",audio:"تبدیل صوت به متن",speak:"خواندن پاسخ",voice:"مکالمه صوتی",stopVoice:"توقف ضبط",imageGen:"تولید تصویر محلی",musicGen:"تولید موسیقی محلی",busy:"در حال پردازش رسانه…"},en:{images:"Add images",video:"Analyze video",audio:"Transcribe audio",speak:"Read response",voice:"Voice conversation",stopVoice:"Stop recording",imageGen:"Generate local image",musicGen:"Generate local music",busy:"Processing media…"},tr:{images:"Görsel ekle",video:"Videoyu analiz et",audio:"Sesi metne çevir",speak:"Yanıtı seslendir",voice:"Sesli görüşme",stopVoice:"Kaydı durdur",imageGen:"Yerel görsel üret",musicGen:"Yerel müzik üret",busy:"Medya işleniyor…"}};
  function mediaLabels(){return mediaText[lang()];}
  function fileUrl(file){return new Promise((ok,no)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=no;r.readAsDataURL(file);});}
  async function mediaPost(url,form){const r=await fetch(url,{method:"POST",body:form,headers:{"X-CSRFToken":token()}});const d=await r.json().catch(()=>({}));if(!r.ok||d.ok===false)throw new Error(d.message||"Media request failed");return d;}
  function appendMedia(question,answer){state.history.push({role:"user",content:question},{role:"assistant",content:answer});renderMessages();}
  document.addEventListener("change",async e=>{const el=e.target;if(!["chatImages","chatVideo","chatAudio"].includes(el?.id)||!el.files?.length)return;const status=document.getElementById("chatStatus");status.textContent=mediaLabels().busy;try{let d;if(el.id==="chatImages"){const files=Array.from(el.files).slice(0,6);const images=await Promise.all(files.map(fileUrl));d=await api("/api/titan/vision/multi",{method:"POST",body:JSON.stringify({prompt:"Analyze these images and explain their details and relationships.",images})});appendMedia("[Images: "+files.length+"]",d.reply);}else{const form=new FormData();form.append("file",el.files[0]);if(el.id==="chatAudio"){d=await mediaPost("/api/titan/audio/transcribe",form);const input=document.getElementById("chatInput");input.value=(input.value?input.value+"\n":"")+d.text;input.focus();}else{form.append("prompt","Summarize the video and describe the sequence of visible events.");d=await mediaPost("/api/titan/video/analyze",form);appendMedia("[Video: "+el.files[0].name+"]",d.reply);}}status.textContent=t().privacy;}catch(err){status.textContent=err.message;}finally{el.value="";}});
  async function speakText(value){
    const r=await fetch("/api/titan/audio/speech",{method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":token()},body:JSON.stringify({text:String(value||"").slice(0,8000)})});
    if(!r.ok){const d=await r.json().catch(()=>({}));throw new Error(d.message||"Speech generation failed");}
    const audio=new Audio(URL.createObjectURL(await r.blob()));await audio.play();
  }
  document.addEventListener("click",async e=>{
    const button=e.target.closest("#chatVoice");if(!button)return;
    const status=document.getElementById("chatStatus");
    if(state.recorder&&state.recorder.state==="recording"){button.disabled=true;state.recorder.stop();return;}
    if(!navigator.mediaDevices?.getUserMedia||typeof MediaRecorder==="undefined"){status.textContent="Voice recording is not supported in this browser.";return;}
    try{
      state.mediaStream=await navigator.mediaDevices.getUserMedia({audio:true});
      state.recordedChunks=[];
      state.recorder=new MediaRecorder(state.mediaStream);
      state.recorder.ondataavailable=event=>{if(event.data?.size)state.recordedChunks.push(event.data);};
      state.recorder.onstop=async()=>{
        state.mediaStream?.getTracks().forEach(track=>track.stop());state.mediaStream=null;
        button.disabled=false;button.textContent="🎙 "+mediaLabels().voice;
        try{
          const blob=new Blob(state.recordedChunks,{type:state.recorder.mimeType||"audio/webm"});
          const form=new FormData();form.append("file",blob,"aimax-voice.webm");
          status.textContent=mediaLabels().busy;
          const transcript=await mediaPost("/api/titan/audio/transcribe",form);
          if(!transcript.text?.trim())throw new Error("No speech was recognized.");
          await sendMessage(transcript.text);
          const last=[...state.history].reverse().find(item=>item.role==="assistant");
          if(last)await speakText(last.content);
        }catch(error){status.textContent=error.message;}
      };
      state.recorder.start();button.textContent="■ "+mediaLabels().stopVoice;status.textContent=mediaLabels().busy;
    }catch(error){status.textContent=error.message||"Microphone permission was denied.";}
  });
  document.addEventListener("click",async e=>{
    const button=e.target.closest("#chatImageGen,#chatMusicGen");if(!button)return;
    const input=document.getElementById("chatInput"),status=document.getElementById("chatStatus");
    const prompt=input?.value.trim();if(!prompt){status.textContent=lang()==="fa"?"ابتدا توضیح خروجی را در کادر پیام بنویس.":"Write a prompt in the message box first.";return;}
    if(state.busy)return;state.busy=true;button.disabled=true;status.textContent=mediaLabels().busy;
    try{
      const imageMode=button.id==="chatImageGen";
      const response=await fetch(imageMode?"/api/titan/image/generate":"/api/titan/music/generate",{
        method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":token()},
        body:JSON.stringify({prompt,size:"1024x1024",duration:20,format:"wav"})
      });
      if(!response.ok){const error=await response.json().catch(()=>({}));throw new Error(error.message||error.error||"Local generation failed.");}
      const url=URL.createObjectURL(await response.blob());
      state.history.push({role:"user",content:prompt},{role:"assistant",content:"",mediaUrl:url,mediaType:imageMode?"image":"audio"});
      input.value="";renderMessages();status.textContent=t().privacy;
    }catch(error){status.textContent=error.message;}
    finally{state.busy=false;button.disabled=false;}
  });
  document.addEventListener("click",async e=>{if(!e.target.closest("#chatSpeak"))return;const last=[...state.history].reverse().find(x=>x.role==="assistant");if(!last)return;try{const r=await fetch("/api/titan/audio/speech",{method:"POST",headers:{"Content-Type":"application/json","X-CSRFToken":token()},body:JSON.stringify({text:last.content.slice(0,8000)})});if(!r.ok){const d=await r.json().catch(()=>({}));throw new Error(d.message||"Speech generation failed");}const audio=new Audio(URL.createObjectURL(await r.blob()));await audio.play();}catch(err){const status=document.getElementById("chatStatus");if(status)status.textContent=err.message;}});
  const baseRender=window.render;if(typeof baseRender==="function"){window.render=function(page,sub){if((page||"home")==="chat"){document.querySelectorAll("nav a").forEach(a=>a.classList.toggle("active",a.dataset.page==="chat"));renderChat();location.hash="chat";}else baseRender(page,sub);};}
  document.addEventListener("submit",e=>{if(e.target?.id!=="chatForm")return;e.preventDefault();const input=document.getElementById("chatInput");if(!input?.value.trim()){document.getElementById("chatVoice")?.click();return;}sendMessage(input.value);});
  function syncComposer(){const input=document.getElementById("chatInput"),send=document.getElementById("chatSend");if(!input||!send)return;const hasText=!!input.value.trim();send.textContent=hasText?"↑":"◖";send.classList.toggle("has-text",hasText);send.setAttribute("aria-label",hasText?t().send:mediaLabels().voice);input.style.height="auto";input.style.height=Math.min(input.scrollHeight,170)+"px";}
  document.addEventListener("input",e=>{if(e.target?.id==="chatInput")syncComposer();});
  document.addEventListener("click",e=>{if(e.target.closest("#chatToolsToggle")){const menu=document.getElementById("chatToolsMenu");if(menu)menu.hidden=!menu.hidden;return;}const action=e.target.closest("[data-chat-action]");if(action){document.getElementById(action.dataset.chatAction)?.click();const menu=document.getElementById("chatToolsMenu");if(menu)menu.hidden=true;return;}if(!e.target.closest("#chatToolsMenu")){const menu=document.getElementById("chatToolsMenu");if(menu)menu.hidden=true;}});
  document.addEventListener("keydown",e=>{if(e.target?.id==="chatInput"&&e.key==="Enter"&&!e.shiftKey){e.preventDefault();sendMessage(e.target.value);}});
  document.addEventListener("click",async e=>{if(e.target.closest("#chatNew")){await newConversation();return;}const open=e.target.closest("[data-open-chat]");if(open){await openConversation(Number(open.dataset.openChat));return;}const del=e.target.closest("[data-delete-chat]");if(del){if(!confirm(t().confirmDelete))return;try{await api("/api/chat/conversations/"+del.dataset.deleteChat,{method:"DELETE"});if(state.conversationId===Number(del.dataset.deleteChat))await newConversation();await refreshList();}catch(err){alert(err.message);}}});
})();
