async function e(){try{let e=await fetch(new URL(`/api/argus_static/argus_logo.png`,window.location.origin),{credentials:`same-origin`});if(!e.ok)return null;let t=await e.blob(),n=URL.createObjectURL(t),r=new Image,i=new Promise((e,t)=>{r.onload=()=>e(),r.onerror=()=>t(/* @__PURE__ */ Error(`Argus logo image could not be decoded`))});try{r.src=n,typeof r.decode==`function`?await r.decode():await i}finally{URL.revokeObjectURL(n)}let a=document.createElement(`canvas`);a.width=384,a.height=384;let o=a.getContext(`2d`);if(!o)return null;o.imageSmoothingEnabled=!0,o.imageSmoothingQuality=`high`,o.fillStyle=`#0d1426`,o.fillRect(0,0,384,384);let s=Math.min(384/r.naturalWidth,384/r.naturalHeight),c=r.naturalWidth*s,l=r.naturalHeight*s;o.drawImage(r,(384-c)/2,(384-l)/2,c,l);let u=await new Promise(e=>a.toBlob(e,`image/jpeg`,.95));return u?{bytes:new Uint8Array(await u.arrayBuffer()),width:384,height:384}:null}catch(e){return console.warn(`Argus PDF logo could not be loaded:`,e),null}}function t(e,t,n){let r=t.labels,i=Math.max(1,Math.ceil(e.length/22)),a=t.logo,o=a?.bytes?.length?5:null,s=o?6:5,c=Array.from({length:i},(e,t)=>s+t*2),l=(e,t,n,r,i,a)=>`BT /${e} ${t} Tf ${n} rg ${r} ${i} Td (${(e=>Array.from(String(e??`-`).normalize(`NFC`)).map(e=>{let t=e.codePointAt(0)??0;if(t>=32&&t<=255)return e;let n=e.normalize(`NFKD`).replace(/[\u0300-\u036f]/g,``);return Array.from(n).map(e=>(e.codePointAt(0)??0)<=255?e:`?`).join(``)||` `}).join(``).replace(/[\\()]/g,`\\$&`).replace(/[\r\n\t]/g,` `))(a)}) Tj ET
`,u=[],d=o?94:36;for(let a=0;a<i;a++){let s=e.slice(a*22,(a+1)*22),c=``;c+=`q 0.05 0.08 0.15 rg 0 720 612 72 re f Q
`,o&&(c+=`q 46 0 0 46 36 733 cm /ArgusLogo Do Q
`),c+=l(`F2`,13,`1 1 1`,d,761,r.title),c+=l(`F1`,8,`0.82 0.87 0.93`,d,744,`${r.home}: ${t.homeName}`),c+=l(`F1`,7.5,`0.82 0.87 0.93`,d,731,`${r.range}: ${t.rangeFrom} - ${t.rangeTo}   |   ${r.generated}: ${t.generatedAt}   |   ${r.total}: ${e.length}`),c+=`q 0.12 0.18 0.28 rg 36 688 540 20 re f Q
`,c+=l(`F2`,7.5,`1 1 1`,41,694,r.date),c+=l(`F2`,7.5,`1 1 1`,161,694,r.action),c+=l(`F2`,7.5,`1 1 1`,301,694,r.user),c+=l(`F2`,7.5,`1 1 1`,426,694,r.detail);let f=668;s.forEach((e,t)=>{t%2==0&&(c+=`q 0.96 0.97 0.98 rg 36 ${f-4} 540 20 re f Q
`),c+=`q 0.88 0.88 0.88 RG 0.5 w 36 ${f-4} m 576 ${f-4} l S Q
`,c+=l(`F1`,7.2,`0.15 0.15 0.15`,41,f+2,String(e.ts||`-`).slice(0,22)),c+=l(`F2`,7.2,`0.1 0.2 0.4`,161,f+2,String(e.action||`-`).slice(0,24)),c+=l(`F1`,7.2,`0.2 0.2 0.2`,301,f+2,String(e.user||`Argus`).slice(0,21)),c+=l(`F1`,7,`0.3 0.3 0.3`,426,f+2,String(e.detail||`-`).slice(0,37)),f-=22}),e.length||(c+=l(`F1`,9,`0.4 0.4 0.4`,44,662,r.empty)),c+=`q 0.8 0.8 0.8 RG 0.5 w 36 42 m 576 42 l S Q
`,c+=l(`F1`,7,`0.5 0.5 0.5`,36,29,r.footer),c+=l(`F1`,7,`0.5 0.5 0.5`,496,29,n(a+1,i)),u.push(c)}let f=`%PDF-1.4
`,p=[0],m=(e,t)=>{p[e]=f.length,f+=`${e} 0 obj
${t}
endobj
`};if(m(1,`<< /Type /Catalog /Pages 2 0 R >>`),m(2,`<< /Type /Pages /Kids [${c.map(e=>`${e} 0 R`).join(` `)}] /Count ${i} /MediaBox [0 0 612 792] >>`),m(3,`<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>`),m(4,`<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>`),o&&a){let e=Array.from(a.bytes,e=>String.fromCharCode(e)).join(``);m(o,`<< /Type /XObject /Subtype /Image /Width ${a.width} /Height ${a.height} /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ${a.bytes.length} >>
stream
${e}
endstream`)}u.forEach((e,t)=>{let n=c[t],r=n+1,i=o?` /XObject << /ArgusLogo ${o} 0 R >>`:``;m(n,`<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 3 0 R /F2 4 0 R >>${i} >> /Contents ${r} 0 R >>`),m(r,`<< /Length ${e.length} >>
stream
${e}endstream`)});let h=f.length;f+=`xref
0 ${p.length}
0000000000 65535 f 
`;for(let e=1;e<p.length;e++)f+=`${String(p[e]).padStart(10,`0`)} 00000 n 
`;return f+=`trailer
<< /Size ${p.length} /Root 1 0 R >>
startxref
${h}
%%EOF`,Uint8Array.from(f,e=>e.charCodeAt(0)&255)}export{t as generateHistoryPDF,e as loadHistoryLogo};