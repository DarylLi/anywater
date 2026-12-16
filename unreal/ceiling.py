"""Material builder for the full 303-frame underwater cache. Shares the dive graph helpers."""
def build_ceiling():
 global P
 old=P
 P='/Game/AnyWaterUnder/'
 existing=[P+'M_Window',P+'M_WaterColumn']
 if '-RebuildUnderface' not in u.SystemLibrary.get_command_line() and all(E.does_asset_exist(name) for name in existing):
  P=old
  return [u.load_asset(name) for name in existing]
 atlas=folder.parent/'out/underface/fields'
 def field(suffix):
  name='Under'+suffix
  if not E.does_asset_exist(P+name):
   task=setp(u.AssetImportTask(),filename=str(atlas/(name+'.tga')),destination_path=P.rstrip('/'),automated=True,replace_existing=False,save=False)
   asset.import_asset_tasks([task])
   tex=u.load_asset(P+name)
   assert tex,name
   setp(tex,compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,srgb=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,never_stream=True,max_texture_size=8192)
   assert E.save_loaded_asset(tex,False)
  return node('TextureObject',texture=u.load_asset(P+name),sampler_type=u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
 made=[]
 for dome in (0,1):
  surface=material('M_WaterColumn' if dome else 'M_Window')
  src=(folder/'ceiling.hlsl').read_text(encoding='utf-8-sig').replace('#if !DOME','#if '+str(1-dome))
  uniform=dict(WP=node('WorldPosition',world_position_shader_offset=u.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS),Shot=node('ScalarParameter',parameter_name='Shot',default_value=64.),
    LongSea=field('Long'),Swell=field('Swell'),Chop=field('Detail'))
  if not dome:wire(custom(src.replace('#if VERTEX','#if 1'),uniform),'WORLD_POSITION_OFFSET')
  uniform.update(Cam=node('CameraPositionWS'),Flux=field('Flux'))
  if not dome:uniform.update(First=field('Slopes'),Last=field('Short'),Pano=field('Sky'))
  wire(custom(src.replace('#if VERTEX','#if 0'),uniform),'EMISSIVE_COLOR')
  finish()
  made.append(surface)
 P=old
 return made
