const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch();const p=await b.newPage();
await p.goto('file://'+process.argv[2]);await p.emulateMedia({media:'print'});
const st='font-family:Carlito,Calibri,Arial;font-size:7.5pt;width:100%;padding:0 0.6in;display:flex;justify-content:space-between;color:#777';
await p.pdf({path:process.argv[3],format:'Letter',displayHeaderFooter:true,preferCSSPageSize:true,
headerTemplate:`<div style="${st};border-bottom:0.5px solid #ccc;margin:0 0.6in;padding:0 0 3px">`+`<span>Titan Plant 1 Closed Vent System Modifications — Flare FL-12100</span><span style="color:#1f3a5f;font-weight:700">Weekly Chief Inspector Report · CIR-W-2026-12-05</span></div>`,
footerTemplate:`<div style="${st};border-top:0.5px solid #ccc;margin:0 0.6in;padding:3px 0 0"><span>Davy Francis | Chief Inspector | MPLX Titan Plant 1 Gas Plant</span><span>Page <span class="pageNumber"></span> of <span class="totalPages"></span></span></div>`});
await b.close();})();
