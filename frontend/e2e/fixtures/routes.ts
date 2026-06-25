/**
 * 路由 Fixture — 提供测试数据 ID
 *
 * ID 来源：e2e/fixtures/test-data.ts 在 beforeAll 中调用后端 API 创建真实数据。
 * 若 beforeAll 未执行（例如单独运行某个 spec），回退到占位值。
 */
import { getTestData } from './test-data'

/** 替换路由中的占位符为真实测试 ID */
export function fillRoute(path: string): string {
  const td = getTestData()
  return path
    .replace(':novelId', td.novelId)
    .replace(':n', td.chapterNum)
    .replace(':id', td.packageId)
    .replace(':docId', td.docId)
    .replace(':chapterNum', td.chapterNum)
}
