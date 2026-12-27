const {chromium}=require("playwright-core");
const fs=require("node:fs");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'rdl-reader-'));
console.log(dir);
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({channel:"chrome", headless:true});
 try{
 const base=pathToFileURL(path.resolve(process.argv[2])).href;
 const ctx=await browser.newContext({acceptDownloads:true,offline:true,locale:"vi-VN"});
 const t=await ctx.newPage();
 t.setDefaultTimeout(6000);
 const errors=[];
 t.on('pageerror',e=>errors.push(e.message));
 t.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 await t.goto(base);
 await t.waitForSelector('#list .item');
 let cards=await t.evaluate(()=>JSON.parse(document.getElementById("records").textContent));
 assert.equal(cards.length,94);
 for(const width of [1360,875,390,320]){
   await t.setViewportSize({width,height:width>1000?900:830});
   await t.locator("#clear").click();
   let bad=await t.evaluate(()=>{
     let fail=[];
     for(let btn of document.querySelectorAll('.item')){
        btn.click();
        let label=document.querySelector('#code').textContent;
        if(document.querySelector('#code').getBoundingClientRect().height>36||label!==btn.dataset.code||document.documentElement.scrollWidth>innerWidth||
           !document.querySelector('#decision').textContent.trim()||
           !document.querySelector('#ref').href.includes('.md?plain=1#L')||
           /undefined|NaN|\[object Object\]/.test(document.querySelector('article').innerText))
          fail.push(label)
     }
     return fail;
   });
   assert.deepEqual(bad,[]);
   await t.locator('#clear').click();
   await t.evaluate(()=>window.scrollTo(0,0));
   await t.screenshot({path:path.join(dir,'view'+width+'.png'),fullPage:true});
   console.log(width,"94 details");
 }
 const q=t.locator("#q");
 await q.fill("hoa don");
 assert.ok((await t.locator('[data-code=C24]').count())===1);
 await q.fill('zzzno');
 assert.equal(await t.locator('.item').count(),0);
 assert.ok(await t.locator('#empty').isVisible());
 await t.locator('#clear').click();
 await t.selectOption('#sort','code');
 assert.equal(await t.locator('#code').textContent(),'B01');
 for(const [a,n] of [['C',30],['B',32],['O',32]]){
   await t.selectOption('#area',a);
   assert.equal(await t.locator('.item').count(),n);
   const chapters=await t.locator('#chapter option').allTextContents();
   let seen=0;
   for(let c of chapters.slice(1)){
      await t.selectOption('#chapter',{label:c});
      let list=await t.locator('.item').evaluateAll(els=>els.map(e=>e.dataset.code));
      assert.deepEqual(list.sort(),cards.filter(r=>r.chapter===c).map(r=>r.code).sort());
      seen+=list.length;
   }
   assert.equal(seen,n);
 }
 for(let code of ["C17","C24","O14","O32"]){
    await t.locator('.hot button',{hasText:code}).click();
    let wait=t.waitForEvent('download');
    await t.locator('#save').click();
    const download=await wait;
    assert.equal(download.suggestedFilename(),'RDL-'+code+'.md');
    assert.equal(fs.readFileSync(await download.path(),'utf8'),cards.find(x=>x.code===code).card);
 }
 await t.goto(base+"#B09");
 await t.waitForFunction(()=>document.querySelector('#code').textContent==='B09');
 await t.setViewportSize({width:1250,height:800});
 await t.locator('.hot button',{hasText:'O32'}).click();
 await t.evaluate(()=>window.scrollTo(0,0));
 await t.screenshot({path:path.join(dir,'viewO32.png'),fullPage:true});
 assert.deepEqual(errors,[]);
 console.log("Passed 376 states, 26 groups, search, four downloads and deep link");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
