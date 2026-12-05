(function(){
 if(typeof document==='undefined')return;
 const select=document.getElementById('study-horizon');if(!select)return;
 select.addEventListener('change',()=>{for(const row of document.querySelectorAll('[data-study-horizon]'))row.hidden=select.value!=='all'&&row.dataset.studyHorizon!==select.value;});
})();
