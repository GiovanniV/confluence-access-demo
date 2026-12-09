(() => {
  const {graph: {nodes, edges, guide}, statuses} = JSON.parse(document.querySelector('#model').textContent);
  const $ = selector => document.querySelector(selector);
  const canvas = $('#graph'), ctx = canvas.getContext('2d'), map = $('#map'), targets = $('#targets');
  const colors = {local:'#8df1d6',identity:'#8dbaff',space:'#c6a7ff',proof:'#ffd184'};
  const edgeColors = {flow:colors.local,membership:colors.identity,permission:colors.space,proof:colors.proof};
  let yaw = -.10, pitch=.14, selected = guide.includes(location.hash.slice(1)) ? location.hash.slice(1) : 'console', drag;
  const buttons = {};
  const stars = Array.from({length:73},(_,i) => [((i*131)%997)/997,((i*241)%991)/991,(i%5+1)/22]);
  for (const [id,node] of Object.entries(nodes)) {
    const button = document.createElement('button');
    button.type='button';button.className='node '+node.layer;button.textContent=node.label;
    button.addEventListener('click',()=>pick(id));buttons[id]=button;targets.append(button);
  }
  function link(label, url, external) {
    const a = document.createElement('a');
    a.textContent=label;a.href=url;
    if(external){a.target='_blank';a.rel='noopener noreferrer';a.textContent+=' ↗';}
    return a;
  }
  function inspect() {
    const node=nodes[selected], index=guide.indexOf(selected), status=statuses[selected];
    $('#step').textContent='STEP '+node.order+' / 08';
    $('#heading').textContent=node.label;
    $('#explanation').textContent=node.explanation;
    const box=$('#receipt'), actions=$('#actions');actions.replaceChildren();
    box.hidden=!status;
    if(status)box.textContent=status.status+(status.at ? ' · '+new Date(status.at).toLocaleString() : '');
    for(const action of node.actions)actions.append(link(action.label,action.url,action.external));
    if(status?.url)actions.append(link('Open confirmed Confluence destination',status.url,true));
    $('#prev').disabled=index===0;$('#next').disabled=index===guide.length-1;
    for(const [key,button] of Object.entries(buttons))button.setAttribute('aria-pressed',key===selected);
    for(const button of document.querySelectorAll('[data-step]'))button.setAttribute('aria-pressed',button.dataset.step===selected);
  }
  function pick(id) {
    if(!nodes[id])return;
    selected=id;history.replaceState(null,'','#'+id);inspect();draw();
  }
  function project([x,y,z], width,height) {
    const X=x*Math.cos(yaw)+z*Math.sin(yaw), Z=-x*Math.sin(yaw)+z*Math.cos(yaw);
    const Y=y*Math.cos(pitch)-Z*Math.sin(pitch), depth=y*Math.sin(pitch)+Z*Math.cos(pitch);
    const perspective=9/(9-depth), scale=Math.min(width/8.9,height/4.25);
    return {x:width*.49+X*scale*perspective,y:height*.51-Y*scale*perspective,z:depth};
  }
  function draw() {
    const {width,height}=map.getBoundingClientRect();
    if(width===0||height===0)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    if(canvas.width!==Math.round(width*dpr)||canvas.height!==Math.round(height*dpr)){
      canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
    }
    const coords={};
    for(const [id,node] of Object.entries(nodes)){
      const pos=project(node.point,width,height);coords[id]=pos;
      const button=buttons[id];button.style.left=pos.x+'px';button.style.top=pos.y+'px';
      button.style.zIndex=id===selected?50:Math.round(pos.z*3+20);
    }
    if(!ctx)return;
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
    for(const [x,y,alpha] of stars){ctx.globalAlpha=alpha;ctx.fillStyle='#d6e5ff';ctx.fillRect(x*width,y*height,1.4,1.4);}
    for(const [from,to,,kind] of edges){
      const a=coords[from],b=coords[to], active=from===selected||to===selected;
      const angle=Math.atan2(b.y-a.y,b.x-a.x);
      const tipX=b.x-Math.cos(angle)*Math.min(width/15,58),tipY=b.y-Math.sin(angle)*Math.min(width/15,58);
      ctx.globalAlpha=active?.9:.31;ctx.lineWidth=active?2:1;ctx.strokeStyle=edgeColors[kind];ctx.fillStyle=edgeColors[kind];
      ctx.setLineDash(kind==='membership'?[4,5]:[]);ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(tipX,tipY);ctx.stroke();
      ctx.beginPath();ctx.moveTo(tipX,tipY);
      ctx.lineTo(tipX-8*Math.cos(angle-.48),tipY-8*Math.sin(angle-.48));
      ctx.lineTo(tipX-8*Math.cos(angle+.48),tipY-8*Math.sin(angle+.48));ctx.closePath();ctx.fill();
    }
    ctx.globalAlpha=1;ctx.setLineDash([]);
  }
  for(const b of document.querySelectorAll('[data-step]'))b.addEventListener('click',()=>pick(b.dataset.step));
  $('#prev').onclick=()=>pick(guide[guide.indexOf(selected)-1]);
  $('#next').onclick=()=>pick(guide[guide.indexOf(selected)+1]);
  $('#left').onclick=()=>{yaw-=.22;draw();};
  $('#right').onclick=()=>{yaw+=.22;draw();};
  $('#reset').onclick=()=>{yaw=-.10;pitch=.14;draw();};
  map.addEventListener('pointerdown',e=>{if(e.target.closest('button'))return;drag=[e.clientX,e.clientY];map.setPointerCapture(e.pointerId);});
  map.addEventListener('pointermove',e=>{if(!drag)return;yaw+=(e.clientX-drag[0])*.009;pitch=Math.max(-1,Math.min(1,pitch+(e.clientY-drag[1])*.009));drag=[e.clientX,e.clientY];draw();});
  for(const event of ['pointerup','pointercancel','lostpointercapture'])map.addEventListener(event,()=>{drag=null;});
  window.addEventListener('hashchange',()=>{const id=location.hash.slice(1);if(guide.includes(id)){selected=id;inspect();draw();}});
  if(window.ResizeObserver)new ResizeObserver(draw).observe(map);else window.addEventListener('resize',draw);
  async function update(){
    try{
      const r=await fetch('/demo-status',{cache:'no-store'});
      if(!r.ok)return;
      Object.assign(statuses,await r.json());
      if(!$('#actions').contains(document.activeElement))inspect();
    }catch{/* preserve last readback */}
  }
  inspect();draw();setInterval(update,4000);
})();
