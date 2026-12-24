'use strict';
const PRODUCTS = [
  {id:'chair',name:'The Sunday Lounge Chair',category:'Furniture',price:420,image:'boucle-chair.webp',tag:'BESTSELLER'},
  {id:'vase',name:'Noma Ceramic Vase',category:'Decor',price:68,image:'ceramic-vase.webp',tag:'NEW ARRIVAL'},
  {id:'stool',name:'Arc Solid Oak Stool',category:'Furniture',price:185,image:'oak-stool.webp',tag:''},
  {id:'lamp',name:'Solstice Table Lamp',category:'Decor',price:149,image:'mushroom-lamp.webp',tag:'STAFF PICK'},
  {id:'cushions',name:'Everyday Linen Cushions',category:'Textiles',price:79,image:'linen-cushions.webp',tag:''},
  {id:'throw',name:'Sunday Woven Throw',category:'Textiles',price:96,image:'woven-throw.webp',tag:''}
];
const STORAGE_KEY='forma-and-found-demo-cart';
const $=id=>document.getElementById(id);
const dollars=n=>new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(n);
function loadCart(){try{let v=JSON.parse(localStorage.getItem(STORAGE_KEY)||'{}');if(!v||typeof v!=='object'||Array.isArray(v))return {};let out={};for(const p of PRODUCTS){let q=v[p.id];if(Number.isInteger(q)&&q>0)out[p.id]=Math.min(q,99)}return out}catch{return {}}}
let cart=loadCart();let toastTimer;
function saveCart(){try{localStorage.setItem(STORAGE_KEY,JSON.stringify(cart))}catch{}renderCart()}
function notify(msg){const el=$('toast');el.textContent=msg;el.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('show'),3100)}
function renderProducts(filter='all'){
  const shown=PRODUCTS.filter(p=>filter==='all'||p.category===filter);
  $('productTotal').textContent=String(shown.length).padStart(2,'0')+' pieces';
  $('productsGrid').innerHTML=shown.map(p=>`<article class="product-card"><div class="product-photo"><img loading="lazy" width="512" height="512" src="/assets/${p.image}" alt="${p.name}">${p.tag?`<span class="product-tag">${p.tag}</span>`:''}<button class="quick-add" type="button" data-add="${p.id}" aria-label="Add ${p.name} to bag">+</button></div><div class="product-info"><div><p class="product-category">${p.category.toUpperCase()}</p><h3>${p.name}</h3></div><span class="price">${dollars(p.price)}</span></div></article>`).join('');
}
function renderCart(){
 const count=Object.values(cart).reduce((a,b)=>a+b,0);
 $('cartCount').textContent=count;$('cartDrawerCount').textContent=`(${count})`;
 const selected=PRODUCTS.filter(p=>cart[p.id]);
 $('cartItems').innerHTML=selected.length?selected.map(p=>`<div class="drawer-item"><img src="/assets/${p.image}" alt=""><div><h3>${p.name}</h3><p>${p.category}</p><div class="qty-controls"><button type="button" data-qty="${p.id}" data-delta="-1" aria-label="Remove one ${p.name}">−</button><span>${cart[p.id]}</span><button type="button" data-qty="${p.id}" data-delta="1" aria-label="Add one ${p.name}">+</button></div></div><strong>${dollars(p.price*cart[p.id])}</strong></div>`).join(''):`<div class="empty-cart"><span class="empty-icon">◌</span>Your bag is waiting for something lovely.<br>Browse the collection to get started.</div>`;
 $('cartSubtotal').textContent=dollars(selected.reduce((a,p)=>a+p.price*cart[p.id],0));
 $('checkoutBtn').disabled=count===0;$('checkoutBtn').style.opacity=count?1:.5;
}
let previouslyFocused=null;
function openCart(){previouslyFocused=document.activeElement;$('cartDrawer').hidden=false;$('overlay').hidden=false;$('cartBtn').setAttribute('aria-expanded','true');document.body.style.overflow='hidden';$('cartClose').focus()}
function closeCart(){$('cartDrawer').hidden=true;$('overlay').hidden=true;$('cartBtn').setAttribute('aria-expanded','false');document.body.style.overflow='';if(previouslyFocused?.focus)previouslyFocused.focus()}
$('productsGrid').addEventListener('click',e=>{const b=e.target.closest('[data-add]');if(!b)return;let id=b.dataset.add;cart[id]=Math.min((cart[id]||0)+1,99);saveCart();notify('Added to your bag');});
$('cartItems').addEventListener('click',e=>{const b=e.target.closest('[data-qty]');if(!b)return;let id=b.dataset.qty;cart[id]=Math.max(0,Math.min(99,(cart[id]||0)+Number(b.dataset.delta)));if(!cart[id])delete cart[id];saveCart()});
document.querySelectorAll('.filter').forEach(b=>b.addEventListener('click',()=>{document.querySelectorAll('.filter').forEach(x=>{x.classList.toggle('active',x===b);x.setAttribute('aria-pressed',String(x===b))});renderProducts(b.dataset.filter)}));
$('cartBtn').addEventListener('click',openCart);$('cartClose').addEventListener('click',closeCart);$('overlay').addEventListener('click',closeCart);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('cartDrawer').hidden)closeCart();if(e.key==='Tab'&&!$('cartDrawer').hidden){let nodes=[...$('cartDrawer').querySelectorAll('button:not([disabled])')];let first=nodes[0],last=nodes[nodes.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus()}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus()}}});
$('menuBtn').addEventListener('click',()=>{let show=$('mobileLinks').hidden;$('mobileLinks').hidden=!show;$('menuBtn').setAttribute('aria-expanded',String(show))});
$('mobileLinks').addEventListener('click',e=>{if(e.target.closest('a')){$('mobileLinks').hidden=true;$('menuBtn').setAttribute('aria-expanded','false')}});
$('newsletterForm').addEventListener('submit',e=>{e.preventDefault();notify('Thanks for joining! This is a demo — no email was sent.');e.target.reset()});
$('checkoutBtn').addEventListener('click',()=>notify('Checkout is intentionally disabled in this classroom demo.'));
$('year').textContent=new Date().getFullYear();renderProducts();renderCart();
fetch('/api/meta',{cache:'no-store'}).then(r=>{if(!r.ok)throw Error('No metadata');return r.json()}).then(d=>{$('buildBadge').textContent=`DEMO · VERSION ${String(d.version||'unknown').slice(0,40)}`;$('liveVersion').textContent=`BUILD · ${String(d.version||'unknown').slice(0,16).toUpperCase()}  ↗`}).catch(()=>{$('buildBadge').textContent='DEMO · PREVIEW MODE'});
