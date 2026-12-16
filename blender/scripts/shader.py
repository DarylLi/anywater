# All distances in metres. Node graphs work in Cycles with no Python on playback.
def node(kind,name=''):
    n=t.nodes.new(kind)
    if name:n.label=name
    return n
def setin(i,x):
    if isinstance(x,b.types.NodeSocket):t.links.new(x,i)
    else:i.default_value=x
def arrange(tree):
    lookup={n:[] for n in tree.nodes}
    for l in tree.links:lookup[l.from_node].append(l.to_node)
    seen={}
    def level(n):
        if n not in seen:seen[n]=max([level(o)+1 for o in lookup[n]] or [0])
        return seen[n]
    y={}
    for n in reversed(list(tree.nodes)):
        i=level(n);n.location=(-258*i,y.get(i,0))
        if n.type in ('MATH','VECT_MATH','SEPXYZ','COMBXYZ','VALUE'):n.hide=True;h=90
        elif n.type=='BSDF_PRINCIPLED':h=720
        elif n.type in ('TEX_VORONOI','TEX_NOISE','TEX_IMAGE'):h=480
        else:h=360
        y[i]=n.location.y-h
def math(op,x,y=0):
    n=node('ShaderNodeMath');n.operation=op;setin(n.inputs[0],x);setin(n.inputs[1],y);return n.outputs[0]
def mul(x,y):return math('MULTIPLY',x,y)
def add(x,y):return math('ADD',x,y)
def sub(x,y):return math('SUBTRACT',x,y)
def vec(op,x,y):
    n=node('ShaderNodeVectorMath');n.operation=op;setin(n.inputs[0],x);setin(n.inputs[1],y);return n.outputs[0]
def xyz(x,y,z):
    n=node('ShaderNodeCombineXYZ')
    for i,a in enumerate((x,y,z)):setin(n.inputs[i],a)
    return n.outputs[0]
def split(x):
    n=node('ShaderNodeSeparateXYZ');setin(n.inputs[0],x);return n.outputs
def fade(x,a,c,name=''):
    n=node('ShaderNodeMapRange',name);n.interpolation_type='SMOOTHSTEP'
    for i,v in enumerate((x,a,c)):setin(n.inputs[i],v)
    return n.outputs[0]
def mix(m,a,c,name=''):
    n=node('ShaderNodeMixRGB',name)
    for i,v in enumerate((m,a,c)):setin(n.inputs[i],v)
    return n.outputs[0]
def noise(p,scale,detail,rough=.56,name=''):
    n=node('ShaderNodeTexNoise',name)
    for k,v in [('Vector',p),('Scale',scale),('Detail',detail),('Roughness',rough)]:setin(n.inputs[k],v)
    return n
def animated(p,v):
    n=node('ShaderNodeVectorMath','Wind drift · m/s');n.operation='ADD';setin(n.inputs[0],p)
    for i,q in enumerate(v):n.inputs[1].driver_add('default_value',i).driver.expression='(frame-1)*'+str(q/24)
    return n.outputs[0]
def bump(height,distance,strength,normal):
    n=node('ShaderNodeBump')
    for k,v in [('Strength',strength),('Height',height),('Distance',distance),('Normal',normal)]:setin(n.inputs[k],v)
    return n.outputs[0]
def attr(name):
    n=node('ShaderNodeAttribute',name);n.attribute_name=name;return n.outputs
def clock(expr):
    n=node('ShaderNodeValue','24 fps • atlas');n.outputs[0].driver_add('default_value').driver.expression=expr;return n.outputs[0]
