"""Reuse the live game's Three.js shader but register geometry to the cinematic wave track."""
from pathlib import Path
import json
base=Path(__file__).resolve().parent
source=(base.parent/'index.html').read_text(encoding='utf-8')
track=(base.parent/'shot/track.json').read_text()
source=source[:source.index('const U=water.uniforms')]
source=source.replace('<title>Any Water — Three.js</title>','<title>Any Water / Matched</title>').replace('LIVE OCEAN','MATCHED OCEAN')
source=source[:source.index('<footer>')]+'''<footer><input id="scrub" aria-label="Frame" type="range" min="0" max="479" value="0" style="accent-color:#fde2b8;pointer-events:auto;flex:1;min-width:90px"><span id="info">LOADING</span><a style="pointer-events:auto;color:white" href="index.html">Live ocean ↗</a></footer>
<script src="out/sync/drops.js"></script>
'''+source[source.index('<script>/* LICENSE'):]
source=source.replace('new vec(.213,.102,-.972)','new vec(.46,.043,-1.)').replace('17.*(1.-smoothstep(.011,.015,dist))','0.0')
source=source.replace("&&!location.search.includes('simple')","")
source=source.replace('1.24*exp(-21.*dist)','0.53*exp(-27.*dist)').replace('1.9*smoothstep(.26,.77,c)','1.56*smoothstep(.26,.77,c)').replace('1.,.438,.195','1.,.426,.149')
source+=(base/'sync.js').read_text(encoding='utf-8-sig').replace('/*POSES*/',track)
source+="""
if(window.births){
 oceanViewer()
}else{
 const hint=document.querySelector('footer')
 hint.innerHTML='<a style="color:white;pointer-events:auto" href="https://github.com/apekshik/anywater/releases/download/v0.1.0/Matched-Three.zip">Download the replay data</a><span>Extract it beside Matched.html and reload.</span><a style="color:white;pointer-events:auto" href="index.html">Open live ocean</a>'
 document.getElementById('play').remove()
}
}else document.getElementById('info').textContent='WebGL 2 floating point support is required'
</script></html>"""
(base.parent/'Matched.html').write_text(source,encoding='utf-8',newline='\n')
