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
