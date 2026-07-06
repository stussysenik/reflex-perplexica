import { expect, test } from "@playwright/test";

const QUERY = "why is the sky blue e2e";

test.describe("core flows", () => {
  test("primary surfaces render", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByRole("heading", { name: "What do you want to know?" })).toBeVisible();
    await page.goto("/discover");
    await expect(page.getByRole("heading", { name: "Discover", exact: true })).toBeVisible();
    await page.goto("/library");
    await expect(page.getByRole("heading", { name: "Library" })).toBeVisible();
    await page.goto("/settings");
    await expect(page.getByRole("heading", { name: "Settings" })).toBeVisible();
  });

  test("home submit streams a cited answer", async ({ page }) => {
    await page.goto("/");
    const composer = page.locator("#composer-input");
    await composer.fill(QUERY);
    await page.waitForTimeout(200); // Wait for debounce_input (100ms) to sync
    await composer.press("Enter");

    await page.waitForURL(/\/c\//, { timeout: 30_000 });
    await expect(page.getByText("Rayleigh scattering [1]", { exact: false })).toBeVisible({
      timeout: 30_000,
    });
    await expect(page.getByText("Rayleigh scattering", { exact: false }).first()).toBeVisible();
  });

  test("library lists the persisted chat", async ({ page }) => {
    await page.goto("/library");
    await expect(page.getByText(QUERY, { exact: false }).first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test("command palette opens, filters, and navigates", async ({ page }) => {
    await page.goto("/");
    await page.locator("body").click(); // Focus page body
    await page.waitForTimeout(300); // Let hydration complete
    await page.keyboard.press("ControlOrMeta+k");
    const input = page.getByRole("combobox", { name: "Command palette" });
    await expect(input).toBeVisible();
    await expect(input).toBeFocused();

    await input.fill("library");
    await page.waitForTimeout(200); // Let input settle
    await page.keyboard.press("Enter");
    await page.waitForURL(/\/library/);

    // Escape closes a reopened palette without navigating.
    await page.keyboard.press("ControlOrMeta+k");
    await expect(page.getByRole("combobox", { name: "Command palette" })).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByRole("combobox", { name: "Command palette" })).toBeHidden();
    expect(page.url()).toContain("/library");
  });

  test("discover prompt card dispatches a chat", async ({ page }) => {
    await page.goto("/discover");
    await page
      .getByText("Summarize the latest advances in solid-state batteries", { exact: false })
      .click();
    await page.waitForURL(/\/c\//, { timeout: 30_000 });
    await expect(page.getByText("Rayleigh scattering [1]", { exact: false })).toBeVisible({
      timeout: 30_000,
    });
  });
});
