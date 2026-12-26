// The case map: one figure = one failed test in one recorded run. Deterministic (seeded), no DOM.
// Pointing figures keep the elbow bent and low: a straight raised arm reads as a salute.
export const rnd=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const f1=v=>(+v).toFixed(1);
// ---- figure, about 30 units tall. aim = [x,y] in page units, or null for a shrug.
// Pointing: elbow bent, low and clear of the body, forearm on the line to the pump, the other arm hangs. A straight raised arm reads as a salute, a stepped tip as a gun: never draw either.
// o.turn: the same pointing figure, built from parts that CSS swings out of the shrug (.points .swing in globals.css). With .points it is the same picture.
export function figure(x,y,s,aim,o={}){
  const r=o.r||(()=>.5), col=aim==null?'var(--before,#65726C)':o.turn?'currentColor':'var(--ink,#17221E)', halo=o.halo||'var(--block,#D3DDD3)';
  const k=s*(1+(r()-.5)*.14), head=o.filled?col:halo, flip=r()<.5?-1:1;
  const open=`<g transform="translate(${f1(x)},${f1(y)}) scale(${k.toFixed(3)})" fill="none" stroke="${col}" stroke-linecap="round" stroke-linejoin="round">`;
  const body=t=>`<path d="M-4.4,${t} Q0,${t-1.9} 4.4,${t} L3.7,5 L3.5,13.6 L.9,13.6 L0,7 L-.9,13.6 L-3.5,13.6 L-3.7,5Z" fill="${col}" stroke-width=".8"/>`;
  if(aim==null){
    const v=(r()-.5)*1.5, w=(r()-.5)*1.5, arm=(q,d)=>`M${q*3.6},-3.8 L${q*7.4},${f1(3+d)} L${q*12.2},${f1(-.6+d)}`, palm=(q,d)=>`M${q*12.2},${f1(-.6+d)} L${q*16.4},${f1(-1.7+d)}`;
    return open+body(-5)+`<path d="${arm(-1,v)} ${arm(1,w)}" stroke-width="2.7"/><path d="${palm(-1,v)} ${palm(1,w)}" stroke-width="2.3"/>`+
      `<circle cx="${f1(flip*(1.1+r()*.7))}" cy="-10.4" r="4" fill="${head}" stroke-width="2.2"/></g>`;
  }
  const side=aim[0]>=x?1:-1, sx=side*3.7, sy=-3.1;
  const v=r(), ex=side*(9.3+v*1.1), ey=0.9+r()*1.3, dx=(aim[0]-x)/k-ex, dy=(aim[1]-y)/k-ey, L=Math.hypot(dx,dy)||1, ux=dx/L, uy=dy/L, n=(12.6+r()*1.4)*(1-.16*uy*uy);
  const P=(d,w)=>`${f1(ex+ux*d-uy*w)},${f1(ey+uy*d+ux*w)}`;
  const other=`M${-side*4},-3 L${-side*(5.6+v*1.6)},${f1(2.6+v)} L${-side*(5.2+v)},${f1(7.4+v)}`;
  if(o.turn){
    // Shrugging: the upper arm goes along (3.8,6.8), the forearm along (4.8,-3.6), each on its own side. --a is the way back to there.
    const D=(a,b)=>Math.atan2(b,a)*180/Math.PI, near=d=>((d%360)+540)%360-180, swing=(px,py,a,inner)=>`<g transform="translate(${f1(px)},${f1(py)})"><g class="swing" style="--a:${a.toFixed(0)}deg">${inner}</g></g>`;
    const up=near(D(side*3.8,6.8)-D(ex-sx,ey-sy)), fore=near(D(side*4.8,-3.6)-D(ux,uy)-up);
    const hx=-side*(5.6+v*1.6), hy=2.6+v, lx=-side*(5.2+v)-hx, len=Math.hypot(lx,4.8), hang=near(D(-side*4.8,-3.6)-D(lx,4.8));
    const Q=(d,w)=>`${f1(ux*d-uy*w)},${f1(uy*d+ux*w)}`;
    return open+`<g transform="rotate(${f1(side*(2+4*Math.abs(ux)))} 0 13)">`+body(-4.2)+`<path d="M${-side*4},-3 L${f1(hx)},${f1(hy)}" stroke-width="2.6"/>`+
      swing(hx,hy,hang,`<path class="hang" d="M0,0 L${f1(lx*10.3/len)},${f1(4.8*10.3/len)}" stroke-width="2.6" style="--len:${f1(len)}"/>`)+
      `<circle cx="${f1(ux*1)}" cy="${f1(-11.3+uy*.5)}" r="4.1" fill="${head}" stroke-width="2.2"/></g>`+
      swing(sx,sy,up,`<path d="M0,0 L${f1(ex-sx)},${f1(ey-sy)}" stroke-width="3.1"/>`+
        swing(ex-sx,ey-sy,fore,`<path d="M${Q(0,1.55)} L${Q(n,.95)} A.95,.95 0 0 0 ${Q(n,-.95)} L${Q(0,-1.55)} A1.55,1.55 0 0 0 ${Q(0,1.55)}Z" fill="${col}" stroke-width=".4"/>`))+`</g>`;
  }
  return open+`<g transform="rotate(${f1(side*(2+4*Math.abs(ux)))} 0 13)">`+body(-4.2)+`<path d="${other}" stroke-width="2.6"/><circle cx="${f1(ux*1)}" cy="${f1(-11.3+uy*.5)}" r="4.1" fill="${head}" stroke-width="2.2"/></g>`+
    `<path d="M${sx},${sy} L${f1(ex)},${f1(ey)}" stroke-width="3.1"/>`+
    `<path d="M${P(0,1.55)} L${P(n,.95)} A.95,.95 0 0 0 ${P(n,-.95)} L${P(0,-1.55)} A1.55,1.55 0 0 0 ${P(0,1.55)}Z" fill="${col}" stroke-width=".4"/></g>`;
}
// ---- the pump: a street pump with its handle, about 118 units tall, foot at 0,0
export function pump(x,y,s,o={}){
  const c=o.color||'var(--after,#B8300F)', k=o.paper||'var(--bg,#E4EAE3)';
  return `<g transform="translate(${f1(x)},${f1(y)}) scale(${-s},${s})"><g stroke="${k}" stroke-width="${o.halo??7}" stroke-linejoin="round" stroke-linecap="round" fill="${k}">${o.halo===0?'':shape(k,k)}</g>${shape(c,k)}</g>`;
  function shape(c,k){return `<g fill="${c}" stroke="${c}" stroke-width=".4" stroke-linejoin="miter">`+ // the thin stroke closes the hairlines between the parts
    
    `<path d="M-23,0 L-23,-6 Q-23,-8 -21,-8 L21,-8 Q23,-8 23,-6 L23,0Z"/><path d="M-16,-8 L-13.5,-17 L13.5,-17 L16,-8Z"/>`+
    `<path d="M-9.5,-17 L-8.5,-62 L8.5,-62 L9.5,-17Z"/><rect x="-13" y="-68" width="26" height="6.5" rx="1.5"/>`+
    `<path d="M-11,-68 L-11,-88 L11,-88 L11,-68Z"/><path d="M-14.5,-88 L14.5,-88 L14.5,-92 L-14.5,-92Z"/>`+
    `<path d="M-12.5,-92 Q-11,-104 0,-107 Q11,-104 12.5,-92Z"/><circle cx="0" cy="-110" r="4.6"/></g>`+
    `<g fill="none" stroke="${c}" stroke-linecap="round" stroke-linejoin="round"><path d="M8,-55 L20,-55 Q30,-55 30,-45 L30,-42" stroke-width="8.5" stroke-linecap="butt"/>`+
    `<path d="M-9,-79 C-20,-85 -33,-93 -35,-76 L-38,-40" stroke-width="5.4"/><circle cx="-38.4" cy="-36" r="3.6" fill="${c}" stroke-width="1.5"/></g>`+
    (c===k?'':`<g fill="none" stroke="${k}" stroke-width="1.7"><path d="M-9.2,-24 H9.2 M-11,-73 H11 M-11,-83.5 H11"/><path d="M-3.4,-30 V-50" stroke-linecap="round"/></g>`)}
}
// ---- streets
function sample(p,n=26){const o=[];for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],q=p[i-2]||a,r=p[i+1]||b;
  const c1=[a[0]+(b[0]-q[0])/6,a[1]+(b[1]-q[1])/6],c2=[b[0]-(r[0]-a[0])/6,b[1]-(r[1]-a[1])/6];
  for(let j=i>1?1:0;j<=n;j++){const t=j/n,m=1-t;o.push([m*m*m*a[0]+3*m*m*t*c1[0]+3*m*t*t*c2[0]+t*t*t*b[0],m*m*m*a[1]+3*m*m*t*c1[1]+3*m*t*t*c2[1]+t*t*t*b[1]])}}return o}
