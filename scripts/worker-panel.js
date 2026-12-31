// Public data only. Never evaluate remote HTML, scripts or links.
(() => {
  const panel=document.querySelector('#worker-public');
  if(!panel || location.protocol!=='https:') return;
  const base='https://triza-cn.github.io/ingenuity-commons-seed/';
  const read=async (path,max)=>{
    const r=await fetch(base+path,{credentials:'omit',referrerPolicy:'no-referrer',
      redirect:'error',cache:'no-store',signal:AbortSignal.timeout(6000)});
    if(!r.ok) throw Error('release unavailable');
    const s=await r.text();
    if(s.length>max)throw Error('oversize');
    return s;
  };
  async function refresh(){
    const m=JSON.parse(await read('worker-release.json',32000));
    const v=m.version,h=m.sha256;
    if(m.schema!=='tic.worker.release.v1'||m.channel!=='recommended'||
       !/^RC[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}$/.test(v)||!/^[a-f0-9]{64}$/.test(h)||
       !Array.isArray(m.cards)||m.cards.length!==2||!m.cards.every(c=>typeof c==='string'&&c.length>10))throw Error('bad release');
    const name='TIC-Worker-'+v+'.zip';
    const sum=await read('downloads/'+name+'.sha256',256);
    if(sum.trim().split(/\s+/).join(' ')!==h+' '+name)throw Error('digest mismatch');
    const url=base+'downloads/'+name;
    document.querySelectorAll('[data-worker-version]').forEach(e=>e.textContent=v);
    document.querySelectorAll('[data-worker-hash]').forEach(e=>e.textContent=h);
    document.querySelectorAll('[data-worker-zip]').forEach(e=>e.href=url);
    document.querySelectorAll('[data-worker-sum]').forEach(e=>e.href=url+'.sha256');
    panel.querySelectorAll('pre').forEach((e,i)=>e.textContent=m.cards[i]);
    panel.querySelector('small').textContent='已同步公开仓库 · '+v;
  }
  const update=()=>refresh().catch(()=>panel.querySelector('small').textContent='公开源暂不可用，保留已核验版本');
  update();
  window.addEventListener('pageshow',e=>{if(e.persisted)update()});
})();
