import unreal as u,traceback,os,time
from pathlib import Path
D=Path(__file__).resolve().parent.as_posix()+'/'
A=u.get_editor_subsystem(u.EditorActorSubsystem)
L=u.get_editor_subsystem(u.LevelEditorSubsystem)
U=u.get_editor_subsystem(u.UnrealEditorSubsystem)
E=u.EditorAssetLibrary
M=u.MaterialEditingLibrary
P='/Game/AnyWaterStudy/'
V=u.Vector
def cmd(s):u.SystemLibrary.execute_console_command(U.get_editor_world(),s)
