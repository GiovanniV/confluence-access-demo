// I draw the route and move the selected stop without asking Atlassian for anything. Buttons and
// deep links update the same selection as the canvas so I can jump to a step during a question,
// then return to the walkthrough.
// Giovanni Venegas · Design and implementation review notes.
(() => {
  // Flask sends only presentation data and approved links. I never use this model to decide a user's Confluence permissions.
  const {nodes, edges, guide, view} = JSON.parse(document.querySelector('#model').textContent);
  const $ = selector => document.querySelector(selector);
  const canvas = $('#graph'), ctx = canvas.getContext('2d'), map = $('#map'), targets = $('#targets');
  const colors = {local:'#65d7d8',identity:'#9bd5ff',space:'#c5b4ff',proof:'#ffd496'};
  const edgeColors = {flow:colors.local,membership:colors.identity,permission:colors.space,proof:colors.proof};
  // The selected stop may be shared as a URL fragment. I validate it against the list and start at the first stop if it is unknown.
  let yaw = -.10, pitch=.14, selected = guide.includes(location.hash.slice(1)) ? location.hash.slice(1) : guide[0], drag;
  const buttons = {};
  // I generate a stable chart background without loading imagery or making a network request.
  const stars = Array.from({length:73},(_,i) => [((i*131)%997)/997,((i*241)%991)/991,(i%5+1)/22]);
  // I use real DOM buttons over the canvas so the beacons support keyboard navigation and accessible labels.
  for (const [id,node] of Object.entries(nodes)) {
    const button = document.createElement('button');
    button.type='button';button.className='node '+node.layer;
    button.setAttribute('aria-label',node.order+' '+node.label);
    const marker=document.createElement('b'), title=document.createElement('span');
    marker.textContent=node.order;title.textContent=node.short;button.append(marker,title);
    button.addEventListener('click',()=>pick(id));buttons[id]=button;targets.append(button);
  }
  // Source and Confluence links open separately to keep the presenter on the current stop.
  function link(label, url, external) {
    const a = document.createElement('a');
    a.textContent=label;a.href=url;
    if(external){a.target='_blank';a.rel='noopener noreferrer';a.textContent+=' ↗';}
    return a;
  }
  // A single selected node feeds the progress, evidence, speaker copy and links. This keeps the chart and the text in sync.
  function inspect() {
    const node=nodes[selected], index=guide.indexOf(selected);
    $('#step').textContent='STOP '+node.order+' / '+String(guide.length).padStart(2,'0');
    $('#route-progress').value=index+1;
    for(const field of ['actor','artifact','narrative','detail']){
      const element=$('#'+field);
      if(element)element.textContent=node[field];
    }
    // What: populate the decision questions and ownership from the selected ferry stop.
    // Why: beacons, Next, and the written decision trail must always tell the same story.
    if(node.decision){
      for(const [field,value] of Object.entries(node.decision))$('#decision-'+field).textContent=value;
    }
    $('#heading').textContent=node.label;
    // I set text as textContent rather than treating the contents as HTML. The URLs come from the server-built model.
    const box=$('#receipt'), actions=$('#actions');actions.replaceChildren();
    box.textContent=node.evidence;
    for(const action of node.actions)actions.append(link(action.label,action.url,action.external));
    $('#prev').disabled=index===0;$('#next').disabled=index===guide.length-1;
    for(const [key,button] of Object.entries(buttons))button.setAttribute('aria-pressed',key===selected);
    for(const button of document.querySelectorAll('[data-step]')){
      button.setAttribute('aria-pressed',button.dataset.step===selected);
      button.dataset.past=String(guide.indexOf(button.dataset.step)<index);
    }
  }
  // Changing stops updates the local URL fragment for sharing; it never invokes a Confluence API.
  function pick(id) {
    if(!nodes[id])return;
    selected=id;history.replaceState(null,'','#'+id);inspect();draw();
  }
  // I rotate the 3D coordinates, then apply a bounded perspective scale to place the beacon on the 2D chart.
  function project([x,y,z], width,height) {
    const X=x*Math.cos(yaw)+z*Math.sin(yaw), Z=-x*Math.sin(yaw)+z*Math.cos(yaw);
    const Y=y*Math.cos(pitch)-Z*Math.sin(pitch), depth=y*Math.sin(pitch)+Z*Math.cos(pitch);
    const perspective=9/(9-depth), scale=Math.min(width/6.9,height/5.35);
    return {x:width*.49+X*scale*perspective,y:height*.51-Y*scale*perspective,z:depth};
  }
  // I size the canvas for the actual screen density but cap it so a high-resolution display does not allocate unnecessary pixels.
  function draw() {
    const {width,height}=map.getBoundingClientRect();
    if(width===0||height===0)return;
    const dpr=Math.min(window.devicePixelRatio||1,2);
    if(canvas.width!==Math.round(width*dpr)||canvas.height!==Math.round(height*dpr)){
      canvas.width=Math.round(width*dpr);canvas.height=Math.round(height*dpr);
    }
    // I compute each point once per frame and use the same coordinates for accessible buttons and route lines.
    const coords={};
    for(const [id,node] of Object.entries(nodes)){
      const pos=project(node.point,width,height);coords[id]=pos;
      const button=buttons[id];button.style.left=pos.x+'px';button.style.top=pos.y+'px';
      button.style.zIndex=id===selected?50:Math.round(pos.z*3+20);
    }
    if(!ctx)return;
    ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,width,height);
    const center = {x: width*.5, y: height*.49};
    ctx.strokeStyle='#76b3c2';ctx.globalAlpha=.18;ctx.lineWidth=1;
    for (const radius of [.12,.21,.30,.39]) {
      ctx.beginPath();ctx.ellipse(center.x,center.y,width*radius,height*radius,0,0,Math.PI*2);ctx.stroke();
    }
    ctx.beginPath();ctx.moveTo(0,center.y);ctx.lineTo(width,center.y);ctx.moveTo(center.x,0);ctx.lineTo(center.x,height);ctx.stroke();
    for(const [x,y,alpha] of stars){ctx.globalAlpha=alpha;ctx.fillStyle='#b8ecf8';ctx.fillRect(x*width,y*height,1.4,1.4);}
    if(view==='ferry'){
      // A vessel silhouette anchors the shipping chart without competing with the waypoints.
      const unit=Math.min(width*.22,height*.32), x=center.x,y=center.y;
      ctx.globalAlpha=.22;ctx.strokeStyle='#9de2ea';ctx.fillStyle='#184256';
      ctx.beginPath();ctx.moveTo(x-unit,y+unit*.18);ctx.lineTo(x+unit*.68,y+unit*.18);
      ctx.lineTo(x+unit,y-unit*.05);ctx.lineTo(x+unit*.57,y-unit*.05);
      ctx.lineTo(x+unit*.38,y-unit*.27);ctx.lineTo(x-unit*.53,y-unit*.27);
      ctx.lineTo(x-unit*.65,y-unit*.05);ctx.lineTo(x-unit*.96,y-unit*.05);ctx.closePath();ctx.fill();ctx.stroke();
      ctx.beginPath();ctx.moveTo(x-unit*.72,y+unit*.29);ctx.lineTo(x+unit*.80,y+unit*.29);ctx.stroke();
    }
    // I emphasize the current route and use separate line treatments for workflow and permissions.
    const activeAt=guide.indexOf(selected);
    // Alternate visual grammars: harbor routes for the ferry; tier markers for access.
    if(view==='access' && width>570){
      ctx.font='600 10px ui-monospace,monospace';ctx.fillStyle='#b9e0ec';ctx.globalAlpha=.62;
      const bands=[['SITE',coords.site.y],['SPACES',(coords.collaborative.y+coords.restricted.y)/2],['PAGES',(coords.private.y+coords.register.y)/2]];
      for(const [label,y] of bands){
        ctx.fillText(label,14,y-10);ctx.strokeStyle='#82b4ca';ctx.lineWidth=1;
        ctx.globalAlpha=.25;ctx.setLineDash([2,5]);ctx.beginPath();ctx.moveTo(14,y);ctx.lineTo(width-14,y);ctx.stroke();ctx.globalAlpha=.62;
      }
      ctx.setLineDash([]);
    }
    for(const [from,to,,kind] of edges){
      const a=coords[from],b=coords[to], active=from===selected||to===selected;
      const dx=b.x-a.x,dy=b.y-a.y,angle=Math.atan2(dy,dx);
      const bend=Math.min(Math.hypot(dx,dy)*.15,28),cx=(a.x+b.x)/2-Math.sin(angle)*bend,cy=(a.y+b.y)/2+Math.cos(angle)*bend;
      const arrival=Math.atan2(b.y-cy,b.x-cx);
      const tipX=b.x-Math.cos(arrival)*24,tipY=b.y-Math.sin(arrival)*24;
      const covered=guide.indexOf(to)<=activeAt;
      ctx.globalAlpha=active?.99:covered?.78:.38;ctx.lineWidth=active?2.8:covered?1.8:1.3;ctx.strokeStyle=edgeColors[kind];ctx.fillStyle=edgeColors[kind];
      ctx.setLineDash(kind==='flow'?[]:[5,5]);ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.quadraticCurveTo(cx,cy,tipX,tipY);ctx.stroke();
      ctx.beginPath();ctx.moveTo(tipX,tipY);
      ctx.lineTo(tipX-8*Math.cos(arrival-.48),tipY-8*Math.sin(arrival-.48));
      ctx.lineTo(tipX-8*Math.cos(arrival+.48),tipY-8*Math.sin(arrival+.48));ctx.closePath();ctx.fill();
    }
    ctx.globalAlpha=1;ctx.setLineDash([]);
  }
  // The keyboard-friendly route list and the canvas buttons use the same selection function.
  for(const b of document.querySelectorAll('[data-step]'))b.addEventListener('click',()=>pick(b.dataset.step));
  // I jump back to the inspector from the long-form trail and move keyboard focus with the view.
  for(const jump of document.querySelectorAll('[data-jump-stop]')){
    jump.addEventListener('click',()=>{
      pick(jump.dataset.jumpStop);
      const heading=$('#heading');
      heading.tabIndex=-1;
      heading.focus();
      heading.scrollIntoView({block:'nearest'});
    });
  }
  $('#prev').onclick=()=>pick(guide[guide.indexOf(selected)-1]);
  $('#next').onclick=()=>pick(guide[guide.indexOf(selected)+1]);
  $('#left').onclick=()=>{yaw=Math.max(-.85,yaw-.22);draw();};
  $('#right').onclick=()=>{yaw=Math.min(.85,yaw+.22);draw();};
  $('#reset').onclick=()=>{yaw=-.10;pitch=.14;draw();};
  // I reserve drag for the chart background so selecting a beacon does not rotate it accidentally.
  map.addEventListener('pointerdown',e=>{if(e.target.closest('button'))return;drag=[e.clientX,e.clientY];map.setPointerCapture(e.pointerId);});
  map.addEventListener('pointermove',e=>{if(!drag)return;yaw=Math.max(-.85,Math.min(.85,yaw+(e.clientX-drag[0])*.009));pitch=Math.max(-.45,Math.min(.45,pitch+(e.clientY-drag[1])*.009));drag=[e.clientX,e.clientY];draw();});
  for(const event of ['pointerup','pointercancel','lostpointercapture'])map.addEventListener(event,()=>{drag=null;});
  window.addEventListener('hashchange',()=>{const id=location.hash.slice(1);if(guide.includes(id)){selected=id;inspect();draw();}});
  // I redraw when the display is resized, including when the presenter moves the demo to a different screen.
  if(window.ResizeObserver)new ResizeObserver(draw).observe(map);else window.addEventListener('resize',draw);
  inspect();draw();
})();
