(function(){
var rm=window.matchMedia('(prefers-reduced-motion: reduce)').matches;
// scale the live preview to its frame
var v=document.querySelector('.pr-view'),f=v&&v.querySelector('iframe');
function fit(){if(!v)return;var cw=v.clientWidth,iw=cw>=900?1360:Math.max(420,Math.round(cw*1.6)),sc=cw/iw;f.style.width=iw+'px';f.style.height=Math.ceil(v.clientHeight/sc)+'px';v.style.setProperty('--sc',sc);}
fit();window.addEventListener('resize',fit);
// guided tour: scroll the live data room inside the frame, pause on hover
if(f&&!rm){var paused=false,dir=1,y=0,hold=90,card=document.querySelector('.path-room');
card.addEventListener('mouseenter',function(){paused=true});card.addEventListener('mouseleave',function(){paused=false});
card.addEventListener('focusin',function(){paused=true});card.addEventListener('focusout',function(){paused=false});
f.addEventListener('load',function(){var w=f.contentWindow;if(!w)return;
 try{w.document.documentElement.style.scrollBehavior='auto';}catch(e){return;}
 (function step(){var d=w.document.documentElement,max=Math.min(d.scrollHeight-w.innerHeight,5200);
  if(!paused&&document.visibilityState==='visible'){if(hold>0){hold--;}else{y+=dir*1.1;if(y>=max){y=max;dir=-1;hold=120;}if(y<=0){y=0;dir=1;hold=120;}w.scrollTo(0,y);}}
  requestAnimationFrame(step);})();});}
// animated accordions
document.querySelectorAll('details').forEach(function(d){
  var sm=d.querySelector('summary'),body=sm&&sm.nextElementSibling;if(!sm||!body)return;
  sm.addEventListener('click',function(e){
    if(rm||!body.animate)return;e.preventDefault();
    if(d.open){var h=body.offsetHeight;var a=body.animate([{height:h+'px',opacity:1},{height:'0px',opacity:0}],{duration:280,easing:'cubic-bezier(.2,.7,.2,1)'});a.onfinish=function(){d.open=false;};}
    else{d.open=true;var h2=body.offsetHeight;body.animate([{height:'0px',opacity:0},{height:h2+'px',opacity:1}],{duration:380,easing:'cubic-bezier(.2,.7,.2,1)'});}
  });
});
// nudge the first closed box in each group once it scrolls into view
if(!rm&&'IntersectionObserver' in window){var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('nudge');io.unobserve(e.target);}});},{threshold:.6});
document.querySelectorAll('section').forEach(function(sec){var c=sec.querySelector('details:not([open])');if(c)io.observe(c);});}
})();
