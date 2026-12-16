"""Build an offline Three.js Drift opening on the existing Dive viewer."""
import json, re, sys, zipfile
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(root/'dive'))
from crests import surface_track

def source(name):
    return (root/name).read_text(encoding='utf-8-sig')

def glsl(body):
    # Translate the common arithmetic subset used by the UE material nodes.
    body=body.replace('aw.','').replace('[unroll]','')
    body=re.sub(r'\bfloat([234])\b',r'vec\1',body)
    body=re.sub(r'\bpatch\b','patchValue',body)
    body=re.sub(r'\bfrac\(','fract(',body).replace('lerp(','mix(').replace('atan2(','atan(')
    body=re.sub(r'(?<![\w.])(\d+)(?![\w.])',r'\1.',body)
    return re.sub(r'for\(int ([xy])=-1\.;\1<=1\.;',r'for(int \1=-1;\1<=1;',body)

def build():
    detail=source('unreal/detail.hlsl').split('struct AWDetail {')[1].split('};')[0]
    sea=source('unreal/sea.hlsl').split('float2 drift=')[1].split('#else')[0]
    sea=re.sub(r'float3 outside=.*?;', 'float3 outside=normalize(float3(-farNormal.z,farNormal.x,farNormal.y));',sea)
    sea=re.sub(r'float distanceFoam=.*?;', 'float distanceFoam=farFoam;',sea)
    # The Cycles caps have grain and a ragged trailing edge. Advect the
    # microstructure in rest coordinates so it stays attached when the face folds.
    sea=sea.replace("float caps=", """
float grains=aw.sampleSlope(st*32. + n1*.44).x-.5;
float pores=aw.sampleSlope(st.yx*72. + n2*.31).x-.5;
torn+=.23*grains+.16*pores;
float caps=""")
    sky=source('unreal/dawn.hlsl').split('float alt=')[1]
    track=surface_track(root)
    # Reuse the recorded replay's loader and displacement kernel, including
    # the UE-to-WebGL axes, the 6.8 cm near field and the 35 outer waves.
    sync=source('web/sync.js')
    loader=sync[sync.index('function bytes('):sync.index('U.displaced=')].replace("'out/sync/","'sync/")
    geometry=sync[sync.index('// World-aligned'):sync.index('terrain.material.vertexShader=vs')]
    opening=source('web/crests.js')
    for key,value in dict(TRACK=json.dumps(track),LOADER=loader,GRID=geometry,
                          DETAIL=glsl(detail),WATER=glsl('float2 drift='+sea),
                          SKY=glsl('float alt='+sky)).items():
        token='/*'+key+'*/'
        assert opening.count(token)==1
        opening=opening.replace(token,value)
    page=source('Dive.html')
    assert page.count('function oceanViewer(){')==1
    page=page.replace('function oceanViewer(){',opening+'\nfunction oceanViewer(){\nconst opening=driftOpening()')
    page=page.replace('Any Water — Dive','Any Water — Drift / Dive').replace('UNDER THE SURFACE','DRIFT / DIVE')
    page=page.replace('<script>/* LICENSE','<script src="sync/drops.js"></script>\n<script>/* LICENSE')
    page=page.replace('function expose(){','function expose(view=scene,lens=cam){').replace(
        'r.setRenderTarget(plate);r.render(scene,cam)','r.setRenderTarget(plate);r.render(view,lens)')
    page=page.replace('slider.oninput=()=>{t=+slider.value;pause(true);draw(t)}',
        'slider.oninput=()=>{t=+slider.value;pause(true);display(t)}')
    page=page.replace('if(!running)draw(t)','if(!running)display(t)')
    page=page.replace('Math.min(.08,(ms-last)*.001)','Math.max(0,Math.min(.08,(ms-last)*.001))')
    page=page.replace('function animate(ms){',source('web/crest_playback.js')+'\nasync function animate(ms){')
    page=page.replace('    draw(t)\n    if(t>=duration)','    await display(t)\n    if(t>=duration)')
    page=page.replace('if(capture){\n  r.setPixelRatio','if(capture){\n  window.crestFrame=opening.capture\n  r.setPixelRatio')
    assert 'window.crestFrame=' in page and 'await display(t)' in page
    (root/'out/Dive-Matched.html').write_text(page,encoding='utf-8',newline='\n')

def package():
    out=root/'out'
    files=['Dive-Matched.html','sync/drops.js',*(f'sync/{i}.js' for i in range(81))]
    archive=out/'Dive-Matched-Three.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
        for name in files:
            z.write(out/name,name)
        z.writestr('Readme.txt','Extract the entire folder. Open Dive-Matched.html in Chrome with WebGL 2 enabled. Keep the sync directory next to the HTML file. The packed wave field covers the opening. The underwater section runs live.')
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise IOError('Archive verification failed')
    print('Verified',archive)

if __name__=='__main__':
    build()
    if '--zip' in sys.argv:
        package()
