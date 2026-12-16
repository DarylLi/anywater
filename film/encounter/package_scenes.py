"""Package only the dependencies of the finished shot, keeping local editor state out."""
from pathlib import Path
import argparse
import hashlib
import shutil
import subprocess
import zipfile

here = Path(__file__).resolve().parent
repo = here.parents[1]
out = repo / 'out'
base = out / 'kit'
stage = base / 'stage'


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dst)


def blender(folder, exe):
    ocean = out / 'underface'
    fields = folder / 'fields'
    for name in ['Ocean.mdd', 'lattice.png', 'Sky.hdr']:
        copy(ocean / 'fields' / name, fields / name)
    for i in range(81, 384):
        for prefix in ['Band0_', 'Band1_', 'Band2_', 'Band3_', 'Flux']:
            name = f'{prefix}{i:04d}.png'
            copy(ocean / 'fields' / name, fields / name)
        name = f'field{i:04d}.png'
        copy(out / 'orca-pod/frames' / name, fields / name)
    subprocess.run([exe, '--background', '--factory-startup', '--disable-autoexec',
                    str(ocean / 'AnyWater-Underside.blend'), '--python-exit-code', '1',
                    '-P', str(here / 'portable_blender.py'), '--', str(folder / 'AnyWater.blend')], check=True)
    return 'Open AnyWater.blend in Blender 5.2. Keep fields/ beside it. Render frame 146 or 256 with F12.'


def unreal(folder):
    native = out / 'NativeQA'
    copy(native / 'NativeQA.uproject', folder / 'AnyWater.uproject')
    config = folder / 'Config/DefaultEngine.ini'
    config.parent.mkdir(exist_ok=True)
    config.write_text("""[/Script/EngineSettings.GameMapsSettings]
EditorStartupMap=/Game/AnyWaterUnder/L_Under.L_Under

[ConsoleVariables]
GeometryCache.PrefetchSeconds=13
GeometryCache.LookaheadSeconds=27
GeometryCache.TrailingSeconds=13
""", encoding='utf8')
    for group, items in {
        'AnyWaterCore': ['SM_AW_Grid'],
        'AnyWaterPod': ['M_Pod', 'Pod', 'PodFlux', 'PodSkin'],
        'AnyWaterUnder': ['L_Under', 'LS_Under', 'M_WaterColumn', 'M_Window', 'UnderDetail',
                          'UnderFlux', 'UnderLong', 'UnderShort', 'UnderSky', 'UnderSlopes', 'UnderSwell']
    }.items():
        for item in items:
            path = Path('Content') / group / (item + ('.umap' if item == 'L_Under' else '.uasset'))
            copy(native / path, folder / path)
    return ('Open AnyWater.uproject in UE 5.8. Open AnyWaterUnder/L_Under then LS_Under.\n'
            'Lock the viewport to Camera Cuts and scrub frames 81 to 383. Preview with ShowFlag.Tonemapper 0.')


def web(folder):
    copy(out / 'Orca-Pod.html', folder / 'index.html')
    # The surface prefetch loop looks up to four frames past the waterline.
    for name in ['drops.js', *(f'{i}.js' for i in range(85))]:
        copy(out / 'sync' / name, folder / 'sync' / name)
    return 'Open index.html in desktop Chrome with WebGL 2. Keep sync/ beside it. Drag the timeline to scrub.'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('target', choices=['Blender', 'Unreal', 'ThreeJS'])
    parser.add_argument('--blender', default='blender')
    args = parser.parse_args()
    name = 'AnyWater-' + args.target
    folder = stage / name
    folder.mkdir(parents=True, exist_ok=False)
    if args.target == 'Blender':
        start = blender(folder, args.blender)
    elif args.target == 'Unreal':
        start = unreal(folder)
    else:
        start = web(folder)
    copy(here / 'orca.glb', folder / 'model/orca.glb')
    copy(repo / 'NOTICES.md', folder / 'NOTICES.md')
    copy(here / 'Three.LICENSE', folder / 'Three.LICENSE')
    (folder / 'START.txt').write_text(start + '\n\n' +
        'The source model in model/orca.glb is the original mesh. The animation lives in the scene.\n'
        'Killer whale by Innerscene (CC0) https://www.innerscene.com/tools/library/3d-parts/killer-whale-orca-d98788fe\n'
        'Source, setup, audio credits and limitations https://github.com/apekshik/anywater/tree/main/film/encounter\n',
        encoding='utf8')
    archive = base / (name + '.zip')
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED, compresslevel=1) as pack:
        for f in sorted(folder.rglob('*')):
            if f.is_file():
                pack.write(f, f.relative_to(stage))
    with zipfile.ZipFile(archive) as pack:
        pack.extractall(base / 'verify')
    with archive.open('rb') as f:
        print(hashlib.file_digest(f, 'sha256').hexdigest(), archive.name, archive.stat().st_size)