def atmosphere():
    global t
    w=b.data.worlds.new('Passing front');scene.world=w;w.use_nodes=True;t=w.node_tree;t.nodes.clear()
    direction=node('ShaderNodeTexCoord').outputs['Generated']
    p=vec('MULTIPLY',direction,(1.6,1.6,-6))
    x,y,z=split(vec('MULTIPLY',direction,(-1,-1,-1)))
    clouds=noise(animated(p,(.024,.003,0)),2.2,8,.59,'Scud').outputs[0]
    bank=add(z,mul(.24,sub(clouds,.5)))
    horizon=fade(bank,-.12,.075)
    high=fade(bank,.015,.23)
    opening=fade(add(mul(x,.96),mul(y,.27)),.32,.72)
    silver=mix(opening,(.25,.47,.73,1),(1,.54,.26,1))
    gap=fade(add(z,mul(.55,sub(clouds,.5))),.24,.008)
    sky=mix(gap,(.043,.098,.187,1),silver)
    sky=mix(fade(clouds,.34,.68),sky,mix(high,(.09,.17,.29,1),(.007,.02,.048,1)))
    sky=mix(horizon,(.064,.135,.204,1),sky)
    # Project layered moving cloud banks, lit over a narrow window in the weather.
    ray=node('ShaderNodeNewGeometry').outputs['Incoming']
    rx,ry,rz=split(ray)
    alt=math('ABSOLUTE',rz,0)
    bankp=vec('MULTIPLY',ray,(3.4,3.4,14.5))
    nimbus=noise(animated(bankp,(-.066,.012,.005)),1.6,7,.62,'Layered rain cloud').outputs[0]
    detail=noise(animated(bankp,(-.031,.0,.0)),4.85,5,.62,'Wind shear').outputs[0]
    variation=add(mul(.71,nimbus),mul(.29,detail))
    ash=mix(fade(variation,.30,.67),(.006,.018,.038,1),(.12,.222,.338,1))
    fineband=vec('MULTIPLY',ray,(4.,4.,57.))
    stratus=noise(animated(fineband,(-.043,.014,.0)),2.25,6,.6,'Low rain bands').outputs[0]
    align=math('ABSOLUTE',add(rx,mul(-.46,ry)),0)
    dy=sub(alt,.039)
    radius=add(mul(.88,mul(align,align)),mul(dy,dy))
    concentric=math('DIVIDE',.004,add(radius,.004))
    halo=math('DIVIDE',.044,add(add(mul(.72,mul(align,align)),mul(6.,mul(dy,dy))),.044))
    slit=fade(add(add(alt,mul(.23,sub(variation,.5))),mul(.115,sub(stratus,.5))),.101,.011)
    low=mix(mul(.62,slit),ash,(.149,.272,.390,1))
    rim=mul(halo,add(.165,mul(.83,slit)))
    lit=mix(rim,low,(1.03,.368,.133,1))
    sun=add(mul(mul(concentric,concentric),add(.035,mul(.305,slit))),mul(fade(radius,.000085,.000037),add(.41,mul(.59,slit))))
    upper=mix(math('MINIMUM',1,sun),lit,(14.,6.7,2.63,1))
    sky=mix(.905,sky,upper)
    bg=node('ShaderNodeBackground');setin(bg.inputs[0],sky);bg.inputs[1].default_value=1.38
    setin(node('ShaderNodeOutputWorld').inputs[0],bg.outputs[0]);arrange(t)
