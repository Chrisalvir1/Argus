const {chromium,webkit}=require('playwright');
const assert=require('node:assert/strict');
(async()=>{
 for (const engine of [chromium,webkit]) {
  const browser=await engine.launch(engine===chromium?{channel:'chrome'}:{});
  try {
   const page=await browser.newPage({reducedMotion:"no-preference"}); console.log(engine.name());
   const errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.addInitScript(()=>{
    window.animated=[];
    const animate=Element.prototype.animate;
    Element.prototype.animate=function(...args){
      window.animated.push(this.className);
      return animate.apply(this,args);
    }
   });
   await page.goto('http://127.0.0.1:49231/tests_browser/surfaces.html');
   await page.waitForFunction(()=>window.ready);
   await page.evaluate(()=>{
     const root=document.querySelector('#host').shadowRoot;
     root.querySelector('.modal-back').classList.add('open');
     root.querySelector('details').open=true;
     root.querySelector('.argus-connection-pill').dataset.online='true';
   });
   await page.waitForTimeout(1700);
   const names=await page.evaluate(()=>window.animated);
   for(const name of ['modal','argus-widget__menu','argus-connection-pill']) assert(names.includes(name),JSON.stringify({name,names,errors}));
   await page.emulateMedia({reducedMotion:'reduce'});
   const count=await page.evaluate(()=>{
     const root=document.querySelector('#host').shadowRoot;
     window.dispose();
     for(let n=0;n<100;n++) window.mount()();
     window.dispose=window.mount();
     root.querySelector('details').open=false;
     root.querySelector('details').open=true;
     return root.querySelectorAll('style').length;
   });
   await page.waitForTimeout(350);
   assert.equal(count,1);
   assert.deepEqual(await page.evaluate(()=>window.animated),names);
   assert.deepEqual(errors,[]);
   console.log(engine.name(),names,'100 clean cycles');
  } finally { await browser.close(); }
 }
})().catch(e=>{console.error(e);process.exitCode=1});
