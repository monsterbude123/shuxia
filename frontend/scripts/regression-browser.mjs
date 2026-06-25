// ============================================================================
// 书侠 ShuXia 回归测试 — 浏览器端（自动获取真实测试数据）
// 用法: node scripts/regression-browser.mjs
// ============================================================================
import { chromium } from "playwright";

const BASE = "http://localhost:5173";

async function getTestIds() {
  let pid = "", nid = "";
  try {
    const r = await fetch("http://localhost:8765/api/packages");
    const d = await r.json();
    pid = d.packages?.[0]?.id || "";
  } catch {}
  try {
    const r = await fetch("http://localhost:8765/api/writing/novels");
    const d = await r.json();
    nid = d.novels?.[0]?.id || "";
  } catch {}
  // If no real data, create test novel
  if (pid && !nid) {
    try {
      const r = await fetch("http://localhost:8765/api/writing/novels", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: "_regression_test_" + Date.now(), package_id: pid }),
      });
      const d = await r.json();
      nid = d.novel_id || "";
    } catch {}
  }
  return { pid, nid };
}

async function main() {
  const { pid, nid } = await getTestIds();
  console.log("Test IDs: package=" + (pid || "NONE") + " novel=" + (nid || "NONE"));

  // Build routes with real IDs
  const ROUTES = [];

  // Base pages (no ID needed)
  ROUTES.push("/", "/settings", "/import");

  // Package pages
  if (pid) {
    ROUTES.push(
      "/packages/" + pid,
      "/packages/" + pid + "/docs/test",
      "/packages/" + pid + "/graph"
    );
  }
  ROUTES.push("/world-builder");

  // Writing entry pages
  ROUTES.push("/writing/novels", "/writing/packages", "/writing/pipeline");

  // Novel-specific pages
  if (nid) {
    ROUTES.push(
      "/writing/" + nid,
      "/writing/" + nid + "/overview",
      "/writing/" + nid + "/audit",
      "/writing/design/" + nid,
      "/writing/" + nid + "/cast",
      "/writing/" + nid + "/foreshadows",
      "/writing/" + nid + "/volume/1",
      "/writing/" + nid + "/volume/1/cast",
      "/writing/" + nid + "/trails",
      "/writing/chapter/" + nid,
      "/writing/" + nid + "/chapter/1",
      "/writing/" + nid + "/chapter/1/plan"
    );
  }

  const errors = [];
  let checked = 0, failed = 0;

  const browser = await chromium.launch({
    headless: true,
    executablePath: process.env.CHROMIUM_PATH || undefined,
  });
  const page = await browser.newPage();

  page.on("pageerror", (err) => {
    errors.push("PAGE_ERR: " + err.message);
  });

  for (const route of ROUTES) {
    try {
      const response = await page.goto(BASE + route, {
        timeout: 15000,
        waitUntil: "domcontentloaded",
      });

      if (response.status() !== 200) {
        errors.push("HTTP_" + response.status() + ": " + route);
        failed++;
      }

      await page.waitForTimeout(800);

      const overlay = await page.$("vite-error-overlay");
      if (overlay) {
        const text = await overlay.textContent();
        errors.push("VITE_OVERLAY: " + route + " - " + text?.substring(0, 200));
        failed++;
      }

      checked++;
    } catch (e) {
      errors.push("LOAD_FAIL: " + route + " - " + e.message?.substring(0, 150));
      failed++;
    }
  }

  await browser.close();

  console.log("Routes checked: " + checked);
  console.log("Failed: " + failed);
  if (errors.length) {
    console.log("Errors:");
    errors.forEach((e) => console.log("  " + e));
  }

  process.exit(failed > 0 ? 1 : 0);
}

main();