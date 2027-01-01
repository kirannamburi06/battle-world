import { test, expect } from "@playwright/test";
test.setTimeout(90000);
test.use({
  channel: "msedge",
  launchOptions: { args: ["--enable-unsafe-swiftshader"] },
});
test("live preview controls", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:8000");
  await expect(page.locator(".marker")).toHaveCount(6, { timeout: 15000 });
  await expect(page.locator(".land canvas")).toBeVisible();
  await page.getByTitle("Pause", { exact: true }).click();
  await expect(page.locator(".live")).toContainText("PAUSED");
  await expect(page.locator(".coordinates")).toContainText("512 × 512");
  const canvas = page.locator("canvas");
  const bounds = (await canvas.boundingBox())!;
  await canvas.click({
    position: { x: bounds.width * 0.5, y: bounds.height * 0.74 },
  });
  await expect(page.locator("output")).toHaveText(/^X 256 · Y [0-9]+$/);
  const pinned = await page.locator("output").innerText();
  const pace = page.getByRole("button", { name: /Hunger & thirst/ });
  await expect(pace).toContainText("½ SPEED");
  await pace.click();
  await expect(pace).toContainText("NORMAL");
  const tick = Number(
    (await page.locator(".live").innerText()).split(" ").pop(),
  );
  await page.getByTitle("Advance one tick and pause").click();
  await expect(page.locator(".live")).toContainText("TICK " + (tick + 1));
  await page.getByTitle("Locate Nova").click();
  await expect(page.locator(".selected")).toContainText("Nova");
  await expect(page.locator(".selected .identity")).toHaveText("BW-002");
  await expect(page.locator(".selected .detail").first()).toContainText(
    "10/10",
  );
  const scores = page.locator(".selected .physical > span");
  await expect(scores).toHaveText([
    "strength4/10",
    "agility10/10",
    "endurance7/10",
  ]);
  const hp = page.getByRole("progressbar", { name: "Nova health" });
  await expect(hp).toHaveAttribute("value", "100");
  await page.getByRole("button", { name: "Test injury −25 HP" }).click();
  await expect(hp).toHaveAttribute("value", "75");
  await expect(page.locator(".notice")).toContainText("Nova");
  await page.screenshot({ path: "test-results/health.png", fullPage: true });
  for (let step = 1; step <= 4; step++) {
    await page.getByTitle("Advance one tick and pause").click();
    await expect(page.locator(".live")).toContainText(
      "TICK " + (tick + 1 + step),
    );
    await expect(hp).toHaveAttribute("value", step === 4 ? "80" : "75");
  }
  const supply = page.getByRole("switch", { name: /Auto supplies/ });
  await expect(supply).toBeChecked();
  await supply.click();
  await expect(supply).not.toBeChecked();
  const hunger = page.getByRole("progressbar", { name: "Nova hunger" });
  const thirst = page.getByRole("progressbar", { name: "Nova thirst" });
  await expect(hunger).toHaveAttribute(
    "value",
    String(Math.floor((tick + 5) / 4)),
  );
  await expect(thirst).toHaveAttribute(
    "value",
    String(Math.floor((tick + 5) / 2)),
  );
  const bag = page.getByRole("region", { name: "Nova backpack" });
  const load = bag.getByRole("progressbar");
  await expect(load).toHaveAttribute("value", "3250");
  await expect(load).toHaveAttribute("max", "12000");
  await page.getByRole("button", { name: "Drink", exact: true }).click();
  await expect(load).toHaveAttribute("value", "2750");
  await expect(thirst).toHaveAttribute("value", "0");
  await expect(hunger).not.toHaveAttribute("value", "0");
  await page.getByRole("button", { name: "Eat", exact: true }).click();
  await expect(hunger).toHaveAttribute("value", "0");
  await expect(load).toHaveAttribute("value", "2500");
  await expect(bag.locator('[data-kind="ration"] b')).toHaveText("6");
  await expect(bag.locator('[data-kind="water"] b')).toHaveText("2");
  await bag.getByRole("button", { name: "Add one water" }).click();
  await expect(load).toHaveAttribute("value", "3000");
  await bag.getByRole("button", { name: "Remove one ration" }).click();
  await expect(load).toHaveAttribute("value", "2750");
  await page.screenshot({ path: "test-results/backpack.png", fullPage: true });
  await page.getByText("4×").click();
  await expect(page.locator(".active")).toHaveText("4×");
  await page.getByTitle("Zoom in").click();
  await expect(page.locator(".layer")).toHaveAttribute("data-zoom", "1.5");
  await page.getByTitle("Orbit right").click();
  await expect(page.locator(".layer")).toHaveAttribute("data-angle", "0.22");
  await expect(page.locator("output")).toHaveText(pinned);
  await page.getByRole("button", { name: "Clear", exact: true }).click();
  await expect(page.locator("output")).toContainText("Click the ground");
  await page.getByTitle("Fit map").click();
  await page.getByTitle("Restart preview").click();
  await expect(page.locator(".live")).toContainText("LIVE");
  await expect(page.locator(".live")).toHaveText(/TICK [1-9]/);
  await expect(supply).toBeChecked();
  for (const width of [1280, 390]) {
    await page.setViewportSize({ width, height: 850 });
    await expect
      .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
      .toBe(width);
    await page.screenshot({
      path: "test-results/" + width + ".png",
      fullPage: true,
    });
  }
  await page.setViewportSize({ width: 1280, height: 850 });
  await page.getByTitle("Pause", { exact: true }).click();
  await page.getByTitle("Cinematic view (H)").click();
  await expect(page.locator(".map")).toHaveClass(/cinema/);
  await page.mouse.move(500, 500);
  await page.waitForTimeout(550);
  await page.screenshot({ path: "test-results/pinefall.png" });
  await page.keyboard.press("Escape");
  await expect(page.locator(".marker").first()).toBeVisible();
  await page.getByText("World map", { exact: true }).click();
  await page.getByRole("button", { name: "Old Meridian", exact: true }).click();
  await expect(page.locator(".location")).toContainText("OLD MERIDIAN");
  await page.waitForTimeout(500);
  await page.screenshot({ path: "test-results/city.png" });
  await page.getByTitle("Fit map").click();
  await page.waitForTimeout(400);
  const area = (await canvas.boundingBox())!;
  await canvas.click({
    position: { x: area.width * 0.34, y: area.height * 0.65 },
  });
  await expect(page.getByRole("button", { name: "Send Atlas" })).toBeEnabled();
  await expect(page.locator(".controller")).toHaveText("Patrol");
  await expect(page.locator(".selected .identity")).toHaveText("BW-001");
  await expect(page.locator(".selected .detail").first()).toContainText("5/10");
  await expect(scores).toHaveText([
    "strength9/10",
    "agility4/10",
    "endurance8/10",
  ]);
  const destination = await page.locator("output").innerText();
  await page.getByRole("button", { name: "Send Atlas" }).click();
  await expect(page.locator(".controller")).toHaveText("Manual");
  await expect(page.locator(".destination")).toHaveText(destination);
  await page.screenshot({
    path: "test-results/controller.png",
    fullPage: true,
  });
  await expect(page.locator(".notice")).toContainText("steps");
  const energy = page.getByRole("progressbar", { name: "Atlas energy" });
  const stepOnce = page.getByTitle("Advance one tick and pause");
  await stepOnce.click();
  await expect(energy).not.toHaveAttribute("value", "100");
  await page.getByRole("button", { name: "Rest", exact: true }).click();
  await expect(page.getByTitle("Locate Atlas")).toContainText("REST");
  await expect(page.getByTitle("Locate Atlas")).toHaveAttribute(
    "data-down",
    "false",
  );
  await expect(page.locator(".destination")).toHaveText(destination);
  await page.waitForTimeout(650);
  await page.screenshot({ path: "test-results/rest.png", fullPage: true });
  for (
    let i = 0;
    i < 5 && (await energy.getAttribute("value")) !== "100";
    i++
  ) {
    const before = await energy.getAttribute("value");
    await stepOnce.click();
    await expect(energy).not.toHaveAttribute("value", before!);
    if (i === 0)
      await page
        .locator(".map")
        .screenshot({ path: "test-results/energy-gain.png" });
  }
  await expect(energy).toHaveAttribute("value", "100");
  await expect(page.getByTitle("Locate Atlas")).not.toContainText("REST");
  await stepOnce.click();
  await expect(energy).not.toHaveAttribute("value", "100");
  await page.getByTitle("Advance lighting by six hours").click();
  await expect(page.locator(".clock")).toContainText("14:");
  await page.getByTitle("Advance lighting by six hours").click();
  await expect(page.locator(".clock")).toContainText("20:");
  await page.waitForTimeout(400);
  await page.screenshot({ path: "test-results/night.png" });
  await page.getByText("World map", { exact: true }).click();
  await page.locator(".big .chart").click();
  await expect(page.locator(".big")).toHaveCount(0);
  await page.getByText("Follow Atlas", { exact: true }).click();
  await expect(page.getByText("Following Atlas")).toBeVisible();
  await page.keyboard.press("w");
  await expect(page.getByText("Follow Atlas", { exact: true })).toBeVisible();
  const original = await page.locator(".chart img").getAttribute("src");
  await page.getByLabel("Seed").fill("42");
  await page.getByText("Generate", { exact: true }).click();
  await expect(page.locator(".location")).toContainText("42");
  await expect(page.locator(".marker")).toHaveCount(6, { timeout: 15000 });
  expect(await page.locator(".chart img").getAttribute("src")).not.toBe(
    original,
  );
  expect(errors).toEqual([]);
});

