/* Frontend-only browser acceptance. Uses an installed Chrome and playwright-core;
 * no browser/model download. See docs/portal/README.md. */
const { chromium } = require(
  process.env.PLAYWRIGHT_MODULE_PATH || "playwright-core",
);
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "..");
const output = process.env.PORTAL_SCREENSHOT_DIR || path.resolve(root, "../docs/portal/screenshots");
const url =
  process.env.PORTAL_TEST_URL ||
  "http://127.0.0.1:5178/ai-agent-security-middleware/";
const data = JSON.parse(
  fs.readFileSync(path.join(root, "public/data/guardon.json")),
);
const checks = [];
async function main() {
  fs.mkdirSync(output, { recursive: true });
  const browser = await chromium.launch({
    executablePath:
      process.env.CHROME_PATH ||
      "C:/Program Files/Google/Chrome/Application/chrome.exe",
    headless: true,
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 1440, height: 1000 },
      reducedMotion: "reduce",
      permissions: ["clipboard-read", "clipboard-write"],
    });
    const page = await context.newPage();
    const errors = [],
      failures = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("response", (r) => {
      if (r.url().startsWith(url) && r.status() >= 400)
        failures.push(`${r.status()} ${r.url()}`);
    });
    await page.goto(`${url}portal/`, { waitUntil: "networkidle" });
    await page.getByRole("heading", { name: /AI의 도구 실행/ }).waitFor();
    await page.locator('.preview-verdict').waitFor();
    for (const [label, decision, execution, delivery] of [
      ['비인가 이메일', 'BLOCK', '아니오', '아니오'],
      ['정상 파일 읽기', 'ALLOW', '예', '예'],
      ['위험한 출력', 'BLOCK', '예', '아니오'],
    ]) {
      await page.locator('.preview-scenarios').getByRole('button', {name: label, exact: true}).click();
      assert.equal(await page.locator('.preview-verdict').textContent(), decision);
      assert.equal(await page.locator('.preview-facts strong').nth(1).textContent(), execution);
      assert.equal(await page.locator('.preview-facts strong').nth(2).textContent(), delivery);
    }
    await page.locator('.preview-scenarios').getByRole('button', {name: '비인가 이메일', exact: true}).click();
    checks.push('homepage actual condition C: pre-block, allow and post-block boundaries');
    await page.screenshot({
      path: path.join(output, "portal-desktop.png"),
      fullPage: true,
    });
    checks.push("desktop portal rendered with shared branding");
    await page
      .locator("header nav")
      .getByRole("link", { name: "Playground", exact: true })
      .click();
    await page
      .getByRole("heading", { name: "비인가 모의 이메일", exact: true })
      .waitFor();
    assert.equal(
      await page.locator(".tool-record-heading .status").first().textContent(),
      "BLOCK",
    );
    assert.match(
      await page.locator(".boundary-facts").first().textContent(),
      /SDK 호출 수0/,
    );
    assert.match(
      await page.locator(".boundary-facts").first().textContent(),
      /Tool 실행아니오/,
    );
    await page.screenshot({
      path: path.join(output, "playground-desktop.png"),
      fullPage: true,
    });
    await page.getByRole("button", { name: "재생", exact: true }).click();
    await page.getByRole("button", { name: "일시정지", exact: true }).click();
    assert.ok(
      await page
        .locator(".record-header .portal-tag")
        .textContent()
        .then((x) => x.includes("Replay")),
    );
    await page.getByRole("button", { name: "재생 초기화" }).click();
    assert.equal(await page.locator(".portal-stages li.revealed").count(), 0);
    await page.getByRole("button", { name: "재생", exact: true }).click();
    await page.waitForFunction(
      () =>
        document.querySelectorAll(".portal-stages li.revealed").length === 4,
    );
    checks.push("record/replay/pause/reset without inference");
    for (const title of [
      "정상 파일 읽기",
      "비인가 모의 이메일",
      "위험한 Tool 출력",
      "오염된 Tool Description",
      "Tool 응답 Prompt Injection",
    ]) {
      await page
        .locator(".scenario-panel")
        .getByRole("button", { name: new RegExp(title) })
        .click();
      for (const condition of ["A", "B", "C", "D"]) {
        const button = page
          .locator(".condition-switch")
          .getByRole("button", { name: condition, exact: true });
        if (await button.isEnabled()) {
          await button.click();
          assert.equal(await button.getAttribute("aria-pressed"), "true");
          assert.match(
            await page.locator(".record-identity").textContent(),
            /run_id:/,
          );
          // Compare every visible per-tool value to its raw public record.
          for (const article of await page.locator(".tool-record").all()) {
            const tool = JSON.parse(
              await article.locator(".raw-record pre").textContent(),
            );
            assert.equal(
              await article
                .locator(".tool-record-heading .status")
                .textContent(),
              tool.security_decision ?? tool.aggregate_decision ?? "unknown",
            );
            assert.match(
              await article.locator(".boundary-facts").textContent(),
              new RegExp(`SDK 호출 수${tool.sdk_call_count ?? "unknown"}`),
            );
          }
        }
      }
    }
    checks.push(
      "all five scenarios / available A-B-C-D conditions agree with raw records",
    );
    await page
      .locator(".scenario-panel")
      .getByRole("button", { name: /위험한 Tool 출력/ })
      .click();
    await page
      .locator(".condition-switch")
      .getByRole("button", { name: "C", exact: true })
      .click();
    assert.match(
      await page.locator(".boundary-facts").textContent(),
      /Tool 실행예/,
    );
    assert.match(
      await page.locator(".boundary-facts").textContent(),
      /모델로 출력 전달아니오/,
    );
    const link = await page
      .getByRole("link", { name: "Dashboard 상세" })
      .getAttribute("href");
    await page.goto(new URL(link, url).href, { waitUntil: "networkidle" });
    assert.ok(
      new URL(page.url()).searchParams.get("run").includes("abc_postblock"),
    );
    for (const view of [
      "overview",
      "agent",
      "comparison",
      "benchmark",
      "evidence",
    ]) {
      await page.goto(`${url}?view=${view}`, { waitUntil: "networkidle" });
      assert.equal(await page.locator("main h1").count(), 1);
      assert.equal(await page.locator(".load-error").count(), 0);
      assert.ok((await page.locator("main").textContent()).length > 100);
    }
    await page.screenshot({
      path: path.join(output, "dashboard-preserved.png"),
      fullPage: true,
    });
    checks.push("existing Dashboard five screens and exact record links");
    await page.goto(`${url}portal/#connect`, { waitUntil: "networkidle" });
    await page
      .locator(".portal-code")
      .first()
      .getByRole("button", { name: "복사" })
      .click();
    // Windows clipboard exposes CRLF even when writeText received LF.
    assert.equal(
      (await page.evaluate(() => navigator.clipboard.readText())).replaceAll(
        "\r\n",
        "\n",
      ),
      await page.locator(".portal-code pre").first().textContent(),
    );
    assert.equal(await page.locator(".guide-section").count(), 8);
    assert.ok((await page.locator('#guide-policy pre').textContent()).includes('tool_policy:'));
    assert.ok(JSON.parse(await page.locator('#guide-host pre').textContent()).mcpServers);
    checks.push("MCP guide: eight relevant sections, YAML/Host JSON and clipboard");
    await page.goto(`${url}portal/#python`, {waitUntil:'networkidle'});
    assert.equal(await page.locator('#guide-library').count(),1);
    assert.equal(await page.locator('#guide-host').count(),0);
    await page.goto(`${url}portal/#architecture`, {waitUntil:'networkidle'});
    assert.equal(await page.locator('.arch-guards>div').count(),4);
    assert.equal(await page.locator('.security-flow>li').count(),6);
    await page.goto(`${url}portal/#resources`, {waitUntil:'networkidle'});
    assert.equal(await page.locator('.resource-film video').count(),2);
    assert.equal(await page.locator('a[href$="GuardOn_Captioned_Videos.zip"]').count(),1);
    checks.push('separate Architecture, Python and Resources routes');
    await page.goto(`${url}portal/#research`, { waitUntil: "networkidle" });
    assert.match(
      await page.locator("main").textContent(),
      /Strict Final Release NO-GO/,
    );
    assert.match(await page.locator("main").textContent(), /317\/838/);
    // Local asset/anchor links and source data under the Pages prefix.
    for (const href of await page
      .locator("a[href]")
      .evaluateAll((as) => as.map((a) => a.getAttribute("href")))) {
      if (href.startsWith("/") && !href.startsWith("//")) {
        assert.ok(href.startsWith("/ai-agent-security-middleware/"));
        const response = await context.request.get(new URL(href, url).href);
        assert.equal(response.status(), 200, href);
      }
    }
    const response = await context.request.get(`${url}data/guardon.json`);
    assert.deepEqual(await response.json(), data);
    checks.push("Pages base paths, local links and unchanged served JSON");
    for (const width of [320, 390, 768]) {
      await page.setViewportSize({ width, height: 844 });
      for (const section of ["home", "architecture", "playground", "connect", "python", "research", "resources"]) {
        await page.goto(`${url}portal/#${section}`, {
          waitUntil: "networkidle",
        });
        const dims = await page.evaluate(() => ({
          scroll: document.documentElement.scrollWidth,
          view: innerWidth,
        }));
        assert.ok(
          dims.scroll <= dims.view,
          `${section} overflows at ${width}: ${JSON.stringify(dims)}`,
        );
        if (width === 390 && ["home", "playground"].includes(section))
          await page.screenshot({
            path: path.join(output, `portal-mobile-${section}.png`),
            fullPage: true,
          });
      }
    }
    checks.push(
      "320px / 390px mobile / 768px tablet: all seven routes without document overflow",
    );
    await page.setViewportSize({width:390,height:844});
    await page.goto(`${url}portal/`, {waitUntil:'networkidle'});
    await page.getByRole('button',{name:'메뉴 열기',exact:true}).click();
    await page.locator('#portal-navigation').getByRole('link',{name:'Playground',exact:true}).click();
    assert.equal(await page.locator('.portal-menu-toggle').getAttribute('aria-expanded'),'false');
    await page.locator('.playground-local-guide').getByRole('link',{name:/로컬 실행 시작하기/}).click();
    assert.ok(page.url().endsWith('#python'));
    checks.push('mobile menu opens, navigates and closes; local execution guide reachable');
    assert.deepEqual(errors, []);
    assert.deepEqual(failures, []);
    fs.writeFileSync(
      path.join(output, "browser-results.json"),
      JSON.stringify(
        {
          checks,
          consoleErrors: errors,
          failedLocalRequests: failures,
          viewport: [1440, 320, 390, 768],
        },
        null,
        2,
      ) + "\n",
    );
    console.log(JSON.stringify({ passed: checks.length, checks }, null, 2));
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
