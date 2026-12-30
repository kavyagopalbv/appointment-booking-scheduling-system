const all=s=>document.querySelectorAll(s)
function showPage(){
  const page=location.hash==='#appointments'?'appointments':'slots'
  all('[data-page]').forEach(p=>p.hidden=p.dataset.page!==page)
  all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+page))
}
window.onhashchange=showPage
showPage()
for(const panel of all('[data-page]')){
  const date=panel.querySelector('.date'), match=panel.querySelector('.match')
  function filter(){
    let count=0
    for(const card of panel.querySelectorAll('.entry')){
      card.hidden=!!((date.value&&date.value!==card.dataset.date)||(match.value&&match.value!==card.dataset.match))
      if(!card.hidden) count++
    }
    panel.querySelector('.empty').hidden=count>0
  }
  date.onchange=match.onchange=filter
  panel.querySelector('.clear').onclick=()=>{date.value=match.value='';filter()}
  filter()
}
for(const b of all('.choose')) b.onclick=()=>{
  const f=document.querySelector('#booking')
  f.reset()
  f.action='/schedule/book/'+b.dataset.id
  document.querySelector('#selection').textContent=b.dataset.info
  document.querySelector('dialog').showModal()
}
const back=document.querySelector('#back')
if(back)back.onclick=()=>document.querySelector('dialog').close()
for(const form of all('.decision')) form.onsubmit=()=>confirm(form.querySelector('button').textContent+'?')
