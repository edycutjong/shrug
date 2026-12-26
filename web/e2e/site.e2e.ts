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

for (const path of ["/", "/numbers", "/case/1", "/architecture.html", "/deck.html"]) {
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
test("the test passes alone, fails after one other test, and the visitor's run lands on the map", async ({ page }) => {
  await page.goto("/");
  const answer = page.locator(".answer");
  await page.getByRole("button", { name: "Run it alone" }).click();
  await expect(answer.locator(".where")).toContainText("Passed", { timeout: 90_000 });
  await expect(answer.locator("pre")).toContainText("1 passed");
  await page.getByRole("button", { name: "Run it after the other" }).click();
  await expect(answer.locator(".where")).toContainText("Failed", { timeout: 90_000 });
  await expect(answer.locator("pre")).toContainText("test_datetimes.py::test_min_and_max FAILED");
  await expect(answer.locator("pre")).toContainText("1 failed, 1 passed");
  await expect(answer.locator(".years")).toHaveText("Two tests took 42 years.");
  await expect(page.locator(".stage .guest-t")).toHaveText("your run: 42 years");
  await expect(answer).toContainText("Your run is on the map now");
});

test("the map follows the slips: shrugs, a suspect, the proven pump, the next agent", async ({ page }) => {
  await page.goto("/");
  const points = page.locator(".stage .fig .points");
  const at = (id: string) => page.locator(`#${id} h2`).evaluate((h) => h.scrollIntoView({ block: "center", behavior: "instant" }));
  await expect(points).toHaveCount(417);
  await at("shrug");
  await expect(points).toHaveCount(0);
  await at("pool");
  await expect(points).toHaveCount(417);
  await expect(page.locator(".stage .asked")).toBeVisible();
  await expect(page.locator(".stage .asked")).toContainText("417 failures came after one file");
  await page.locator("#pool .switch").getByText("Without Meko", { exact: true }).click();
  await expect(page.locator("#pool .status")).toContainText("2 of them could name the file");
  await expect(page.locator(".stage .asked")).toContainText("2 of 12 agents could name it");
  await expect(page.locator("#pool .twelve li")).toHaveCount(12);
  await at("prove");
  await expect(page.locator(".stage .pumped")).toBeVisible();
  await at("know");
  await expect(page.locator(".stage .guest-t")).toHaveText("the next agent");
});

test("Meko can be unplugged, on a wide screen and on a phone", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Unplug Meko" }).click();
  await expect(page.locator(".plan .over")).toHaveCSS("opacity", "1");
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.locator(".parts .gone")).toHaveText([/Pool.*No pile/, /Prove.*No proof/, /Approve.*Nothing to sign/, /Know.*on your own/]);
  await page.getByRole("button", { name: "Plug it in again" }).click();
  await expect(page.locator(".parts .gone")).toHaveCount(0);
  await expect(page.locator(".parts")).toContainText("Shared memory");
});

test("when Meko does not answer, the page says so and dates what it shows instead", async ({ page }) => {
  await page.route("**/api/meko", (route) => route.fulfill({ status: 503, json: { ok: false } }));
  await page.goto("/");
  await page.getByRole("button", { name: "Ask Meko which causes are approved" }).click();
  await expect(page.getByText("Meko isn’t answering right now.")).toBeVisible();
  await expect(page.getByText(/What you see below was saved on \S+/)).toBeVisible();
});

test("an address that does not exist gets a page with a way back", async ({ page }) => {
  const answer = await page.goto("/no-such-page");
  expect(answer!.status()).toBe(404);
  await expect(page.getByRole("heading", { name: "No such page." })).toBeVisible();
  await page.getByRole("link", { name: "the front page" }).click();
  await expect(page.getByRole("button", { name: "Run it alone" })).toBeVisible();
});
