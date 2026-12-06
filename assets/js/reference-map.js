/* No storage, analytics, market feed, or external request. */
(function () {
  "use strict";
  const root=document.querySelector("[data-reference-map]");
  if(!root)return;
  const q=s=>root.querySelector(s);
  const pos=v=>{if(String(v).trim()==="")return null;const n=Number(v);return Number.isFinite(n)&&n>=1e-8&&n<=1e12?n:null;};
  const format=n=>n.toLocaleString("en-US",{maximumFractionDigits:8});
  const controls=q("[data-ref-controls]");
  if(controls){
    const filter=q("[data-ref-filter]"), quote=q("[data-ref-quote]"), confirm=q("[data-ref-confirm]");
    const rows=Array.from(root.querySelectorAll("[data-ref-level]")), msg=q("[data-ref-message]"), none=q("[data-ref-none]");
    controls.hidden=false;msg.hidden=false;
    function update(){
      let n=0;const anchor=pos(quote.value), compare=anchor!==null&&confirm.checked;
      rows.forEach(row=>{
        const status=row.dataset.status, mode=filter.value;
        const visible=mode==="all" || mode===status || (mode==="past"&&["historical","issued","expired","terminated"].includes(status));
        row.hidden=!visible;if(visible)n++;
        const distance=row.querySelector("[data-ref-distance]"), p=pos(row.dataset.price);
        distance.hidden=!(compare&&visible&&p!==null);
        if(!distance.hidden){
          const pct=(p/anchor-1)*100;
          distance.textContent=(Math.abs(pct)<0.005?"0.00":(pct>0?"+":"")+pct.toFixed(2))+"% vs quote";
        }else distance.textContent="";
      });
      const scale=q("[data-ref-scale]"), marker=q("[data-ref-marker]"), axisNote=q("[data-ref-axis-note]");
      if(scale&&marker&&axisNote){
        const low=pos(scale.dataset.low), high=pos(scale.dataset.high);
        marker.setAttribute("hidden","");axisNote.hidden=true;
        if(compare&&low!==null&&high!==null){
          axisNote.hidden=false;
          if(anchor<low||anchor>high) axisNote.textContent="Your supplied quote is "+(anchor<low?"below":"above")+" the displayed disclosed range.";
          else {
            const cx=low===high?500:25+950*(anchor-low)/(high-low);
            marker.setAttribute("x1",String(cx));marker.setAttribute("x2",String(cx));marker.removeAttribute("hidden");
            axisNote.textContent="Amber marker: your supplied quote (not a live feed).";
          }
        }
      }
      none.hidden=n!==0;
      msg.textContent=n+" reviewed level"+(n===1?"":"s")+" shown. "+(compare?"Arithmetic versus your supplied $"+format(anchor)+" quote; not live.":quote.value?"Enter a positive finite price and confirm the same share basis to compare.":"Optional: enter a quote and confirm its basis to compare.");
    }
    filter.addEventListener("change",update);quote.addEventListener("input",update);confirm.addEventListener("change",update);update();
  }
  root.querySelectorAll("[data-ref-formula]").forEach(card=>{
    const input=card.querySelector("[data-ref-formula-input]"), output=card.querySelector("[data-ref-formula-result]");
    card.querySelector("[data-ref-formula-control]").hidden=false;
    function update(){const value=pos(input.value),factor=pos(card.dataset.multiplier);output.textContent=value!==null&&factor!==null?"Illustrative: $"+format(value*factor)+" / share":"";}
    input.addEventListener("input",update);update();
  });
}());
