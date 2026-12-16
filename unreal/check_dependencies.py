"""Audit generated packages in the open UE project, including indirect game references."""
from pathlib import Path

exec((Path(__file__).resolve().parent / 'control.py').read_text(encoding='utf-8-sig'))

registry = u.AssetRegistryHelpers.get_asset_registry()
options = u.AssetRegistryDependencyOptions(
    include_soft_package_references=True,
    include_hard_package_references=True,
    include_searchable_names=False,
    include_soft_management_references=False,
    include_hard_management_references=False,
)
pending = [str(asset.package_name) for asset in registry.get_assets_by_path(P.rstrip('/'), recursive=True)]
if not any(package in pending for package in (P+'L_AnyWater', P+'L_Drift')):
    raise RuntimeError('Build and save a water map before checking dependencies.')

seen = set()
unexpected = set()
while pending:
    package = pending.pop()
    if package in seen:
        continue
    seen.add(package)
    dependencies = {str(item) for item in registry.get_dependencies(package, options) or []}
    if package in (P+'L_AnyWater', P+'L_Drift') and P+'SM_AW_Grid' not in dependencies:
        raise RuntimeError(f'No saved grid reference in {package}. Save the map and retry.')
    for dependency in dependencies:
        if dependency.startswith(P):
            pending.append(dependency)
        elif not dependency.startswith(('/Engine/', '/Script/')):
            unexpected.add((package, dependency))

if unexpected:
    raise RuntimeError(f'Unexpected external dependencies: {sorted(unexpected)}')
print(f'AW_CHECK_OK {len(seen)} generated packages. External references limited to Engine and Script.')
