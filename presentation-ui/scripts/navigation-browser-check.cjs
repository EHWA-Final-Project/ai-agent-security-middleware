/* Uses installed Chrome/playwright-core. Frontend only; no downloads. */
const { chromium } = require(process.env.PLAYWRIGHT_MODULE_PATH || 'playwright-core');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const base = process.env.PORTAL_TEST_URL || 'http://127.0.0.1:5179/ai-agent-security-middleware/';
async function main() {
  const browser = await chromium.launch({executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:2});
    const errors=[];page.on('pageerror',e=>errors.push(e.message));
    await page.goto(base+'portal/#home',{waitUntil:'networkidle'});
    for(const route of ['architecture','playground','evidence','connect','evaluation','resources']){
      await page.locator(`#nav-page-${route}`).click();await page.waitForURL(`**/#${route}`);
      assert.equal(await page.locator('.nav-panel:not([hidden])').count(),0,'direct navigation closes submenu');
    }
    await page.goto(base+'portal/#home',{waitUntil:'networkidle'});
    const trigger=page.locator('#nav-trigger-playground'), panel=page.locator('#nav-panel-playground');
    await trigger.hover();assert.equal(await trigger.getAttribute('aria-expanded'),'true');assert(await panel.isVisible());
    await panel.locator('a').first().hover();await page.waitForTimeout(220);assert(await panel.isVisible(),'pointer can enter panel');
    const shot=process.env.PORTAL_SCREENSHOT_DIR;
    if(shot){fs.mkdirSync(shot,{recursive:true});await page.screenshot({path:path.join(shot,'desktop-dropdown.png')});}
    await page.mouse.move(5,700);await page.waitForTimeout(220);assert(!(await panel.isVisible()),'pointer leave closes panel');
    await trigger.focus();await page.keyboard.press('Enter');assert(await panel.isVisible());
    await page.keyboard.press('Tab');assert.equal(await page.evaluate(()=>document.activeElement.getAttribute('href')),'#playground');
    await page.keyboard.press('Escape');assert(!(await panel.isVisible()));assert(await trigger.evaluate(e=>e===document.activeElement));
    await page.keyboard.press('ArrowDown');assert(await panel.isVisible());await page.waitForFunction(()=>document.activeElement?.getAttribute('href')==='#playground');
    await panel.locator('a').first().click();await page.locator('.playground-layout').waitFor();assert(!(await panel.isVisible()));
    await page.locator('#nav-trigger-evidence').click();assert(await page.locator('#nav-panel-evidence').isVisible());await page.mouse.click(8,700);assert(!(await page.locator('#nav-panel-evidence').isVisible()),'outside click closes');
    await page.locator('#nav-trigger-resources').focus();await page.keyboard.press('Enter');
    for(let i=0;i<5;i++)await page.keyboard.press('Tab');assert(!(await page.locator('#nav-panel-resources').isVisible()),'tab out closes');
    for(const width of [768,1024]){await page.setViewportSize({width,height:900});await page.locator('#nav-trigger-connect').hover();assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));const box=await page.locator('#nav-panel-connect').boundingBox();assert(box.x>=0&&box.x+box.width<=width);}
    const mobile=await browser.newPage({viewport:{width:390,height:844},deviceScaleFactor:2,isMobile:true,hasTouch:true});
    await mobile.goto(base+'portal/#home',{waitUntil:'networkidle'});await mobile.locator('.portal-menu-toggle').tap();await mobile.locator('#nav-trigger-connect').tap();assert(await mobile.locator('#nav-panel-connect').isVisible());
    assert(await mobile.locator('#nav-panel-connect .nav-panel-intro').evaluate(e=>e.scrollWidth<=e.clientWidth),'mobile description wraps');
    if(shot)await mobile.screenshot({path:path.join(shot,'mobile-dropdown.png')});
    assert(await mobile.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await mobile.locator('#nav-panel-connect a[href="#python"]').tap();await mobile.waitForURL('**/#python');assert(!(await mobile.locator('#portal-navigation').isVisible()));
    await mobile.locator('.portal-menu-toggle').tap();assert(!(await mobile.locator('#nav-panel-connect').isVisible()),'reopening starts collapsed');await mobile.locator('#nav-trigger-evidence').tap();assert(await mobile.locator('#nav-panel-evidence').isVisible());await mobile.locator('#nav-trigger-evidence').tap();assert(!(await mobile.locator('#nav-panel-evidence').isVisible()));
    await mobile.locator('#nav-page-evidence').tap();await mobile.waitForURL('**/#evidence');assert(!(await mobile.locator('#portal-navigation').isVisible()),'mobile page label navigates and closes menu');
    assert.deepEqual(errors,[]);console.log('PASS: hover traversal, mouse leave, keyboard Enter/Tab/ArrowDown/Escape/focus, outside click, navigation close, tablet bounds, mobile tap/toggle/reset.');
  } finally { await browser.close(); }
}
main().catch(e=>{console.error(e);process.exit(1)});

