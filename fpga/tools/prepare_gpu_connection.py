"""Verify saved GPU artifacts and prepare control, pilot and benchmark commands.

Offline only. No serial/JTAG connection, flashing or ARM occurs here.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
import zipfile


def digest(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host-repo', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    output = args.output.resolve()
    if not output.is_relative_to(root / 'fpga' / 'build'):
        parser.error('output must be below fpga/build')
    archive = args.host_repo / 'artifacts/gpu-tx8-rx20-prep-2026-11-05'
    manifest = json.loads((archive / 'manifest.json').read_text(encoding='utf-8'))
    packed = (archive / 'gpu-firmware.zip').read_bytes()
    assert digest(packed) == manifest['zip_sha256'], 'ZIP hash mismatch'
    files = {}
    with zipfile.ZipFile(archive / 'gpu-firmware.zip') as bundle:
        for name, expected in manifest['files'].items():
            data = bundle.read(name)
            assert digest(data) == expected['sha256'], f'hash mismatch: {name}'
            assert len(data) == expected['bytes'], f'size mismatch: {name}'
            files[name] = data
    image = gzip.decompress((root / 'fpga/validation/filtered-batch-cdc-qualified-2026-11-04/filtered_reply.fs.gz').read_bytes())
    assert digest(image) == '85bac22420a81bbaaef26a2edff81a3deb0e2bb114a97f106c1deede8062d717'
    output.mkdir(parents=True, exist_ok=True)
    for name, data in {**files, 'gfx-e368.fs': image}.items():
        target = output / name
        if target.exists() and target.read_bytes() != data:
            raise ValueError(f'existing artifact differs: {target}')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    elf = manifest['files']['tab5_gpu_lab.elf']['sha256']
    common = [sys.executable, str(args.host_repo / 'tools/compare_dock_demo.py'),
              '--port', '{PORT}', '--expected-elf-sha', elf,
              '--half-ns', '25', '--setup-ns', '25', '--guard-ns', '2000',
              '--rx-mode', 'continuous', '--dma-rx-hz', '20000000',
              '--dma-scope', 'bulk', '--readout', 'tile',
              '--stream-profile', 'scaled_1024x4', '--tx-mode', 'persistent_dma']
    commands = {
        'control': common + ['--rx-sample-edge', 'negative', '--tx-hz', '5000000',
                    '--tx-phase', 'positive', '--tx-scope', 'batch', '--tx-route', 'fixed',
                    '--scenes', '3', '--loads', '2', '--frames', '17', '--repeats', '1',
                    '--output', str(output / 'control.json')],
        'pilot': common + ['--rx-sample-edge', 'positive', '--tx-hz', '8000000',
                  '--tx-phase', 'negative', '--tx-scope', 'all', '--tx-route', 'restore',
                  '--scenes', '3', '--loads', '2', '--frames', '17', '--repeats', '1',
                  '--output', str(output / 'pilot.json')],
        'benchmark': [sys.executable, str(args.host_repo / 'tools/prepare_gpu_8_20_bench.py'),
                      '--port', '{PORT}', '--elf-sha', elf, '--output', str(output / 'benchmark.json'), '--execute'],
    }
    plan = dict(hardware_access=False, target_serial='30:ED:A0:E2:FE:C0',
                excluded_serial='E8:F6:0A:E3:21:CF', gpu_elf_sha256=elf,
                fpga_usercode='0000E368', fpga_sha256=digest(image),
                flash_workdir=str(output), flash_args='@flash_args',
                commands=commands,
                sequence=['Identify serial/COM and JTAG; record current firmware and FPGA.',
                          'Release bus before SRAM programming; restore E368 and flash verified GPU firmware.',
                          'Verify UserCode/Status and info ELF/disarmed.',
                          'Run control, then pilot; stop and preserve raw failure at first error.',
                          'Only after pilot PASS run benchmark (54 pixel comparisons).',
                          'Verify stop/disarm/rearm, live display and final DISARM.'],
                limits=['TX8/RX20 is not hardware-qualified yet.',
                        'Control and candidate differ in phase/scope/route as well as TX frequency; not a single-variable speed comparison.',
                        'MEM A0A9/D7F5 cannot run GFX commands.'])
    (output / 'connection-plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(status='OFFLINE_READY', output=str(output), verified_files=len(files)+1)))


if __name__ == '__main__':
    main()