import { toScene, toGrid } from "./src/coordinates";
test("grid and ground coordinates round trip", () => {
  const grid = { width: 512, height: 512 };
  for (const p of [
    { x: 0, y: 0 },
    { x: 511, y: 511 },
    { x: 256, y: 256 },
    { x: 12, y: 348 },
  ]) {
    const { x, z } = toScene(p, grid);
    expect(toGrid(x, z, grid)).toEqual(p);
  }
  expect(toGrid(32, 0, grid)).toBeNull();
  expect(toGrid(0, -33, grid)).toBeNull();
});

import { sampleTick, turnTowards } from "./src/motion";

test("turns take the short arc and do not depend on frame rate", () => {
  const degree = Math.PI / 180;
  const start = 179 * degree,
    end = -179 * degree;
  const next = turnTowards(start, end, 1 / 60);
  expect(next).toBeGreaterThan(start);
  expect(next).toBeLessThan(181 * degree);
  expect(turnTowards(next, end, 1 / 60)).toBeCloseTo(
    turnTowards(start, end, 1 / 30),
    10,
  );
});

test("smoothing stays inside the turning cell and preserves endpoints", () => {
  const a = { x: 0, y: 0 },
    b = { x: 0.5, y: 0 },
    c = { x: 0.5, y: 0.5 };
  expect(sampleTick([a, b, c], 0)).toEqual(a);
  expect(sampleTick([a, b, c], 1)).toEqual(c);
  const midway = sampleTick([a, b, c], 0.5);
  expect(midway.x).toBeLessThan(0.5);
  expect(midway.y).toBeGreaterThan(0);
  expect(Math.hypot(midway.x - b.x, midway.y - b.y)).toBeLessThan(0.24);
  expect(sampleTick([a], 0.75)).toEqual(a);
});

