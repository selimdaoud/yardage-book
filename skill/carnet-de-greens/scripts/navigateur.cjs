/* Ouvre un paysage dans un Chrome sans écran. three est servi depuis node_modules si présent, sinon depuis le CDN. */
const fs=require('fs'),path=require('path');
exports.ouvrir=async(dossier,page,vue={width:1280,height:720},mobile=false)=>{
 const base=path.resolve(dossier),cherche=n=>{for(const d of[base,process.cwd(),path.dirname(base),__dirname,path.join(__dirname,'..')]){const p=path.join(d,'node_modules',n);if(fs.existsSync(p))return p}};
 const pw=cherche('playwright')||'playwright';let chromium;try{({chromium}=require(pw))}catch{console.error('Playwright manque : npm i playwright three@0.170.0 (et npx playwright install chromium si Chrome est absent)');process.exit(1)}
 const exe=process.env.CHROME||['/usr/bin/google-chrome','/usr/bin/chromium','/usr/bin/chromium-browser'].find(f=>fs.existsSync(f)),three=cherche('three');
 const b=await chromium.launch({executablePath:exe,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
 const c=await b.newContext({viewport:vue,hasTouch:mobile,isMobile:mobile}),p=await c.newPage();
 p.on('pageerror',e=>console.log('ERREUR',e.message));p.on('console',m=>{if(m.type()=='error'&&!/ERR_FAILED|Failed to load/.test(m.text()))console.log('CONSOLE',m.text().slice(0,900))});
 const T={html:'text/html',js:'text/javascript',json:'application/json',webp:'image/webp',jpg:'image/jpeg',png:'image/png'};
 await p.route('**/*',r=>{const u=r.request().url();if(three&&u.includes('three@0.170.0/'))return r.fulfill({path:path.join(three,u.split('three@0.170.0/')[1]),contentType:'text/javascript'});
  if(u.startsWith('http://paysage.localhost/')){const f=path.join(base,decodeURIComponent(new URL(u).pathname.slice(1))||'index.html');return f.startsWith(base)&&fs.existsSync(f)?r.fulfill({path:f,contentType:T[f.split('.').pop()]}):r.fulfill({status:404,body:''})}return /^(data|blob):/.test(u)||/jsdelivr/.test(u)?r.continue():r.abort()});
 await p.addInitScript(()=>{window.requestAnimationFrame=()=>0});   // les images sont avancées à la main : résultat identique à chaque essai
 await p.goto('http://paysage.localhost/'+page);return{b,p}};
