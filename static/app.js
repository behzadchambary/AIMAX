const form=document.getElementById("chatForm");
const input=document.getElementById("prompt");
const send=document.getElementById("send");
const messages=document.getElementById("messages");

function bubble(text,kind,label){
  const el=document.createElement("div");
  el.className="msg "+kind;
  if(label){const tag=document.createElement("div");tag.className="provider";tag.textContent=label;el.appendChild(tag);}
  const body=document.createElement("div");body.textContent=text;el.appendChild(body);
  messages.appendChild(el);el.scrollIntoView({behavior:"smooth",block:"end"});return el;
}
form.addEventListener("submit",async e=>{
  e.preventDefault();
  const message=input.value.trim();if(!message)return;
  bubble(message,"user");input.value="";send.disabled=true;
  const waiting=bubble("در حال دریافت پاسخ از موتورهای متصل...","ai","AIMAX");
  try{
    const res=await fetch("/api/chat",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({message})});
    const data=await res.json();if(!res.ok)throw new Error(data.error||"خطا در ارتباط با سرور");
    waiting.innerHTML="";
    const main=document.createElement("div");main.textContent=data.answer||"پاسخی دریافت نشد.";waiting.appendChild(main);
    (data.results||[]).forEach(item=>{
      const section=document.createElement("div");section.style.marginTop="14px";
      const title=document.createElement("div");title.className="provider";title.textContent=item.provider+(item.ok?"":" · ناموفق");
      const content=document.createElement("div");content.textContent=item.text;
      section.append(title,content);waiting.appendChild(section);
    });
  }catch(err){waiting.textContent="ارتباط برقرار نشد: "+err.message;}
  finally{send.disabled=false;input.focus();}
});
input.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey){e.preventDefault();form.requestSubmit();}});