test("injured survivor sits, then resumes at 25 HP", async ({ page }) => {
  await page.goto("http://127.0.0.1:8000");
  await expect(page.locator(".marker")).toHaveCount(6, { timeout: 15000 });
  await page.getByTitle("Pause", { exact: true }).click();
  await page.locator(".row").first().click();
  for (let i = 0; i < 3; i++) await page.getByTitle("Zoom in").click();
  const label = page.getByTitle("Locate Atlas");
  const hp = page.getByRole("progressbar", { name: "Atlas health" });
  for (const value of [75, 50, 25, 0]) {
    await page.getByRole("button", { name: "Test injury −25 HP" }).click();
    await expect(hp).toHaveAttribute("value", String(value));
    await expect(label).toHaveAttribute("data-down", String(value === 0));
  }
  await expect(label.locator("strong")).toHaveCSS("animation-name", "distress");
  await page.locator(".map").screenshot({ path: "test-results/damage.png" });
  await page.waitForTimeout(850);
  await page.locator(".map").screenshot({ path: "test-results/seated.png" });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await expect(label.locator("strong")).toHaveCSS("animation-name", "none");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  for (const value of [0, 0, 0, 5, 10, 15, 20, 25]) {
    await page.getByTitle("Advance one tick and pause").click();
    await expect(hp).toHaveAttribute("value", String(value));
  }
  await expect(label).toHaveAttribute("data-down", "false");
  await page.locator(".map").screenshot({ path: "test-results/healing.png" });
  await page.waitForTimeout(900);
  await page.locator(".map").screenshot({ path: "test-results/upright.png" });
});

