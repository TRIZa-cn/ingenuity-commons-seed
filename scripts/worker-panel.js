// Some embedded browsers do not implement AbortSignal.timeout.
async function workerFetch(url,ms){
  const controller=typeof AbortController==='function'?new AbortController():null;
  let timer;
  try{
    return await Promise.race([
      fetch(url,{credentials:'omit',referrerPolicy:'no-referrer',redirect:'error',cache:'no-store',...(controller?{signal:controller.signal}:{})}),
      new Promise((_,reject)=>{timer=setTimeout(()=>{reject(Error('timeout'));if(controller)controller.abort()},ms)})
    ]);
  }finally{clearTimeout(timer)}
}
// Public data only. Never evaluate remote HTML, scripts or links.
(() => {
  const panel=document.querySelector('#worker-public');
  if(!panel || location.protocol!=='https:') return;
  const base='https://triza-cn.github.io/ingenuity-commons-seed/';
  const mirror=location.hostname==='triza.cn';
  const read=async (path,max)=>{
    const r=await workerFetch(path,5500);
    if(!r.ok)throw Error('HTTP '+r.status);
    const s=await r.text();
    if(s.length>max)throw Error('oversize');
    return s;
  };
  async function refresh(local=false){
    const m=local?JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(document.getElementById('worker-backup').textContent),c=>c.charCodeAt(0)))):JSON.parse(await read(base+'worker-release.json',32000));
    const v=m.version,h=m.sha256;
    if(m.schema!=='tic.worker.release.v1'||m.channel!=='recommended'||
       !/^RC[0-9]{1,4}(?:\.[0-9]{1,4}){1,2}$/.test(v)||!/^[a-f0-9]{64}$/.test(h)||
       !Array.isArray(m.cards)||m.cards.length!==2||!m.cards.every(c=>typeof c==='string'&&c.length>10))throw Error('bad release');
    const name='TIC-Worker-'+v+'.zip';
    const url=(mirror?'/tic/':base+'downloads/')+name;
    const sum=await read(url+'.sha256',256);
    if(sum.trim().split(/\s+/).join(' ')!==h+' '+name)throw Error('digest mismatch');

    panel.dataset.digest=h;
    document.querySelectorAll('[data-worker-version]').forEach(e=>e.textContent=v);
    document.querySelectorAll('[data-worker-hash]').forEach(e=>e.textContent=h);
    document.querySelectorAll('[data-worker-zip]').forEach(e=>e.href=url);
    document.querySelectorAll('[data-worker-sum]').forEach(e=>e.href=url+'.sha256');
    panel.querySelectorAll('pre').forEach((e,i)=>e.textContent=m.cards[i]);
    panel.querySelector('small').textContent=(local?'已核验官网镜像 · ':'已同步公开仓库 · ')+v;
  }
  const update=async()=>{
    try{await refresh()}
    catch(e){
      if(mirror){
        try{await refresh(true);return}
        catch(err){panel.querySelector('small').textContent='官网镜像校验失败 · '+err.message;return}
      }
      panel.querySelector('small').textContent='公开源暂不可用，保留已核验版本'
    }
  };
  update();
  window.addEventListener('pageshow',e=>{if(e.persisted)update()});
})();

// WeChat can verify the public ZIP without installing it or sending user data.
(() => {
  const panel=document.getElementById('worker-public');
  if(!panel)return;
  if(location.hash==='#tools')document.getElementById('toolsModal')?.classList.add('open');
  const button=document.createElement('button'),status=document.createElement('p');
  button.type='button';button.textContent='本机核验启动包（约 1 MB）';
  button.style.cssText='padding:10px;border:1px solid #6489a3;border-radius:9px;color:inherit;background:transparent;cursor:pointer;margin-top:8px';
  status.setAttribute('role','status');status.style.overflowWrap='anywhere';
  panel.append(button,status);
  button.onclick=async()=>{
    button.disabled=true;status.textContent='正在下载到内存并计算 SHA-256…';
    try{
      const url=document.querySelector('[data-worker-zip]').href;
      const expected=document.querySelector('[data-worker-hash]')?.textContent||panel.dataset.digest;
      const r=await workerFetch(url,30000);
      if(!r.ok||Number(r.headers.get('Content-Length'))>16000000)throw Error();
      const data=await r.arrayBuffer();
      const sum=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),v=>v.toString(16).padStart(2,'0')).join('');
      if(!expected||url!==document.querySelector('[data-worker-zip]').href)throw Error();
      status.textContent=sum===expected?'核验通过 · '+url.split('/').pop()+' · SHA-256 '+sum:'摘要不符，请勿安装。';
    }catch{status.textContent='未完成核验。请在系统浏览器重新打开此页，或下载校验清单手动核对。'}
    finally{button.disabled=false}
  };
})();
