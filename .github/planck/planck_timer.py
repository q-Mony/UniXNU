"""Integrate the board timer hunks with the exact ArmCpu module used by Planck."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(raw, expected):
    require(sha256(raw).hexdigest() == expected, 'ArmCpu source or patch has changed')


def prepare(cpu, patch):
    src = cpu / 'ArmCpu.cpp'
    header = cpu / 'ArmCpuSleep.h'
    require(all(p.is_file() and not p.is_symlink() for p in (src, header, patch)), 'Missing regular files')
    base = src.read_bytes()
    check(base, '8cc7acb1cbdc20017647cd62c265d209cc0dfa1793c0b1c060fbd1acd6d12030')
    check(header.read_bytes(), 'b5194745e8414caccfc801e5e925f52fca4c712872696eeaecb49374139e3830')
    full = patch.read_bytes()
    check(full, '74a26f8d4fbf3b4a08a476c0c236db2cec3b34e114aae71413ff86d3c4939782')
    # The last two hunks independently alter quiesce and halt. Preserve their original behavior.
    timer = full.split(b'@@ -1234,6 +1254,10 @@', 1)[0]
    check(timer, 'e07e416b93a14af5ce05c487e362a5c818f1201a447a741ecd293516c889c190')
    require(timer.count(b'\n@@ ') == 8, 'Expected the eight Planck timer hunks')
    for flags in (['--check'], []):
        subprocess.run(['git', '-c', 'core.autocrlf=false', 'apply', '--whitespace=error', *flags, '-'],
                       input=timer, cwd=cpu, check=True, timeout=45)
    updated = src.read_bytes()
    check(updated, '9c3a931a540887c4d800843d2f03a4df2edc1478e0103c68512824852e88d964')
    boundary = b'void ArmCpu::quiesceCPU (void)'
    require(base.split(boundary, 1)[1] == updated.split(boundary, 1)[1], 'Unexpected power changes')
    require(b'armcpu-timer-intid' in updated and b'planck_draw_dot_at (48,' in updated,
            'Timer input or diagnostic call missing')
    print('Planck timer module verified', sha256(updated).hexdigest())


if __name__ == '__main__':
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