import { survivor } from "./src/survivor";
import * as T from "three";

test("health effects follow HP changes and expire without replaying", () => {
  const model = survivor(
    "#ffa050",
    0,
    new T.BoxGeometry(),
    new T.IcosahedronGeometry(),
  );
  const mesh = model.body.getObjectByProperty("type", "Mesh") as T.Mesh<
    T.BufferGeometry,
    T.MeshLambertMaterial
  >;
  const full = { hp: 100, incapacitated: false },
    hurt = { hp: 0, incapacitated: true };
  model.updateHealth(full, true, 0, true);
  expect(model.animate(0, 0, 0.1, false)).toBe(0);
  model.updateHealth(hurt, false, 10, true);
  model.animate(100, 0, 0.1, false);
  expect(mesh.material.emissive.r).toBeGreaterThan(mesh.material.emissive.g);
  expect(mesh.material.emissiveIntensity).toBeGreaterThan(0);
  model.updateHealth(hurt, false, 800, true);
  for (let i = 0; i < 4; i++) model.animate(810 + i * 100, 0, 0.1, false);
  expect(model.animate(1250, 0, 0.1, false)).toBe(1);
  expect(mesh.material.emissiveIntensity).toBe(0);
  model.updateHealth({ hp: 5, incapacitated: true }, false, 1300, false);
  expect(model.animate(1350, 0, 0.05, false)).toBe(1);
  expect(mesh.material.emissive.g).toBeGreaterThan(mesh.material.emissive.r);
  expect(mesh.material.emissiveIntensity).toBeGreaterThan(0);
  model.updateHealth({ hp: 25, incapacitated: false }, false, 1400, false);
  expect(model.animate(1400, 0, 0, true)).toBe(0);
  model.updateHealth(full, true, 1500, true);
  model.animate(1500, 0, 0, false);
  expect(mesh.material.emissiveIntensity).toBe(0);
});

test("energy gain rises independently of healing and clears on reset", () => {
  const model = survivor(
    "#ffa050",
    0,
    new T.BoxGeometry(),
    new T.IcosahedronGeometry(),
  );
  const ring = model.body.getObjectByName("energy-gain")!;
  const mesh = model.body.getObjectByProperty("type", "Mesh") as T.Mesh<
    T.BufferGeometry,
    T.MeshLambertMaterial
  >;
  model.updateEnergy(80, true, 0);
  model.updateEnergy(70, false, 10);
  model.animate(20, 0, 0, false);
  expect(ring.visible).toBe(false);
  model.updateEnergy(72, false, 100);
  model.animate(150, 0, 0, false);
  expect(ring.visible).toBe(true);
  expect(mesh.material.emissive.getHex()).toBe(0xffc21a);
  const height = ring.position.y;
  model.animate(400, 0, 0, false);
  expect(ring.position.y).toBeGreaterThan(height);
  model.updateEnergy(72, false, 890);
  model.animate(910, 0, 0, false);
  expect(ring.visible).toBe(false);
  model.updateHealth({ hp: 50, incapacitated: false }, true, 920, false, true);
  model.updateHealth({ hp: 55, incapacitated: false }, false, 950, false, true);
  model.updateEnergy(82, false, 950);
  model.animate(1000, 0, 0, true);
  expect(ring.visible).toBe(true);
  expect(mesh.material.emissive.getHex()).toBe(0x21ff76);
  model.animate(1100, 0, 0, true);
  expect(ring.position.y).toBe(0.5);
  model.updateEnergy(100, true, 1200);
  model.animate(1200, 0, 0, false);
  expect(ring.visible).toBe(false);
});