const pathD=l=>'M'+l.map(p=>f1(p[0])+','+f1(p[1])).join(' L');
function near(l,x,y){let b=1e9;for(let i=1;i<l.length;i++){const[a,c]=l[i-1],[d,e]=l[i],vx=d-a,vy=e-c,t=Math.max(0,Math.min(1,((x-a)*vx+(y-c)*vy)/(vx*vx+vy*vy||1)));b=Math.min(b,Math.hypot(x-a-vx*t,y-c-vy*t))}return b}
function along(l,t){let L=0;const s=[0];for(let i=1;i<l.length;i++)s.push(L+=Math.hypot(l[i][0]-l[i-1][0],l[i][1]-l[i-1][1]));const w=t*L;let i=1;while(i<s.length-1&&s[i]<w)i++;
  const k=(w-s[i-1])/(s[i]-s[i-1]||1),a=l[i-1],b=l[i],d=Math.hypot(b[0]-a[0],b[1]-a[1])||1;return{x:a[0]+(b[0]-a[0])*k,y:a[1]+(b[1]-a[1])*k,ux:(b[0]-a[0])/d,uy:(b[1]-a[1])/d,L}}
// cfg: w,h,streets{id:{pts,width,name,at,size}},doors{test:[street,t,side]},pump{x,y,s},keepout[[x0,y0,x1,y1]],cell[x,y],fig,turn(radius),counts,seed,plots,margin
export function layout(cfg){
  const {w,h,pump:P,cell,fig}=cfg, R=rnd(cfg.seed||7), o=[], S={};
  for(const[k,s]of Object.entries(cfg.streets)) S[k]={...s,l:sample(s.pts)};
  o.push(`<rect width="${w}" height="${h}" fill="var(--block)"/>`);
  const strokes=(c,x)=>Object.values(S).map(s=>`<path d="${pathD(s.l)}" fill="none" stroke="${c}" stroke-width="${s.width+x}" stroke-linecap="round" stroke-linejoin="round"/>`).join('');
  const sq=(c,x)=>(cfg.square||[]).map(d=>`<path d="${d}" fill="${c}" stroke="${c}" stroke-width="${x}" stroke-linejoin="round"/>`).join('');
  o.push(strokes('var(--rule)',cfg.edge??3)+sq('var(--rule)',(cfg.edge??3)*2)); o.push(strokes('var(--bg)',0)+sq('var(--bg)',0));
  if(cfg.plaza) o.push(`<circle cx="${P.x}" cy="${P.y}" r="${cfg.plaza+(cfg.edge??3)/2}" fill="var(--rule)"/>`+strokes('var(--bg)',0)+sq('var(--bg)',0)+`<circle cx="${P.x}" cy="${P.y}" r="${cfg.plaza}" fill="var(--bg)"/>`);
  for(const e of cfg.keepout||[]) if(e[4]) o.push(e[4]);
  // houses: one small plot per test of that file, both sides of its street
  const D={}, hs=cfg.house||1;
  const inK=(x,y,m=0)=>(cfg.keepout||[]).some(k=>x>k[0]-m&&x<k[2]+m&&y>k[1]-m&&y<k[3]+m);
  const pumpBox=(x,y,c)=>P.s&&x>P.x-46*P.s-c*1.5&&x<P.x+40*P.s+c&&y>P.y-118*P.s-c&&y<P.y+c*1.2;
  const free=(x,y,c,skip)=>!pumpBox(x,y,c*.72)&&Object.entries(S).every(([k,s])=>k===skip||near(s.l,x,y)>s.width/2+c)&&!inK(x,y,c)&&Math.hypot(x-P.x,y-P.y)>(cfg.plaza||0)+c&&!((cfg.labelBox||0)&&x>cfg.labelBox[0]-c&&x<cfg.labelBox[2]+c&&y>cfg.labelBox[1]-c&&y<cfg.labelBox[3]+c);
  for(const[t,[k,u,side]]of Object.entries(cfg.doors)){const s=S[k],a=along(s.l,u),nx=-a.uy*side,ny=a.ux*side,q=s.width/2+6.5*hs;D[t]={x:a.x+nx*q,y:a.y+ny*q,nx,ny,a:Math.atan2(a.uy,a.ux)*180/Math.PI,k}}
  if(cfg.plots!==false) for(const[k,n]of Object.entries(cfg.houses)){const s=S[k];if(!s)continue;const c=[];const bad=Object.values(D).filter(d=>d.k===k);
    for(let i=0;i<220;i++)for(const side of[1,-1]){const a=along(s.l,(i+.5)/220),q=s.width/2+6*hs,x=a.x-a.uy*side*q,y=a.y+a.ux*side*q;
      if(x>8&&x<w-8&&y>8&&y<h-8&&free(x,y,4*hs,k)&&bad.every(d=>Math.hypot(d.x-x,d.y-y)>19*hs)&&c.every(d=>Math.hypot(d.x-x,d.y-y)>17*hs))c.push({x,y,a:Math.atan2(a.uy,a.ux)*180/Math.PI})}
    const m=n-bad.length, step=Math.max(1,c.length/m); for(let i=0,j=0;j<m&&i<c.length;i+=step,j++){const d=c[Math.floor(i)];o.push(`<rect x="${-6.5*hs}" y="${-4*hs}" width="${13*hs}" height="${8*hs}" transform="translate(${f1(d.x)},${f1(d.y)}) rotate(${f1(d.a)})" fill="var(--bg)" stroke="var(--rule)" stroke-width="${1.3*hs}"/>`)}}
  // names lettered along the street
  let id=0; for(const s of Object.values(S)) for(const nm of s.names||[]){const u='st'+(cfg.id||'')+(id++);const l=nm.flip?[...s.l].reverse():s.l;
    o.push(`<path id="${u}" d="${pathD(l)}" fill="none"/><text class="street" font-size="${nm.size||14}" dy=".36em"><textPath href="#${u}" startOffset="${nm.at*100}%" text-anchor="middle">${nm.t}</textPath></text>`)}
  for(const[t,d]of Object.entries(D)) if(!(t in cfg.counts)) o.push(`<rect x="${-6.5*hs}" y="${-4*hs}" width="${13*hs}" height="${8*hs}" transform="translate(${f1(d.x)},${f1(d.y)}) rotate(${f1(d.a)})" fill="var(--bg)" stroke="var(--rule)" stroke-width="${1.3*hs}"/>`); else o.push(`<rect x="${-8.5*hs}" y="${-5*hs}" width="${17*hs}" height="${10*hs}" transform="translate(${f1(d.x)},${f1(d.y)}) rotate(${f1(d.a)})" fill="var(--ink)"/>`);
  // cells, then piles: every figure stands as near to its own door as the block allows
  const C=[],[cx,cy]=cell,m=cfg.margin??.55; let row=0;
  for(let y=cy*m;y<h-cy*m*.9;y+=cy,row++) for(let x=cx*m+(row%2?cx/2:0);x<w-cx*m;x+=cx){
    const X=x+0,Y=y+0;
    if(free(X,Y,(cfg.clear??17)*fig)&&Object.values(D).every(d=>Math.hypot(d.x-X,d.y-Y)>(cfg.doorGap||21)*fig)) C.push({x:X,y:Y})}
  // blocks: flood fill of everything that is not street, so a pile never crosses a road
  const G=5,gw=Math.ceil(w/G)+1,gh=Math.ceil(h/G)+1,B=new Int32Array(gw*gh),SL=Object.values(S);
  for(let j=0;j<gh;j++)for(let i=0;i<gw;i++)if(inK(i*G,j*G)||SL.some(s=>near(s.l,i*G,j*G)<s.width/2+1))B[j*gw+i]=-1;
  let bid=0;for(let k0=0;k0<B.length;k0++){if(B[k0])continue;bid++;const st=[k0];B[k0]=bid;while(st.length){const k=st.pop(),i=k%gw,j=(k/gw)|0;
    for(const[a,b]of[[1,0],[-1,0],[0,1],[0,-1]]){const x=i+a,y=j+b;if(x>=0&&y>=0&&x<gw&&y<gh&&!B[y*gw+x]){B[y*gw+x]=bid;st.push(y*gw+x)}}}}
  const blk=(x,y)=>B[Math.max(0,Math.min(gh-1,Math.round(y/G)))*gw+Math.max(0,Math.min(gw-1,Math.round(x/G)))];
  for(const d of Object.values(D)){let q=4;do d.b=blk(d.x+d.nx*q,d.y+d.ny*q);while(d.b<1&&(q+=3)<40)}
  const same=(d,c)=>blk(c.x,c.y)===d.b;
  const Q=Object.entries(cfg.counts).map(([t,n])=>{const d=D[t];if(!d)throw Error('no door '+t);return{t,n:Array.isArray(n)?n[1]:n,d,c:C.map(c=>({c,q:Math.hypot(c.x-d.x,c.y-d.y)*(1+.25*(1-((c.x-d.x)*d.nx+(c.y-d.y)*d.ny)/(Math.hypot(c.x-d.x,c.y-d.y)||1)))})).sort((a,b)=>a.q-b.q)}});
  let left=Q.reduce((a,q)=>a+q.n,0); const out=[]; let moved;
  const gapOK=(c,t)=>out.every(p=>p.t===t||Math.abs(p.x-c.x)>cx*1.45||Math.abs(p.y-c.y)>cy*1.3);
  for(const strict of[true,false]){moved=true;for(const q of Q)q.i=0;while(left&&moved){moved=false;for(const q of Q){while(q.n&&q.i<q.c.length){const{c}=q.c[q.i++];if(c.used||!same(q.d,c)||(strict&&!gapOK(c,q.t)))continue;c.used=1;q.n--;left--;moved=true;out.push({...c,t:q.t});break}}}}
  const J=cfg.loose??.34, ok=(c,X,Y)=>X>cx*.62&&X<w-cx*.62&&Y>cy*m&&Y<h-cy*m*.8&&free(X,Y,(cfg.clear??17)*fig)&&blk(X,Y)===D[c.t].b&&Object.values(D).every(d=>Math.hypot(d.x-X,d.y-Y)>(cfg.doorGap||21)*fig);
  for(const c of out)for(let i=0;i<6;i++){const X=c.x+(R()-.5)*cx*J*2,Y=c.y+(R()-.5)*cy*J*2;if(ok(c,X,Y)){c.x=X;c.y=Y;break}}
  const dx0=(cfg.near||[27,30])[0]*fig, dy0=(cfg.near||[27,30])[1]*fig;
  for(let it=0;it<60;it++)for(const c of out){let mx=0,my=0;for(const p of out){if(p===c)continue;const ax=(c.x-p.x)/dx0,ay=(c.y-p.y)/dy0,d=Math.hypot(ax,ay);if(d<1){const f=(1-d)*.5/(d||.01);mx+=ax*f*dx0*.6;my+=ay*f*dy0*.6}}
    const X=c.x+mx,Y=c.y+my;if((mx||my)&&ok(c,X,Y)){c.x=X;c.y=Y}}
  // Each place keeps its test; the nearest place to a door belongs to the earliest run.
  const nth={};const figures=out.map(c=>{nth[c.t]=(nth[c.t]??-1)+1;return{x:+f1(c.x),y:+f1(c.y),t:c.t,k:nth[c.t]}});
  figures.sort((a,b)=>a.y-b.y);
  return{underlay:o.join(''),figures,doors:Object.fromEntries(Object.entries(D).map(([t,d])=>[t,{x:+f1(d.x),y:+f1(d.y)}])),left};
}
// red name plate under the pump
/** The pump's name plate: what was found, and below that the file. */
export function sign(x,y,what,name,proof=''){const w=Math.max(what.length*10.1,name.length*10.6,proof.length*7.6)+30;return `<g transform="translate(${f1(x-w/2)},${f1(y)})"><rect width="${f1(w)}" height="${proof?76:54}" rx="4" fill="var(--after)"/><text x="${f1(w/2)}" y="21" text-anchor="middle" font-size="17" style="font-family:var(--font-display);font-weight:800" fill="var(--card)">${what}</text><text x="${f1(w/2)}" y="43" text-anchor="middle" font-size="19" style="font-family:var(--font-data);font-weight:600" fill="var(--card)">${name}</text>${proof?`<text x="${f1(w/2)}" y="65" text-anchor="middle" font-size="15.5" style="font-family:var(--font-body);font-weight:600" fill="var(--card)">${proof}</text>`:''}</g>`}
export function plate(x,y,t,z){const w=t.length*z*.5+z*1.5;return `<g transform="translate(${f1(x-w/2)},${f1(y)})"><rect width="${f1(w)}" height="${f1(z*1.9)}" rx="${f1(z*.2)}" fill="var(--after)"/><text x="${f1(w/2)}" y="${f1(z*1.3)}" text-anchor="middle" font-size="${z}" style="font-family:var(--font-data);font-weight:600" fill="var(--card)">${t}</text></g>`}
