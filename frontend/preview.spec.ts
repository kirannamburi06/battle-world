import { test, expect } from "@playwright/test";
test.use({
  channel: "msedge",
  launchOptions: { args: ["--enable-unsafe-swiftshader"] },
});
test("live preview controls", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("http://127.0.0.1:8000");
  await expect(page.locator(".marker")).toHaveCount(6);
  await expect(page.locator("canvas")).toBeVisible();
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