test("a survivor can sleep, wake early and wake naturally", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:8000");
  await expect(page.locator(".marker")).toHaveCount(6, { timeout: 15000 });
  await page.getByTitle("Pause", { exact: true }).click();
  await page.locator(".row").first().click();
  for (let i = 0; i < 3; i++) await page.getByTitle("Zoom in").click();
  const next = page.getByTitle("Advance one tick and pause");
  const meter = page.getByRole("progressbar", { name: "Atlas sleepiness" });
  await expect(page.locator(".live")).toContainText("PAUSED");
  const debt = Number(await meter.getAttribute("value")) + 1;
  await next.click();
  await expect(meter).toHaveAttribute("value", String(debt));
  const sleep = page.getByRole("button", { name: "Sleep", exact: true });
  await sleep.click();
  const label = page.getByTitle("Locate Atlas");
  await expect(label).toContainText("Zzz");
  await expect(
    page.getByRole("button", { name: "Rest", exact: true }),
  ).toBeDisabled();
  for (let i = 0; i < 8; i++) await page.getByTitle("Orbit left").click();
  await page.waitForTimeout(850);
  await page.locator(".map").screenshot({ path: "test-results/sleep.png" });
  await page.getByRole("button", { name: "Wake", exact: true }).click();
  await expect(label).not.toContainText("Zzz");
  await expect(meter).toHaveAttribute("value", String(debt));
  await sleep.click();
  await expect(label).toContainText("Zzz");
  for (let i = debt; i > 0; i -= 2) {
    await next.click();
    await expect(meter).toHaveAttribute("value", String(Math.max(i - 2, 0)));
  }
  await expect(label).not.toContainText("Zzz");
  await expect(sleep).toBeDisabled();
});

test("skill levels follow the selected survivor and reset with the world", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:8000");
  const panel = page.getByRole("region", { name: "Atlas skills" });
  await expect(panel).toBeVisible({ timeout: 15000 });
  await page.getByText("4×", { exact: true }).click();
  await expect(panel.locator(".navigation .skillTitle b")).toHaveText("LV 1", {
    timeout: 22000,
  });
  await expect(panel.locator(".navigation")).toContainText(
    "3% less walking energy",
  );
  await expect(panel.locator(".hauling")).toContainText("+0.5 kg capacity", {
    timeout: 40000,
  });
  await page.getByTitle("Pause", { exact: true }).click();
  await expect(
    page.getByRole("progressbar", { name: "Atlas carried weight" }),
  ).toHaveAttribute("max", "17500");
  await page.screenshot({ path: "test-results/skills.png", fullPage: true });
  await page.locator(".row").nth(1).click();
  await expect(page.getByRole("region", { name: "Nova skills" })).toBeVisible();
  await page.getByTitle("Restart preview").click();
  await expect(panel.locator(".navigation .skillTitle b")).toHaveText("LV 0");
  await expect(panel.locator(".hauling .skillTitle b")).toHaveText("LV 0");
});

