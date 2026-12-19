const tools=[
['✧','AI Chat','chat','Conversation and reasoning'],
['▣','Game Studio','game_studio','Build 2D and 3D games'],
['⌘','Website Builder','website_builder','Design and build websites'],
['▤','App Builder','app_builder','Create mobile and web apps'],
['▧','Image Studio','image_studio','Generate and edit images'],
['▶','Video Studio','video_studio','Create films and animations'],
['♫','Music & Voice','music_voice','Music, sound and voice'],
['✎','Content Studio','content_studio','Writing and content creation'],
['</>','Code Assistant','code_assistant','Write, explain and debug code'],
['▱','File Analyzer','file_analyzer','Analyze documents and files'],
['⌕','Web Search','web_search','Research and discover information'],
['▥','Data Analysis','data_analysis','Analyze data and create charts'],
['▦','OCR Studio','ocr','Extract text from images'],
['⟳','AI Workflow','workflow','Automate multi-step tasks'],
['⇩','Export Center','export_center','Export projects and files'],
['◈','Smart Memory','smart_memory','Manage project knowledge'],
['◇','Model Center','model_center','Choose AI models'],
['文','Translation Studio','translation','Translate and localize'],
['▤','Document Creator','document_creator','Create professional documents'],
['♧','Notification Center','notification_center','Manage alerts and updates'],
['⬡','3D Studio','three_d_studio','Modeling, scenes and assets'],
['✥','Design Studio','design_studio','Branding and visual design'],
['↗','Marketing Studio','marketing_studio','Campaigns and marketing assets'],
['▤','Presentation Studio','presentation_studio','Slides and presentations'],
['♙','Character Studio','character_studio','Characters and concept design'],
['◌','Animation Studio','animation_studio','2D and 3D animation'],
['✦','AI Agent Studio','ai_agent_studio','Create task-specific AI agents'],
['▦','Database Studio','database_studio','Data models and database design']
];
const admin=['Dashboard','Users','Subscriptions','AI Tools','Appearance','AI Models & Providers','Credits & Limits','Payments & Gateway','Admin Wallet & Revenue','Market','Orders & Collaboration','Files & Exports','History & Memory','Notifications & Messages','Languages & Translations','Security & Access','Support & Reports','Infrastructure','Releases & Updates','General Settings & Audit','Manager Assistant'];
const pages={home:['What ideas do you have?','Your creative workspace. Choose a tool and start building.'],chat:['AI Chat','Your AI conversation workspace. A configured provider is required for live responses.'],market:['AIMAX Market','Discover approved digital products or submit your own product for review.'],account:['Account','Sign in or create an account to save projects and use generation tools.'],subscription:['Subscription','Choose a plan. Real payment checkout is not active until a payment gateway is configured.'],transactions:['Transactions','Your payment and marketplace transaction history will appear here after authentication.'],support:['Support','Get help from AIMAX support. Live support integrations are not configured yet.'],projects:['Project Workspace','Your saved projects will appear here after you sign in.'],admin:['Admin Panel','Restricted area. Server-side owner/admin authorization is required.'],settings:['Settings','Manage your AIMAX preferences and workspace settings.'],wallet:['Wallet & Revenue','Your wallet and revenue records will appear here after account and payment services are configured.']};
const toolStyles={
 game_studio:{styles:['Horror','Survival','Open World','Racing','Action','Adventure','RPG','FPS','TPS','Platformer','Puzzle','Stealth','Strategy','Simulation','Sports','Fighting','Battle Royale','Sandbox','Story-driven','Sci-fi','Fantasy','Post-apocalyptic','Historical','Co-op','Multiplayer','Realistic','Stylized','Voxel','Anime','Cinematic','Soulslike','Roguelike','Metroidvania','Survival horror','Tactical','Arcade','Rhythm','Tower defense','City builder','Driving simulator','Space exploration']},
 website_builder:{styles:['Minimal','Modern','Corporate','Luxury','E-commerce','Portfolio','Gaming','Cinema','Editorial','Dashboard','Brutalist','Glassmorphism','Neumorphism','Cyberpunk','Retro','Futuristic','3D immersive','Landing page','Marketplace','Educational','SaaS','Magazine','Architecture','Restaurant','Travel','Real estate','Creative agency','Dark classic']},
 app_builder:{styles:['Social','E-commerce','Education','Finance','Productivity','Health & fitness','Entertainment','AI-powered','Business','Community','Travel','Food delivery','Marketplace','Dashboard','Minimal','Modern','Luxury','Gaming','Utility','Booking','Learning','Personal finance','Lifestyle','Media']},
 video_studio:{styles:['Cinematic','Documentary','Animation','Anime','Realistic','Commercial','Music video','Sci-fi','Fantasy','Horror','Action','Drama','Travel film','Vlog','Educational','Vintage','Stop motion','3D animation','2D animation','Motion graphics','Trailer','Short film','Wedding','Product showcase','Timelapse']},
 image_studio:{styles:['Photorealistic','3D render','Anime','Cartoon','Digital painting','Oil painting','Watercolor','Pixel art','Comic book','Cyberpunk','Fantasy','Surreal','Minimal','Product photography','Cinematic','Vintage','Isometric','Low-poly','Concept art','Architecture','Editorial','Portrait','Macro','Papercraft','Clay render','Gothic']},
 music_voice:{styles:['Pop','Rock','Hip-hop','Rap','Classical','Electronic','EDM','Jazz','Blues','Ambient','Orchestral','Cinematic score','Traditional','Folk','Lo-fi','R&B','Metal','Acoustic','Podcast voice','Narration','Soul','House','Techno','Reggae','World music','Choir']},
 content_studio:{styles:['Professional','Educational','Persuasive','Storytelling','SEO','Social media','Journalistic','Conversational','Humorous','Luxury brand','Technical','Inspirational','Documentary','Marketing','Academic','Scriptwriting','Product description','Newsletter']},
 code_assistant:{styles:['Clean architecture','Minimal implementation','Performance-first','Secure-by-design','Accessible','API-first','Microservices','Monolith','Mobile-first','Test-driven','Documented','Beginner-friendly','Scalable','Cloud-native']},
 three_d_studio:{styles:['Realistic','Low-poly','High-poly','Stylized','Voxel','Isometric','Architectural','Product visualization','Sci-fi','Fantasy','Organic sculpt','Hard surface','Game-ready','Photorealistic']},
 design_studio:{styles:['Swiss design','Minimal','Luxury','Editorial','Corporate','Bauhaus','Art deco','Retro','Brutalist','Futuristic','Cyberpunk','Japanese minimal','Geometric','Hand-drawn','Vintage','Modern classic']},
 marketing_studio:{styles:['Premium brand','Minimal campaign','Luxury campaign','Playful','Corporate','Editorial','Social-first','Performance marketing','Storytelling','Product launch','Influencer','Email campaign','SEO content']},
 presentation_studio:{styles:['Minimal','Corporate','Pitch deck','Editorial','Academic','Investor presentation','Luxury','Data-driven','Modern classic','Creative','Futuristic','Educational']},
 character_studio:{styles:['Realistic','Stylized','Anime','Cartoon','Fantasy','Sci-fi','Historical','Horror','Low-poly','Pixel art','Comic book','Creature design','Heroic','Villain','Chibi']},
 animation_studio:{styles:['2D traditional','2D vector','3D realistic','3D stylized','Anime','Stop motion','Motion graphics','Claymation','Pixel animation','Cutout','Frame-by-frame','Cinematic']},
 ai_agent_studio:{styles:['Research agent','Coding agent','Creative agent','Customer support','Personal assistant','Data analyst','Workflow agent','Multi-agent team','Autonomous planner']},
 database_studio:{styles:['Relational','Document database','Graph database','Time-series','Analytics warehouse','Event-driven','High availability','Cloud-native','Small business','Enterprise']},
 default:{styles:['Modern','Minimal','Professional','Creative','Realistic','Stylized','Futuristic','Classic','Luxury','Cinematic','Educational','Experimental','Accessible','High-performance']}
};
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));}
function tile(icon,title,desc='',action=''){return `<article class="tile" ${action?`data-open="${esc(action)}"`:''}><span class="tile-icon">${icon}</span><strong>${esc(title)}</strong>${desc?`<small>${esc(desc)}</small>`:''}<span class="tile-arrow">↗</span></article>`}
function render(page='home',sub=''){
 let v=document.getElementById('view');
 document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('active',a.dataset.page===page));
 if(page==='home'||page==='tools'){
  v.innerHTML=`<section class="hero"><p class="eyebrow">AIMAX INTELLIGENCE PLATFORM</p><h1>${page==='home'?'What ideas do you have?':'Explore all creative tools'}</h1><p class="muted">${page==='home'?'From your first idea to a finished creation — build with intelligent specialist workspaces.':'Choose a dedicated workspace. Every tool includes its own configuration and specialist assistant.'}</p><div class="quick-prompt"><textarea id="prompt" placeholder="Describe an idea, ask a question, or tell AIMAX what you want to create..."></textarea><div class="quick-actions"><button type="button" class="icon-button" aria-label="Add attachment">＋</button><button type="button" class="icon-button" aria-label="Voice input">♬</button><button class="primary" id="send">Start with AI ↗</button></div></div></section><div class="section-heading"><div><p class="eyebrow">CREATE • DESIGN • BUILD</p><h2>${page==='home'?'Creative Studio':'All AIMAX tools'}</h2></div><span class="count-pill">${tools.length} SPECIALIST TOOLS</span></div><div class="grid tool-grid">${tools.map(t=>tile(t[0],t[1],t[3],t[2])).join('')}</div>${page==='home'?`<div class="feature-row"><article class="feature-card"><span>◈</span><div><b>Project Workspace</b><small>Continue projects, manage versions and exports.</small></div><button data-page="projects">Open ↗</button></article><article class="feature-card"><span>◇</span><div><b>AIMAX Market</b><small>Discover, publish and sell digital products.</small></div><button data-page="market">Explore ↗</button></article></div>`:''}`;
 } else if(tools.some(t=>t[2]===page)){
  const t=tools.find(t=>t[2]===page),cfg=toolStyles[page]||toolStyles.default;
  v.innerHTML=`<section class="hero tool-hero"><p class="eyebrow">SPECIALIST WORKSPACE</p><h1>${t[1]}</h1><p class="muted">${t[3]}. Configure your creative direction, describe the result, or work with your dedicated assistant.</p></section><section class="panel creation-panel"><div class="panel-title"><span class="step-number">01</span><div><h2>Creative direction</h2><p class="muted">Choose one or more styles. Combine them to create your own visual or functional direction.</p></div></div><div class="style-grid">${cfg.styles.map((x,i)=>`<label class="style-option"><input type="checkbox" name="styleChoice" value="${esc(x)}"><span>${esc(x)}</span></label>`).join('')}</div><label class="field-label" for="customStyle">Custom style / mixed direction</label><input class="field" id="customStyle" placeholder="e.g. cinematic cyberpunk + realistic + vintage"><div class="settings-grid"><div><label class="field-label" for="dimension">Output dimension</label><select class="field" id="dimension"><option value="auto">Let AIMAX decide</option><option value="2D">2D</option><option value="3D">3D</option><option value="not_applicable">Not applicable</option></select></div><div><label class="field-label" for="quality">Quality</label><select class="field" id="quality"><option value="standard">Standard</option><option value="high" selected>High</option><option value="ultra">Ultra</option><option value="maximum">Highest available</option></select></div></div><label class="field-label" for="task">Describe what you want to create</label><textarea class="field" id="task" placeholder="Describe your idea, required features, audience, platform, mood and details..."></textarea><div class="actions"><button class="primary" id="runTool">Prepare creation request ↗</button><button data-page="tools">All tools</button></div><p id="toolStatus" class="notice">Your configuration is prepared for the selected tool. Live generation requires a connected production provider.</p></section><section class="panel assistant-panel"><div class="assistant-heading"><div><p class="eyebrow">YOUR SPECIALIST AI</p><h2>${t[1]} Assistant</h2><p class="muted">Plan, create, troubleshoot and improve this project with an assistant dedicated to ${t[1]}.</p></div><span class="assistant-mark">✦</span></div><div class="assistant-capabilities"><span>Idea development</span><span>Step-by-step guidance</span><span>Project analysis</span><span>Revision planning</span></div><div id="assistantLog" class="assistant-log" aria-live="polite"><div class="assistant-message">Welcome to your ${esc(t[1])} assistant. Describe your goal, ask for a plan, or explain what you could not build yourself. I can help structure the work; live AI responses require provider configuration.</div></div><textarea class="field" id="assistantPrompt" placeholder="Ask your ${esc(t[1])} assistant to help build or improve something..."></textarea><div class="actions"><button class="primary" id="askAssistant">Ask specialist assistant ↗</button></div><p class="hint">The assistant endpoint is ready; a real AI provider must be connected before it can generate answers or modify project files.</p></section>`;
 } else if(page==='admin'){
  v.innerHTML=`<section class="hero"><p class="eyebrow">SECURE CONTROL CENTER</p><h1>${esc(sub||'Admin Panel')}</h1><p class="muted">20 independent management areas plus the manager assistant.</p></section><div class="grid admin-grid">${admin.map((x,i)=>tile('▣',x,'Open management workspace','admin_'+i)).join('')}</div>`;
 } else if(page.startsWith('admin_')){
  let x=admin[Number(page.split('_')[1])];v.innerHTML=`<section class="hero"><p class="eyebrow">ADMINISTRATION</p><h1>${esc(x)}</h1></section><section class="panel"><p>Dedicated ${esc(x)} management workspace.</p><p class="notice">This module is scaffolded in the foundation. Production operations require completed backend services, database persistence and server-side authorization.</p><button data-page="admin">Back to Admin Panel</button></section>`;
 } else {
  let p=pages[page]||['AIMAX','Workspace'];v.innerHTML=`<section class="hero"><p class="eyebrow">AIMAX WORKSPACE</p><h1>${esc(p[0])}</h1><p class="muted">${esc(p[1])}</p></section><section class="panel"><p class="notice">This page is part of the interface foundation. Connect and configure the required backend service to enable live operations.</p><div class="actions"><button data-page="home">Home</button><button data-page="tools">All tools</button></div></section>`;
 }
 location.hash=page;
}
document.getElementById('view').addEventListener('click',e=>{
 const p=e.target.closest('[data-page]'),o=e.target.closest('[data-open]');
 if(p)render(p.dataset.page);else if(o)render(o.dataset.open);
});
document.getElementById('navigation').addEventListener('click',e=>{let a=e.target.closest('[data-page]');if(a){e.preventDefault();render(a.dataset.page);document.getElementById('sidebar').classList.remove('open')}});
document.getElementById('menu').onclick=()=>document.getElementById('sidebar').classList.toggle('open');
document.getElementById('view').addEventListener('click',async e=>{
 if(e.target.id==='send'){alert('Live AI chat requires a configured provider. Your prompt has not been sent to an AI model.');return;}
 if(e.target.id==='runTool'){
  const code=location.hash.replace('#','')||'home';
  const selected=[...document.querySelectorAll('input[name=styleChoice]:checked')].map(x=>x.value);
  const payload={description:document.getElementById('task')?.value||'',styles:selected,custom_style:document.getElementById('customStyle')?.value||'',dimension:document.getElementById('dimension')?.value||'auto',quality:document.getElementById('quality')?.value||'high'};
  const status=document.getElementById('toolStatus');if(!payload.description.trim()){status.textContent='Please describe what you want to create first.';return;}
  status.textContent='Sending the structured request to the tool endpoint. A configured provider is required for actual generation.';
  try{const r=await fetch(`/api/tools/${code}/run`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});const d=await r.json();status.textContent=d.message||d.error||'Provider unavailable. No generation was performed.';}catch(err){status.textContent='Could not contact AIMAX server. Your request has not been generated.';}
 }
 if(e.target.id==='askAssistant'){
  const prompt=document.getElementById('assistantPrompt'),log=document.getElementById('assistantLog'),q=prompt?.value.trim();if(!q)return;
  const user=document.createElement('div');user.className='assistant-message user-message';user.textContent=q;log.appendChild(user);prompt.value='';
  const answer=document.createElement('div');answer.className='assistant-message';answer.textContent='Connecting to the specialist assistant...';log.appendChild(answer);log.scrollTop=log.scrollHeight;
  try{const code=location.hash.replace('#','');const r=await fetch(`/api/tools/${code}/assistant`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:q})});const d=await r.json();answer.textContent=d.message||d.error||'The specialist AI provider is unavailable.';}catch(err){answer.textContent='Could not contact AIMAX server. No AI response was generated.';}
  log.scrollTop=log.scrollHeight;
 }
});
let fa=false;
document.getElementById('lang').onclick=()=>{fa=!fa;document.documentElement.lang=fa?'fa':'en';document.documentElement.dir=fa?'rtl':'ltr';alert(fa?'رابط راست‌چین فعال شد؛ ترجمه کامل همه متن‌ها هنوز تکمیل نشده است.':'English layout enabled.');};
render();
