// Keep asynchronous seeks from painting an older frame over a later one.
let serial=0
async function display(sec){
 const token=++serial
 const i=Math.floor(sec*24)
 if(i>=81){draw(sec);return}
 const data=await opening.load(i)
 if(token!==serial)return
 opening.draw(i,data)
 U.uWet.value=-1
 U.uShot.value=sec
 expose(opening.view,opening.lens)
 info.textContent='Drift · above'
 slider.value=sec
}