test("vision follows selection, light and wakefulness", async ({ page }) => {
  await page.goto("http://127.0.0.1:8000");
  await expect(page.locator(".marker")).toHaveCount(6, { timeout: 15000 });
  await page.getByTitle("Pause", { exact: true }).click();
  await expect(page.locator(".live")).toContainText("PAUSED");
  const toggle = page.getByRole("button", { name: "Vision", exact: true });
  await toggle.click();
  const panel = page.locator(".visionReadout");
  await expect(panel).toContainText("Atlas · Vision");
  await expect(panel).toContainText("Range 24 tiles");
  await page.waitForTimeout(350);
  await page.screenshot({ path: "test-results/vision.png", fullPage: true });
  await page.getByTitle("Locate Echo").click();
  await expect(panel).toContainText("Echo · Vision");
  for (let i = 0; i < 2; i++)
    await page.getByTitle("Advance lighting by six hours").click();
  await expect(panel).toContainText("Range 12 tiles");
  await page.getByTitle("Advance one tick and pause").click();
  await page.getByRole("button", { name: "Sleep", exact: true }).click();
  await expect(panel).toContainText("Sleeping · No sight");
  await page.getByRole("button", { name: "Wake", exact: true }).click();
  await expect(panel).toContainText("Range 12 tiles");
  await toggle.click();
  await expect(panel).toHaveCount(0);
});
test("fog follows the selected observer and hides unseen terrain and contacts", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  await page.goto("http://127.0.0.1:8000");
  await expect(page.locator(".marker")).toHaveCount(6, { timeout: 15000 });
  await page.getByTitle("Pause", { exact: true }).click();
  await expect(page.locator(".live")).toContainText("PAUSED");
  const toggle = page.getByRole("button", { name: "Fog of war", exact: true });
  await toggle.click();
  await expect(page.locator(".mini, .feed")).toHaveCount(0);
  await expect(page.getByTitle("Locate Echo")).toBeHidden();
  await expect(page.getByTitle("Locate Nova")).toBeVisible();
  await page.waitForTimeout(500);
  await page.screenshot({ path: "test-results/fog.png" });
  await page.locator(".row").filter({ hasText: "Echo" }).click();
  await expect(page.locator(".visionReadout")).toContainText(
    "Echo · Fog of war",
  );
  await expect(page.getByTitle("Locate Echo")).toBeVisible();
  await page.getByTitle("Advance one tick and pause").click();
  await page.getByRole("button", { name: "Sleep", exact: true }).click();
  await expect(page.locator(".visionReadout")).toContainText(
    "Sleeping · No sight",
  );
  await expect(page.locator(".marker:visible")).toHaveCount(1);
  await page.locator(".land canvas").click({ position: { x: 220, y: 300 } });
  await expect(page.locator(".coordinates")).toContainText("Out of sight");
  await expect(page.locator(".inspect")).toHaveCount(0);
  await page.getByRole("button", { name: "Wake", exact: true }).click();
  await expect(page.locator(".visionReadout")).toContainText("Range 24 tiles");
  await toggle.click();
  await expect(page.locator(".mini, .feed")).toHaveCount(2);
  await expect(page.getByTitle("Locate Atlas")).toBeVisible();
  expect(
    errors.filter((e) => e.includes("THREE") || e.includes("WebGL")),
  ).toEqual([]);
});
test("rescue trial links perception, policy, aid and recovery", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:8000/?rescue=1");
  const panel = page.getByRole("region", { name: "Nova inspector" });
  await expect(panel).toBeVisible({ timeout: 15000 });
  await expect(panel).toContainText("Atlas needs help");
  await expect(panel.locator("select")).toHaveValue("Rules");
  await panel.getByText(/Personality · 10 traits/).click();
  await expect(panel.locator(".traits div")).toHaveCount(10);
  const step = page.getByTitle("Advance one tick and pause");
  await step.click();
  await expect(panel).toContainText("Gave water to Atlas");
  await expect(panel).toContainText("2 water");
  await expect(panel.locator(".assist")).toHaveCount(0);
  await page.waitForTimeout(350);
  await page.screenshot({ path: "test-results/rescue.png", fullPage: true });
  await page.locator(".row").first().click();
  await expect(page.locator(".inspector")).toContainText("Thirst 50%");
  await expect(page.locator(".inspector")).toContainText("Health 8%");
  await page.locator(".journal summary").click();
  await expect(page.locator(".journalBody")).toContainText("Nova +1");
  for (let i = 2; i <= 8; i++) {
    await step.click();
    await expect(page.locator(".live")).toContainText("TICK " + i);
  }
  await expect(page.locator(".inspector")).toContainText("Health 28%");
  await expect(page.locator(".decision")).not.toContainText("Incapacitated");
  await page.locator(".inspector select").selectOption("Random");
  await expect(page.locator(".controller")).toHaveText("Random");
  await page.reload();
  await expect(panel).toBeVisible();
  await panel.getByRole("button", { name: "Give water" }).click();
  await expect(panel).toContainText("2 water");
  await expect(panel.locator(".assist")).toHaveCount(0);
});
test("Last Water runs autonomously, reports results and resets", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:8000/?survival=Rules");
  const start = page.getByRole("button", { name: "Start trial", exact: true });
  await expect(start).toBeEnabled({ timeout: 20000 });
  await expect(page.locator(".crew")).toHaveCount(6);
  await page.getByTitle("Step one minute").click();
  await expect(page.locator(".live")).toContainText("1 / 90");
  await page.getByRole("button", { name: "Resume" }).click();
  await expect(page.locator(".history")).toContainText(/Echo ate a ration/i, {
    timeout: 10000,
  });
  await page.getByRole("button", { name: "Pause", exact: true }).click();
  await expect(page.locator(".location")).toContainText("PAUSED");
  await page.waitForTimeout(350);
  await page.screenshot({
    path: "test-results/last-water.png",
    fullPage: true,
  });
  await page.getByRole("button", { name: "Resume" }).click();
  await expect(page.locator(".outcome")).toContainText("6 alive", {
    timeout: 45000,
  });
  await expect(page.locator(".metrics")).toContainText(/Rations found\s*4/);
  await expect(page.locator(".history")).toContainText("Atlas recovered");
  await expect(page.locator(".history")).toContainText(
    "Nova gave water to Atlas",
  );
  await page.getByTitle("Restart trial").click();
  await expect(page.locator(".live")).toHaveText("TICK 0 / 90");
  await expect(page.locator(".history")).toContainText("Waiting");
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("link", { name: "Random", exact: true }).click();
  await expect(start).toBeEnabled({ timeout: 15000 });
  await expect(page.locator(".location")).toContainText("Random");
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});
test("LLM trial reports its decisions, including fallback, and resets", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:8000/?survival=LLM");
  const panel = page.getByRole("region", { name: "Model decisions" });
  await expect(panel).toBeVisible({ timeout: 15000 });
  await page.getByTitle("Step one minute").click();
  await expect(page.locator(".live")).toContainText("1 / 90", {
    timeout: 30000,
  });
  await expect(panel.locator(".modelChoice")).toContainText("Nova");
  await panel.locator("summary").click();
  await expect(panel.locator(".modelRows p")).toHaveCount(5);
  await page.locator(".crew").nth(2).click();
  await expect(panel.locator(".modelChoice")).toContainText("Echo");
  await page.screenshot({ path: "test-results/llm.png", fullPage: true });
  await page.getByTitle("Restart trial").click();
  await expect(panel.locator(".modelRows p")).toHaveCount(0);
});
test("continuous sandbox supports mixed controllers and optional death", async ({
  page,
}) => {
  await page.goto("http://127.0.0.1:8000/");
  const controller = page.locator(".inspector select");
  await expect(controller).toBeEnabled({ timeout: 15000 });
  await controller.selectOption("LLM");
  await expect(page.locator(".modelChoice")).toContainText("Atlas", {
    timeout: 20000,
  });
  await page.getByTitle("Pause", { exact: true }).click();
  await page.locator(".row").nth(1).click();
  await expect(controller).toHaveValue("Patrol");
  await controller.selectOption("Rules");
  await expect(controller).toHaveValue("Rules");
  await page.locator(".row").first().click();
  await expect(controller).toHaveValue("LLM");
  await page.locator(".journal summary").click();
  await expect(page.locator(".journalBody")).toContainText("Food");
  await page.getByRole("button", { name: /Permanent death/ }).click();
  await page.screenshot({ path: "test-results/sandbox.png", fullPage: true });
  for (let i = 0; i < 4; i++)
    await page.getByRole("button", { name: /Test injury/ }).click();
  await page.getByTitle("Advance one tick and pause").click();
  await expect(page.locator(".decision")).toContainText("Dead");
  await page.getByTitle("Restart preview").click();
  await expect(controller).toHaveValue("Patrol");
  await expect(page.locator(".modelPanel")).toHaveCount(0);
});
test("six LLM selections survive a sandbox reconnect", async ({ page }) => {
  await page.addInitScript(() => {
    const Original = window.WebSocket;
    window.WebSocket = class extends Original {
      constructor(url: string | URL, protocols?: string | string[]) {
        super(url, protocols);
        window.addEventListener("disconnect-test", () => this.close(), {
          once: true,
        });
      }
    };
  });
  await page.goto("http://127.0.0.1:8000");
  await page.getByTitle("Pause", { exact: true }).click();
  const rows = page.locator(".row");
  for (let i = 0; i < 6; i++) {
    await rows.nth(i).click();
    await page.locator(".inspector select").selectOption("LLM");
    await expect(rows.nth(i)).toContainText("LLM ·");
  }
  await page.evaluate(() => window.dispatchEvent(new Event("disconnect-test")));
  await expect(page.locator(".status")).toContainText("CONNECTING");
  await expect(page.locator(".status")).toContainText("CONNECTED", {
    timeout: 15000,
  });
  for (let i = 0; i < 6; i++) await expect(rows.nth(i)).toContainText("LLM ·");
});
