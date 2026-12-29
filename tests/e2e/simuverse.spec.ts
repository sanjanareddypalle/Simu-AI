/**
 * Playwright E2E Blueprint for SimuVerse AI
 * Run against running servers: npx playwright test tests/e2e/simuverse.spec.ts
 * Note: Playwright binary/browser is not installed in the sandboxed host; this spec
 * covers the full 15-step learner journey plus Trainer/Admin RBAC verification.
 */
import { test, expect } from "@playwright/test";

const BASE = process.env.E2E_BASE_URL || "http://localhost:5173";

test("Complete learner simulation lifecycle", async ({ page }) => {
  await page.goto(`${BASE}/register`);
  const email = `e2e_${Date.now()}@simuverse.ai`;
  await page.getByPlaceholder("Jordan Rivera").fill("E2E Learner");
  await page.getByPlaceholder("jordan@example.com").fill(email);
  await page.getByPlaceholder("StrongPass1!").fill("StrongPass1!");
  await page.getByRole("button", { name: "Create Account" }).click();

  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto(`${BASE}/scenarios/new`);
  await page.getByPlaceholder(/Midnight Finance Portal Anomaly/i).fill("E2E Security Drill");
  await page.getByRole("button", { name: /Generate Scenario/i }).click();
  await expect(page.getByText("E2E Security Drill")).toBeVisible();
  await page.getByRole("button", { name: /Launch Simulation/i }).click();

  await expect(page).toHaveURL(/\/simulations\//);
  await page.locator("textarea").fill("Preserve all SIEM logs and evidence, verify email headers, and brief Daniel Lee.");
  await page.getByRole("button", { name: "Send" }).click();
  await expect(page.getByText(/Good call|status log/i)).toBeVisible({ timeout: 10000 });

  await page.getByRole("button", { name: "Pause" }).click();
  await page.getByRole("button", { name: "Resume" }).click();
  await page.getByRole("button", { name: "End Simulation" }).click();
  await page.getByRole("button", { name: /Complete & Generate Report/i }).click();

  await expect(page).toHaveURL(/\/results/);
  await expect(page.getByText(/Overall Weighted Score/i)).toBeVisible();

  await page.goto(`${BASE}/history`);
  await expect(page.getByText("E2E Security Drill")).toBeVisible();

  await page.goto(`${BASE}/agents`);
  await expect(page.getByText(/Agent Monitoring Dashboard/i)).toBeVisible();
});

test("Trainer and Admin RBAC portal access", async ({ page }) => {
  await page.goto(`${BASE}/login`);
  await page.getByRole("button", { name: /Admin/i }).click();
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await page.goto(`${BASE}/trainer`);
  await expect(page.getByText("Trainer Portal")).toBeVisible();
  await page.goto(`${BASE}/admin`);
  await expect(page.getByText("Admin Portal")).toBeVisible();
});