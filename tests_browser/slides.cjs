const { chromium, webkit } = require("playwright"),
  assert = require("node:assert/strict");
(async () => {
  for (const engine of [chromium, webkit]) {
    const b = await engine.launch(
      engine === chromium
        ? { channel: "chrome", args: ["--enable-unsafe-swiftshader"] }
        : {},
    );
    try {
      const p = await b.newPage({ viewport: { width: 460, height: 230 } });
      p.on("pageerror", (e) => console.log(e.message));
      await p.goto("http://127.0.0.1:49231/tests_browser/slide-lab.html");
      const t = p.locator(".argus-sta-thumb");
      await t.waitFor({ timeout: 4000 });
      await p.waitForTimeout(600);
      console.log(engine.name(), await p.locator("canvas").count());

      const max = await p
        .locator(".argus-sta-track")
        .evaluate(
          (e) =>
            e.clientWidth - e.querySelector(".argus-sta-thumb").offsetWidth - 4,
        );
      for (const f of [0.5, 0.9, 0.99, "blur", 1]) {
        const r = await t.boundingBox();
        const x = r.x + 24,
          y = r.y + 24;
        await p.mouse.move(x, y);
        await p.mouse.down();
        if (f === "blur")
          await p.evaluate(() => window.dispatchEvent(new Event("blur")));
        await p.mouse.move(x + max * (f === "blur" ? 1 : f), y);
        await p.mouse.up();
        await p.waitForTimeout(300);
        assert.equal(await p.evaluate(() => window.calls), f === 1 ? 1 : 0);
      }
      await p.waitForTimeout(1400);
      await p.locator("[role=button]").press("Enter");
      assert.equal(await p.evaluate(() => window.calls), 1);
      await p.evaluate(() => window.finish());
      await p.emulateMedia({ reducedMotion: "reduce" });
      await p.waitForTimeout(200);
      assert.equal(await p.locator("canvas").count(), 0);
      console.log("passed");
    } finally {
      await b.close();
    }
  }
})().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
