import unreal as u,traceback,os,time
from pathlib import Path
D=Path(__file__).resolve().parent.as_posix()+'/'
A=u.get_editor_subsystem(u.EditorActorSubsystem)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
U=u.get_editor_subsystem(u.UnrealEditorSubsystem)
E=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
P='/Game/AnyWaterCore/'
V=u.Vector
def cmd(s):u.SystemLibrary.execute_console_command(U.get_editor_world(),s)

def shader(name):
    root = Path(D)
    body = (root/name).read_text(encoding='utf-8-sig')
    detail = (root/'detail.hlsl').read_text(encoding='utf-8-sig')
    return body.replace('$DETAIL', detail)

def water_grid():
    # Each 1 m tile becomes 18 m in the map. Adjacent instances share
    # boundary positions so displacement stays continuous across the seams.
    path = P + 'SM_AW_Grid'
    if E.does_asset_exist(path):
        return path
    grid = u.DynamicMesh()
    u.GeometryScript_Primitives.append_rectangle_xy(
        grid, u.GeometryScriptPrimitiveOptions(), u.Transform(), 100., 100., 257, 257)
    print('AW_GRID', grid.get_triangle_count())
    mesh, outcome = u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(
        grid, path, u.GeometryScriptCreateNewStaticMeshAssetOptions())
    if not mesh or not E.save_loaded_asset(mesh, False):
        raise RuntimeError(f'Could not save {path} ({outcome})')
    print('AW_BOUNDS', mesh.get_bounding_box())
    return path
