import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// A visitor with no account, no key and no cookies.

function errorsOf(page: Page): string[] {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  return errors;
}

for (const path of ["/", "/case/1", "/architecture.html"]) {
  test(`${path} opens with a heading and no errors`, async ({ page }) => {
    const errors = errorsOf(page);
    const answer = await page.goto(path);
    expect(answer?.status()).toBe(200);
    await expect(page.locator("h1").first()).toBeVisible();
    await page.waitForLoadState("networkidle"); // hydration errors come after the first paint
    expect(errors).toEqual([]);
  });

  for (const width of [375, 768, 1440]) {
    test(`${path} does not scroll sideways at ${width} px`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(path);
      const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(over).toBeLessThanOrEqual(0);
    });
  }

  test(`${path} has no serious accessibility violation`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(path);
    const { violations } = await new AxeBuilder({ page }).analyze();
    const serious = violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    expect(serious.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
  });
}

// The claim of the page, run for real: real pytest and freezegun in the browser, fetched from the Pyodide CDN.
test("the test passes alone and fails after one other test", async ({ page }) => {
  await page.goto("/");
  const run = async (button: string, block: number) => {
    await page.getByRole("button", { name: button }).click();
    const terminal = page.locator(".terminal .block").nth(block);
    await expect(terminal.locator(".where")).toBeVisible({ timeout: 90_000 });
    return terminal;
  };
  const alone = await run("1 · Run one test alone", 0);
  await expect(alone.locator(".where")).toContainText("Passed");
  await expect(alone.locator("pre")).toContainText("1 passed");
  const after = await run("2 · Now run it after one other test", 1);
  await expect(after.locator(".where")).toContainText("Failed");
  await expect(after.locator("pre")).toContainText("1 failed");
  await expect(after.locator("pre")).toContainText("FAILED tests/test_datetimes.py::test_min_and_max");
});

test("when Meko does not answer, the page says so and dates what it shows instead", async ({ page }) => {
  await page.route("**/api/meko", (route) => route.fulfill({ status: 503, json: { ok: false } }));
  await page.goto("/");
  await page.getByRole("button", { name: "Ask Meko which causes are approved" }).click();
  await expect(page.getByText("Meko isn’t answering right now.")).toBeVisible();
  await expect(page.getByText(/What you see below was saved on \S+/)).toBeVisible();
});