def surface():
    global t
    mat=b.data.materials.new('01   /   Crossing     •     open ocean');mat.use_nodes=True
    g=b.data.node_groups.new('Crossing   /   Sea surface','ShaderNodeTree')
    t=g
    for name,val,mx in [('Whitecaps',1.18,3.),('Foam threads',.55,1.),('Wake memory',1.,1.),('Wind ripples',.76,1.),('Crest light',1.,3.),('Sea haze',1.,1.5),('Distant foam',1.,2.),('Roughness',.152,.5)]:
        s=g.interface.new_socket(name=name,in_out='INPUT',socket_type='NodeSocketFloat')
        s.default_value=val;s.min_value=0;s.max_value=mx
    g.interface.new_socket(name='Surface',in_out='OUTPUT',socket_type='NodeSocketShader')
    ctrl=node('NodeGroupInput').outputs
    geo=node('ShaderNodeNewGeometry').outputs
    pos=geo['Position'];normal=geo['Normal'];z=split(pos)[2]
    rest=attr('drift')['Vector']
    length=node('ShaderNodeVectorMath','Rest coordinate exists');length.operation='LENGTH';setin(length.inputs[0],rest)
    fallback=math('LESS_THAN',length.outputs['Value'],.00001)
    rest=vec('ADD',rest,vec('MULTIPLY',pos,xyz(fallback,fallback,fallback)))
    x,y,_=split(rest)
    u=add(mul(sub(x,11),1/(448*.068)),.5+.5/448)
    v=add(mul(y,1/(448*.068)),70.5/448)
    edge=mul(fade(math('ABSOLUTE',sub(u,.5)),.49,.37),fade(math('ABSOLUTE',sub(v,.5)),.49,.38))
    col=clock('(min(max(floor(frame+0.5),1),480)-1)%24')
    row=clock('floor((min(max(floor(frame+0.5),1),480)-1)/24)')
    a=node('ShaderNodeTexImage','Decaying whitecaps · 480 frames')
    a.image=b.data.images.load(str(out/'Wake.png'));a.image.colorspace_settings.name='Non-Color';a.image.pack();a.extension='EXTEND'
    setin(a.inputs[0],xyz(mul(add(u,col),1/24),sub(1,mul(add(v,row),1/20)),0))
    scatter=fade(z,-.05,1.02,'Thin peaks')
    instant=mul(add(mul(attr('Swell')['Fac'],1.08),mul(attr('Wind')['Fac'],10.)),add(.19,mul(.91,scatter)))
    distance=node('ShaderNodeCameraData').outputs['View Distance']
    far=fade(distance,18.,47.,'Beyond the near field')
    instant=add(instant,attr('foam')['Fac'])
    # Resolve the breaking tips in the distance using crest compression on the live spectra.
    ridge=mul(fade(z,.24,1.29),fade(instant,.13,.58))
    instant=add(instant,mul(mul(far,ctrl['Distant foam']),mul(.175,ridge)))
    weight=mul(mul(edge,ctrl['Wake memory']),sub(1,fallback))
    cap=add(mul(instant,sub(1,weight)),mul(a.outputs[0],weight))
    # Rest coordinates carry foam with the displaced mesh. Break up the receding margin.
    p=animated(rest,(.065,.022,.06))
    eddy=noise(p,1.3,6,.62,'Turbulence')
    warped=vec('ADD',p,vec('MULTIPLY',eddy.outputs['Color'],(.32,.32,.18)))
    lace=noise(warped,8.5,5,.63,'Foam webs').outputs[0]
    cell=node('ShaderNodeTexVoronoi','Air pockets');cell.feature='DISTANCE_TO_EDGE';cell.voronoi_dimensions='2D'
    setin(cell.inputs[0],warped);setin(cell.inputs['Scale'],27.)
    holes=fade(cell.outputs[0],.022,.27)
    grain=noise(warped,54,3,.54,'Spume').outputs[0]
    erosion=add(mul(sub(lace,.5),1.32),mul(sub(eddy.outputs[0],.5),1.12))
    broken=add(erosion,add(mul(sub(grain,.48),.93),mul(holes,-.395)))
    cap=math('POWER',math('MAXIMUM',0,cap),.83)
    broken=mul(broken,fade(cap,.01,.16))
    mask=fade(add(mul(cap,ctrl['Whitecaps']),broken),.168,.755,'Breaking edge')
    # Thin downwind strings of aerated water left in the troughs.
    windmap=vec('MULTIPLY',warped,(.49,1.54,.6))
    veins=node('ShaderNodeTexVoronoi','Wind-stretched foam threads');veins.feature='DISTANCE_TO_EDGE';veins.voronoi_dimensions='2D'
    setin(veins.inputs[0],windmap);setin(veins.inputs['Scale'],1.68)
    threads=mul(fade(veins.outputs[0],.049,.005),fade(add(eddy.outputs[0],mul(lace,.79)),.865,1.095))
    mask=math('MAXIMUM',mask,mul(mul(threads,ctrl['Foam threads']),math('MINIMUM',1,ctrl['Whitecaps'])))
    # At grazing angles, retain glints through broken whitewater.
    distant_weight=mul(far,fade(distance,22.,66.))
    mask=mul(mask,sub(1,mul(distant_weight,add(.12,mul(.36,sub(1,fade(eddy.outputs[0],.35,.65)))))))
    water=node('ShaderNodeBsdfPrincipled','Salt water • Fresnel');q=water.inputs
    q['IOR'].default_value=1.333;q['Transmission Weight'].default_value=.37
    wind=animated(vec('MULTIPLY',rest,(1.6,.71,1)),(.84,.26,.12))
    ripple=noise(wind,4.4,4,.54,'Wind chop').outputs[0]
    fine=noise(animated(rest,(.33,-.18,.08)),34,3,.52,'Capillary ripples').outputs[0]
    n=bump(ripple,.068,ctrl['Wind ripples'],normal)
    n=bump(fine,.009,ctrl['Wind ripples'],n)
    setin(q['Normal'],n);setin(q['Roughness'],math('MAXIMUM',.04,sub(add(ctrl['Roughness'],mul(.038,sub(ripple,.5))),mul(.029,far))))
    setin(q['Base Color'],mix(scatter,(.001,.018,.035,1),(.008,.089,.119,1),'Deep water • aerated crest'))
    setin(q['Emission Color'],mix(scatter,(.0008,.004,.008,1),(.002,.044,.077,1)))
    setin(q['Emission Strength'],ctrl['Crest light'])
    foam=node('ShaderNodeBsdfPrincipled','Entrained air');q=foam.inputs
    q['Roughness'].default_value=.49
    q['Emission Color'].default_value=(.044,.085,.12,1);q['Emission Strength'].default_value=1.12
    froth=fade(add(mul(lace,.71),add(mul(.58,grain),mul(.45,cap))),.69,1.23)
    setin(q['Emission Color'],mix(froth,(.012,.034,.054,1),(.32,.493,.595,1),'Bubble density'))
    setin(q['Normal'],bump(grain,.014,.82,n))
    setin(q['Base Color'],mix(fade(add(lace,mul(.49,cap)),.47,1.01),(.18,.36,.42,1),(.79,.9,.98,1)))
    s=node('ShaderNodeMixShader','Sea • bubbles')
    for i,v in enumerate([mask,water.outputs[0],foam.outputs[0]]):setin(s.inputs[i],v)
    air=node('ShaderNodeEmission','Marine layer');bank=noise(animated(pos,(.7,.2,.43)),.055,5,.64,'Passing squalls').outputs[0]
    setin(air.inputs[0],mix(fade(bank,.29,.72),(.031,.071,.119,1),(.149,.256,.381,1)))
    mist=node('ShaderNodeMixShader')
    # Atmospheric veil with residual transmittance out to the furthest vertex.
    optical=mul(ctrl['Sea haze'],mul(math('MAXIMUM',0,sub(distance,10.)),add(.00485,mul(.0032,bank))))
    veil=math('MINIMUM', .76,sub(1,math('EXPONENT',mul(-1,optical))))
    for i,v in enumerate([veil,s.outputs[0],air.outputs[0]]):setin(mist.inputs[i],v)
    setin(node('NodeGroupOutput').inputs[0],mist.outputs[0]);arrange(t)
    t=mat.node_tree;t.nodes.clear()
    n=node('ShaderNodeGroup','CROSSING    /    Surface controls');n.node_tree=g;n.width=295;n.location=(-385,180)
    target=node('ShaderNodeOutputMaterial');target.location=(0,180);setin(target.inputs[0],n.outputs[0])
    mat.asset_mark()
    return mat
