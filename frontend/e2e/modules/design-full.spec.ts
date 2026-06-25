/**
 * @module design-full — 写作设计全流程
 * views: DesignOverview, VolumeDesignView, CastAssignView, ChapterPlanView, ChapterRead, CharacterTrailView
 */
import { test, expect } from "@playwright/test"
import { statSync } from "node:fs"
import { gotoAndCapture, clearModuleScreenshots, VIEWPORT, loadManifest } from "../utils/goto"
import { fillRoute } from "../fixtures/routes"
import { setupTestData } from "../fixtures/test-data"
import { filterRoutes } from "../utils/module-helpers"
import { saveStamp } from "../utils/stamp"

const MODULE = "design-full"
const VIEWS = ["DesignOverview", "VolumeDesignView", "CastAssignView", "ChapterPlanView", "ChapterRead", "CharacterTrailView"]

const manifest = loadManifest()
const routes = filterRoutes(manifest, VIEWS)

test.use({ viewport: VIEWPORT })

test.beforeAll(async ({ request }) => {
  clearModuleScreenshots(MODULE)
  await setupTestData(request)
})

// ponytail: 仅 Phase 1 路由截图，交互测试在已有模块覆盖
for (let i = 0; i < routes.length; i++) {
  const r = routes[i]
  const idx = String(i + 1).padStart(2, "0")
  const fileName = `route-${idx}-${r.view}`

  test(`@route ${r.view}`, async ({ page }) => {
    const fullPath = fillRoute(r.path)
    const result = await gotoAndCapture(page, fullPath, fileName, MODULE)
    expect(result.ok, result.error).toBe(true)
    if (result.path) {
      const stat = statSync(result.path)
      expect(stat.size, `screenshot empty: ${result.path}`).toBeGreaterThan(0)
    }
  })
}

test.afterAll(() => {
  saveStamp(MODULE, routes.length, 0, 0)
})
