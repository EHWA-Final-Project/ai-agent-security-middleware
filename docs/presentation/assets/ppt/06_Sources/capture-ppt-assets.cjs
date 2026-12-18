const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('./portal-browser/node_modules/playwright-core');
const root=path.resolve(__dirname,'../GuardOn_PPT_Assets');
const base='https://ehwa-final-project.github.io/ai-agent-security-middleware/';
const provenance=[];
async function main(){
 for(const dir of ['01_Site_Playground','02_Dashboard_Evidence','03_Architecture','04_MCP_Execution','05_QR','06_Sources'])fs.mkdirSync(path.join(root,dir),{recursive:true});
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try{
 const page=await browser.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:1});
 async function shot(file,locator,notes){await page.evaluate(()=>document.fonts.ready);if(locator)await locator.screenshot({path:path.join(root,file)});else await page.screenshot({path:path.join(root,file)});provenance.push({file,url:page.url(),notes,capturedAt:new Date().toISOString()});}
 async function go(route){await page.goto(base+route,{waitUntil:'networkidle'});await page.locator('main').waitFor();}
 await go('portal/');await shot('01_Site_Playground/01_Official_Portal.png',null,'Published portal; 1920x1080');
 await go('portal/#playground');await shot('01_Site_Playground/02_Recorded_Playground.png',null,'Recorded data, not live model execution');
 await page.locator('.condition-switch').getByRole('button',{name:'C',exact:true}).click();
 await page.locator('.guard-details').first().locator('summary').first().click();
 await page.locator('.guard-details').first().scrollIntoViewIfNeeded();
 await shot('02_Dashboard_Evidence/06_Recorded_Guard_Evidence.png',null,'Recorded guard detail; available fields only');
 await page.locator('.scenario-panel').getByRole('button',{name:/위험한 Tool 출력/}).click();
 await page.locator('.condition-switch').getByRole('button',{name:'C',exact:true}).click();
 await page.evaluate(()=>window.scrollTo(0,0));await shot('01_Site_Playground/03_Output_Control.png',null,'Recorded: execution and delivery are separate');
 const detail=await page.getByRole('link',{name:'Dashboard 상세'}).getAttribute('href');
 await page.goto(new URL(detail,base).href,{waitUntil:'networkidle'});
 await shot('02_Dashboard_Evidence/07_Dashboard_Record_Detail.png',null,'Deep link to the actual Recorded run');
 for(const [i,view] of ['overview','agent','comparison','benchmark','evidence'].entries()){
  await go('?view='+view);await shot(`02_Dashboard_Evidence/0${i+1}_Dashboard_${view}.png`,null,'Existing published Dashboard; original evaluation values');
 }
 await go('portal/#connect');await shot('04_MCP_Execution/01_MCP_Connection_Guide.png',null,'Installation guide, not a running remote MCP service');
 await go('portal/#python');await shot('04_MCP_Execution/02_Python_Library_Guide.png',null,'Python Library integration guide');
 await page.setViewportSize({width:1440,height:1000});
 await go('portal/#architecture');
 await shot('03_Architecture/01_System_Architecture.png',page.locator('.architecture-system'),'Implementation-based published system diagram');
 await shot('03_Architecture/02_Library_and_MCP_Proxy.png',page.locator('.integration-choice'),'Customer process boundaries; proxy does not see full prompt/context automatically');
 await shot('03_Architecture/03_Security_Execution_Flow.png',page.locator('.security-flow'),'Pre-execution block vs post-execution output control');
 await shot('03_Architecture/04_Cross_Layer_B_C_D.png',page.locator('.portal-section').filter({has:page.getByRole('heading',{name:'Cross-layer: B / C / D',exact:true})}),'Independent / Linked / Adaptive Linked');
 await page.setViewportSize({width:390,height:844});await go('portal/');await shot('01_Site_Playground/04_Mobile_Portal.png',null,'Chrome mobile viewport, not physical phone');
 fs.writeFileSync(path.join(root,'06_Sources/capture-provenance.json'),JSON.stringify(provenance,null,2));
 console.log(JSON.stringify({captured:provenance.length,root}));
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1});
