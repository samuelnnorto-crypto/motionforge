const $=s=>document.querySelector(s)
const v=$('#film'), stage=$('#stage'), slider=$('#progress')
const chapters=[
  [1,24,'The dial','A 118° sweep catches highlights along 96 flutes in the grip.'],
  [49,92,'Lift-off','Four screws turn about their own axes before the plate lifts clear of the shaft.'],
  [121,146,'Inside the stack','The encoder sits between the aluminium cover and the board. Show parts for a labeled view.'],
  [169,208,'Reassembly','The board settles first. The cover follows, then the screws and dial return to their seats.']
]
const layers=[
 ['Dial',405,119,250,96],['Screws',632,216,733,172],['Cover',321,292,195,256],
 ['Encoder',492,369,723,368],['PCB',358,450,229,465],['Base',599,563,739,568]
]
const tstr=sec=>'00:'+String(Math.min(12,Math.floor(sec))).padStart(2,'0')
$('.shots').innerHTML=chapters.map(([first,frame,label],i)=>`<button data-num="${i}" aria-label="Pause on ${label}"><span class="chapterTime">${tstr((first-1)/24)}</span><span>${label}</span><svg viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><path d="M3 10h14m-6-6 6 6-6 6"/></svg></button>`).join('')
$('#calls').innerHTML=layers.map(([label,x,y,a,b])=>{
  const r=a>x?1:-1,start=a+5*r
  return `<path d="M${x},${y} L${x+48*r},${b} H${a}" fill="none" stroke="#162738" stroke-width="2"/><circle cx="${x}" cy="${y}" r="5.5" fill="#f06122" stroke="#fff" stroke-width="2.8"/><rect x="${start+(r>0?0:-160)}" y="${b-22}" width="160" height="44" rx="5" fill="#122333"/><text x="${start+80*r}" y="${b+8}" text-anchor="middle" fill="#fff" font-weight="600" font-size="25">${label}</text>`
}).join('')
const marks=Array.from(document.querySelectorAll('.shots button'))
let was=-1,raf=null,diagram=false,pending=null
function update(f){
  f=Math.max(1,Math.min(288,f))
  const ix=chapters.findLastIndex(a=>f>=a[0])
  slider.value=f
  slider.style.setProperty('--percent',(f-1)/287*100+'%')
  slider.setAttribute('aria-valuetext','Frame '+f+' of 288')
  $('#time').textContent=tstr((f-1)/24)
  if(was!==ix || diagram) {
    marks.forEach((b,i)=>b.setAttribute('aria-current',i===ix))
    $('#caption').textContent=chapters[ix][3]
    $('#tag').textContent=diagram?'Parts map':'View 0'+(ix+1)
    was=ix
  }
}
function paint(){if(diagram||v.paused)return
  if(pending!==null){raf=requestAnimationFrame(paint);return}
  update(Math.floor(v.currentTime*24+.001)+1)
  if(!v.paused)raf=requestAnimationFrame(paint)
}
function showMap(on){
  diagram=on
  $('#exploded').hidden=!on
  $('#map').textContent=on?'Hide parts':'Show parts'
  $('#map').setAttribute('aria-pressed',on)
  was=-1
  if(on)seek(146,true)
  else update(Math.floor(v.currentTime*24)+1)
}
function seek(f,keep=false){
  document.querySelector('#big').hidden=true
  v.pause()
  if(!keep && diagram)showMap(false)
  if(v.readyState>0) v.currentTime=(f-.7)/24
  else pending=f
  update(f)
}
function paused(){
  cancelAnimationFrame(raf)
  $('#play').setAttribute('aria-label',v.paused?'Play':'Pause')
  $('#play path').setAttribute('d',v.paused?'M6 3 21 12 6 21Z':'M5 4h5v16H5ZM14 4h5v16h-5Z')
}
async function toggle(){
  if(diagram)showMap(false)
  if(!v.paused){v.pause();return}
  if(v.ended)v.currentTime=0
  try {await v.play();$('#big').hidden=true} catch (err){if(err.name!=='AbortError'&&!diagram)$('#big').hidden=false}
}
v.onloadedmetadata=()=>{
  if(pending!==null){
    const f=pending
    pending=null
    v.currentTime=(f-.7)/24
    update(f)
  }
}
v.onplay=()=>{paused();paint()}
v.onpause=paused
v.onended=()=>{paused();$('#time').textContent='00:12';$('#big').hidden=false}
v.onerror=()=>{$('#problem').hidden=false;$('#big').hidden=true}
v.onseeked=()=>{if(!diagram&&v.paused)update(Math.floor(v.currentTime*24)+1)}
for(const key of ['#play','#big','#film']) $(key).onclick=toggle
$('#map').onclick=()=>showMap(!diagram)
slider.oninput=()=>{seek(+slider.value);$('#big').hidden=true}
marks.forEach((el,i)=>el.onclick=()=>{seek(chapters[i][1]);$('#big').hidden=true})
$('#speed').onclick=()=>{
  const rates=[1,.5,.25]
  v.playbackRate=rates[(rates.indexOf(v.playbackRate)+1)%rates.length]
  $('#speed').textContent=v.playbackRate+'×'
}
$('#expand').onclick=async()=>{
  if(document.fullscreenElement) await document.exitFullscreen()
  else if(stage.requestFullscreen) await stage.requestFullscreen()
  else if(v.webkitEnterFullscreen) v.webkitEnterFullscreen()
}
if(!stage.requestFullscreen&&!v.webkitEnterFullscreen)$('#expand').hidden=true
document.addEventListener('keydown',e=>{
  if(e.altKey||e.metaKey||e.ctrlKey||e.target.matches('button,input,a'))return
  if(e.key===' '){e.preventDefault();toggle()}
  if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();seek(Math.max(1,Math.min(+slider.value+(e.key==='ArrowRight'?1:-1),288)))}
})
update(1)

// Pages supports byte ranges. The MP4 has a front-loaded index so it can start
// playing before the rest of the file arrives. A basic local server may ignore
// range requests, so keep a seekable blob there.
async function prepare(){
  const url=v.dataset.src
  if(location.hash==='#parts')showMap(true)
  const streaming=location.protocol==='https:'&&location.hostname.endsWith('.github.io')
  if(streaming||location.protocol==='file:'){
    v.src=url
  }else{
    try{
      const res=await fetch(url)
      if(!res.ok)throw Error('Video unavailable')
      v.src=URL.createObjectURL(await res.blob())
    }catch{v.src=url}
  }
  v.load()
  if(!diagram&&pending===null){
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)$('#big').hidden=false
    else toggle()
  }
}
prepare()
