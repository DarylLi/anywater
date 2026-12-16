from pathlib import Path
folder=Path(__file__).resolve().parent
exec((folder/'control.py').read_text(encoding='utf-8-sig'))
import random,math
asset=u.AssetToolsHelpers.get_asset_tools()
def setp(o,**props):
 for k,v in props.items():o.set_editor_property(k,v)
 return o
def material(name,alpha=False):
 global mat,row
 row=-750
 mat=u.load_asset(P+name) if E.does_asset_exist(P+name) else asset.create_asset(name,P.rstrip('/'),u.Material,u.MaterialFactoryNew())
 M.delete_all_material_expressions(mat)
 setp(mat,two_sided=True,shading_model=u.MaterialShadingModel.MSM_UNLIT)
 if alpha:setp(mat,blend_mode=u.BlendMode.BLEND_TRANSLUCENT)
 M.set_material_usage(mat,u.MaterialUsage.MATUSAGE_INSTANCED_STATIC_MESHES)
 return mat
def node(kind,x=-1050,**props):
 global row
 row+=180
 return setp(M.create_material_expression(mat,getattr(u,'MaterialExpression'+kind),x,row),**props)
def custom(code,inputs,output=3,x=-480,mist=False):
 c=node('Custom',x,code=code,output_type=getattr(u.CustomMaterialOutputType,'CMOT_FLOAT'+str(output)),inputs=[setp(u.CustomInput(),input_name=k) for k in inputs])
 if mist:setp(c,additional_outputs=[setp(u.CustomOutput(),output_name='Mist',output_type=u.CustomMaterialOutputType.CMOT_FLOAT3)])
 for k,v in inputs.items():assert M.connect_material_expressions(v,'',c,k),k
 return c
def wire(c,k):assert M.connect_material_property(c,'',getattr(u.MaterialProperty,'MP_'+k))
def finish():
 M.layout_material_expressions(mat)
 M.recompile_material(mat)
 assert E.save_loaded_asset(mat,False)
def texture(path,normal=False):
 return node('TextureObject',texture=u.load_asset('/Game/EasyWaterscape/System/Textures/'+path),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL if normal else u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
def common():
 inputs=dict(WP=node('WorldPosition',world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),Cam=node('CameraPositionWS'),T=node('Time'))
 for key,value in params.items():inputs[key]=node('ScalarParameter',parameter_name=key,default_value=value)
 inputs['Field']=node('TextureObject',texture=u.load_asset(P+'Field0'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
 inputs['FieldB']=node('TextureObject',texture=u.load_asset(P+'Field1'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
 return inputs
params=dict(BakedSea=1.,Swell=1.,Chop=1.,Pinch=1.26,Rate=1.,PhaseSeconds=0.)
rng=random.Random(77)
waves=[]
for i in range(35):
 length=61*.798**i if i<8 else 12*.909**(i-8)
 theta=math.radians(145+rng.uniform(-1,1)*(34 if i<8 else 63))
 waves.append('float4(%.7f,%.7f,%.7f,%.7f)'%(math.cos(theta),math.sin(theta),math.tau/length,(.108-.006*i if i<8 else .061-.0009*(i-8))))
sea=open(D+'sea.hlsl',encoding='utf-8-sig').read().replace('$WAVES',',\n'.join(waves)).replace('$COUNT',str(len(waves)))
def code(mode):return sea.replace('#ifdef SPINDRIFT','#if '+str(int(mode=='spray'))).replace('#ifdef SURFACE','#if '+str(int(mode=='surface')))
water=material('M_CrossingSea')
inputs=common()
wire(custom(code('wpo'),inputs),'WORLD_POSITION_OFFSET')
for key,value in dict(FoamBias=.015,Detail=.196,Cyan=1.,Amber=1.).items():inputs[key]=node('ScalarParameter',parameter_name=key,default_value=value)
inputs['SlopeMap']=node('TextureObject',texture=u.load_asset(P+'Normal0'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
inputs['SlopeB']=node('TextureObject',texture=u.load_asset(P+'Normal1'),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
inputs.update(Ripples=texture('Swells/T_SwellWaves_N_02',True),Lace=texture('T_FoamTile_01'))
wire(custom(code('surface'),inputs),'EMISSIVE_COLOR')
finish()
spray=material('M_CrossingSpray',True)
setp(spray,max_world_position_offset_displacement=6000.)
uv=node('TextureCoordinate')
vin=dict(WP=node('WorldPosition',world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),Cam=node('CameraPositionWS'),T=node('Time'),UV=uv)
for key,n in dict(HighMap='BirthHi',LowMap='BirthLo',VelMap='Launch').items():
 tex=u.load_asset(P+n);assert tex
 vin[key]=node('TextureObject',texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
for key,x in dict(PhaseSeconds=0.,Rate=1.,ViewScale=.95,Radius=1.20,Shutter=.00028).items():
 vin[key]=node('ScalarParameter',parameter_name=key,default_value=x)
vs=custom(open(D+'droplets.hlsl',encoding='utf-8-sig').read(),vin,mist=True)
wire(vs,'WORLD_POSITION_OFFSET')
vi=node('VertexInterpolator',-350)
assert M.connect_material_expressions(vs,'Mist',vi,'')
wire(custom("""float2 q=2*UV-1;
return saturate(Data.x*Density*(1-smoothstep(.32,1,dot(q,q))));""",dict(UV=uv,Data=vi,Density=node('ScalarParameter',parameter_name='Density',default_value=1.08)),1),'OPACITY')
wire(custom("return lerp(float3(.135,.28,.38),float3(.40,.68,.94),Data.y);",dict(Data=vi)),'EMISSIVE_COLOR')
finish()
print('SQ_DROPLETS')
sky=material('M_CrossingDawn')
wire(custom(open(D+'dawn.hlsl',encoding='utf-8-sig').read(),dict(ViewDir=node('CameraVectorWS'),T=node('Time'),PhaseSeconds=node('ScalarParameter',parameter_name='PhaseSeconds',default_value=0.),Rate=node('ScalarParameter',parameter_name='Rate',default_value=1.),NoiseMap=texture('T_SeaCurrent_Noises_01'))),'EMISSIVE_COLOR')
finish()

if not E.does_asset_exist(P+'L_Drift'):exec((folder/'map.py').read_text(encoding='utf-8-sig'))
