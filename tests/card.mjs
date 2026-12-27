// Exercise a Courtyard export with the sibling integration's real card.
import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
const [, , repo, house, output] = process.argv;
const integration = (file) => import(pathToFileURL(resolve(repo, file)));
const { launch } = await integration("tools/browser.mjs");
const { serve } = await integration("tools/dev.mjs");
const { server, url } = await serve(house);
const browser = await launch();
try {
  for (const mode of ["ultra", "lite"]) {
    const page = await browser.newPage({
      viewport: { width: 1060, height: 820 },
      reducedMotion: "reduce",
    });
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text().slice(0, 200));
    });
    page.setDefaultTimeout(14000);
    await page.goto(url + "/?quality=" + mode);
    const card = page.locator("zen-baan-card");
    const el = (selector) => card.locator(selector);
    const ready = () => el("ha-card[data-quality=" + mode + "]").waitFor();
    await ready();
    await card.evaluate((c, mode) => {
      const entities = Object.fromEntries(
        c.home.floors.flatMap((f) =>
          f.zones.map((z) => [z.id, "light." + z.id]),
        ),
      );
      for (const id of Object.values(entities)) window.update(id, "off");
      window.update("binary_sensor.hob", "off");
      window.update("media_player.television", "off");
      c.setConfig({
        house: "preview",
        quality: mode,
        lighting: "day",
        height: 800,
        entities,
        markers: "focus",
        devices: {
          kitchen: { stove: "binary_sensor.hob" },
          living: { tv: "media_player.television" },
        },
      });
    }, mode);
    await ready();
    const snap = async (name) => {
      await page.waitForTimeout(600);
      if (output)
        await el("ha-card").screenshot({
          path: resolve(output, mode + "-" + name + ".png"),
        });
    };
    await snap("courtyard");
    assert.equal(await el("nav button").count(), 2);
    assert.equal(await el("footer [data-zone]").count(), 4);
    await el("[data-binding=gate]").click();
    await el(".gate-confirm").click();
    await page.waitForFunction(
      () => document.querySelector("zen-baan-card").state.gate === 1,
    );
    await card.evaluate((c) => {
      c.selectSky("night");
      for (const id of ["reading", "path", "dining", "worktop"])
        window.update("light." + id, "on");
      window.update("binary_sensor.hob", "on");
      window.update("media_player.television", "playing");
    });
    await snap("evening");
    await el("[data-stove=kitchen]").click();
    assert.equal(await el(".room-picker").inputValue(), "kitchen");
    assert.equal(await el(".rooms [data-circuit]:visible").count(), 2);
    assert.equal(await el(".heat").isVisible(), true);
    await snap("kitchen");
    await el('[aria-label="All rooms"]').click();
    await card.evaluate((c) => c.selectSky("day"));
    await el("nav button").last().click();
    await ready();
    await snap("upper");
    assert.equal(await el("footer [data-zone]").count(), 2);
    assert.equal(await el("[data-stove]").count(), 0);
    assert.deepEqual(errors, []);
    console.log(
      mode,
      "Courtyard switches floors, opens gate and shows lighting, stove and room controls",
    );
    await page.close();
  }
} finally {
  await browser.close();
  server.close();
}
