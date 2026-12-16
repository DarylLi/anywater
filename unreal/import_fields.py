import unreal as u,traceback
from pathlib import Path
D=Path(__file__).resolve().parent.as_posix()+'/'
exec(open(D+'control.py',encoding='utf-8-sig').read())
try:
 for n in ['BirthHi','BirthLo','Launch','Field0','Field1','Normal0','Normal1']:
  task=u.AssetImportTask()
  for k,v in dict(filename=str(Path(D).parent/'out/fields'/(n+'.tga')),destination_path=P.rstrip('/'),automated=True,replace_existing=True,save=False).items():task.set_editor_property(k,v)
  u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
  tex=u.load_asset(P+n)
  assert tex
  for k,v in dict(compression_settings=u.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP,srgb=False,mip_gen_settings=u.TextureMipGenSettings.TMGS_NO_MIPMAPS,never_stream=True,max_texture_size=8192).items():tex.set_editor_property(k,v)
  assert E.save_loaded_asset(tex,False)
  print('SQ_TEXTURE',n,tex.blueprint_get_size_x(),tex.blueprint_get_size_y())
except:traceback.print_exc()
