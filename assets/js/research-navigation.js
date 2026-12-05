(()=>{'use strict';
function reveal(){
  const id=location.hash.slice(1);
  if(!id)return;
  const target=document.getElementById(id);
  if(target instanceof HTMLDetailsElement){
    target.open=true;
    requestAnimationFrame(()=>target.scrollIntoView({block:'start'}));
  }
}
window.addEventListener('hashchange',reveal);
document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',()=>{
  if(a.hash===location.hash)reveal();
}));
reveal();
})();
