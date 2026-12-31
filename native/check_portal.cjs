const { chromium } = require("playwright");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    const page = await browser.newPage({ignoreHTTPSErrors:true});
    page.setDefaultTimeout(5000);
    const session = await page.context().newCDPSession(page);
    await session.send("WebAuthn.enable");
    await session.send("WebAuthn.addVirtualAuthenticator", {options:{
      protocol:"ctap2", transport:"internal", hasResidentKey:true,
      hasUserVerification:true, isUserVerified:true, automaticPresenceSimulation:true
    }});
    await page.goto(process.env.GUARD_ORIGIN);
    await page.fill('#name','Laboratorio');
    await page.click('summary');
    await page.fill('#invite',process.env.TEST_INVITE);
    for (const [action, expected] of [['register','registrada'],['status','Desarmado'],['away','Ausente'],['start_sos','SOS activo'],['stop_sos','SOS inactivo'],['disarm','Desarmado']]) {
      const response = page.waitForResponse(r=>r.url().endsWith('/finish'));
      await page.click('[data-action='+action+']');
      const r = await response;
      assert.equal(r.status(),200);
      await page.locator('output').filter({hasText:expected}).waitFor();
      const repeated=await page.evaluate(async data=>(await fetch('/finish',{method:'POST',headers:{'Content-Type':'application/json'},body:data})).status,r.request().postData());
      assert.equal(repeated,403);
    }
    console.log('Passkey enrollment, status, arm, SOS, disarm and replay passed');
  } finally { await browser.close(); }
})().catch(e=>{console.error(e);process.exitCode=1});
