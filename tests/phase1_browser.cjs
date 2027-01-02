const assert=require('node:assert/strict'), {spawn}=require('node:child_process');
(async()=>{
 const proc=spawn('python3',['-B','scripts/phase1_http.py'],{stdio:['ignore','pipe','inherit']});
 let browser;
 try{
 const url=await new Promise((resolve,reject)=>{proc.stdout.once('data',x=>resolve(x.toString().trim()));proc.once('exit',reject)});
 browser=await require(process.env.BROWSER_LAUNCH)();
 const p=await browser.newPage({viewport:{width:360,height:800}});
 const requests=[];
 p.on('request',r=>{if(r.method()==='POST')requests.push(r.postDataJSON())});
 p.on('pageerror',e=>console.log(e.message));
 await p.goto(url);
 assert.equal(await p.evaluate(()=>jcs({z:[{z:1,b:0}],a:2})), '{"a":2,"z":[{"b":0,"z":1}]}');
 assert.ok(await p.evaluate(()=>[16,18,22].every(n=>meets((2**(24-n)-1).toString(16).padStart(6,'0'),n)&&!meets((2**(24-n)).toString(16).padStart(6,'0'),n))));

 await p.click('#commit');
 await p.waitForFunction(()=>!document.querySelector('#preview').hidden||/error|failed|invalid|bad_request|mismatch/i.test(document.querySelector('output').textContent));
 console.log(await p.textContent('output'));
 assert.equal(requests.length,1);
 assert(!('salt_hex' in requests[0]||'content_sha256' in requests[0]||'commit_payload'in requests[0]));
 await p.reload();await p.waitForSelector('#fields');
 assert.equal(await p.evaluate(()=>record.key.extractable),false);
 for(const box of await p.locator('input').all()){assert(await p.isDisabled('#reveal'));await box.check()}
 await p.click('#reveal');
 await p.waitForFunction(()=>document.querySelector('output').textContent.includes('已揭晓'));
 assert.equal(requests.length,2);
 console.log('PASS IndexedDB, non-extractable key, no content/salt before reveal, reload, three gates, receipt')
 }finally{if(browser)await browser.close();proc.kill()}
})().catch(e=>{console.error(e);process.exitCode=1})
