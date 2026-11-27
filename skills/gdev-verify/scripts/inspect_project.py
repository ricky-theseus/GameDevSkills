"""复制到独立目录运行 Godot；不是运行不可信工程的安全沙箱。"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from contract_schema import SCHEMA, validate
from check_project import validate_contract

IGNORED = {'.godot', '.git', '__pycache__', '.work'}


class EngineVersionMismatch(Exception):
    """版本前提不满足时停止导入和实例化，不混入其他静态检查。"""


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def no_links(path):
    for item in [path, *path.parents]:
        if item.is_symlink() or (item.exists() and getattr(item.lstat(), 'st_file_attributes', 0) & 0x400):
            raise ValueError(f'拒绝链接或 junction: {item}')


def snapshot(root):
    result = {}
    def walk(folder):
        for item in sorted(folder.iterdir()):
            no_links(item)
            if item.name in IGNORED:
                continue
            if not item.resolve().is_relative_to(root):
                raise ValueError(f'路径越界: {item}')
            if item.is_dir():
                walk(item)
            elif item.is_file():
                result[item.relative_to(root).as_posix()] = sha(item)
            else:
                raise ValueError(f'不支持的文件: {item}')
    walk(root)
    return result


def validate_runtime(runtime):
    validate(runtime, SCHEMA['properties']['runtime'], 'runtime')
    perf = runtime.get('performance')
    if perf is not None:
        if not isinstance(perf, dict):
            raise ValueError('performance 必须是对象')
        for key, default, limit in [('frames', 120, 10000), ('warmup_frames', 30, 10000)]:
            value = perf.get(key, default)
            if type(value) is not int or value < (1 if key == 'frames' else 0) or value > limit:
                raise ValueError(f'{key} 超出运行探针支持范围')
        for key in ('max_frame_p95_ms', 'max_memory_mb'):
            if key in perf and (type(perf[key]) not in (int, float) or not 0 < perf[key] < float('inf')):
                raise ValueError(f'{key} 必须为有限正数')


def inspect(args):
    created = False
    report = {'results': [], 'not_checked': [], 'manual': ['target-device', 'visual-pixel-sampling',
               'physical-input-and-accessibility', 'platform-certification'], 'commands': []}
    report['tool'] = {'name': 'gdev-runtime', 'version': '0.2', 'wrapper_sha256': sha(Path(__file__)),
                      'probe_sha256': sha(Path(__file__).with_name('inspect_runtime.gd'))}
    def result(rule, target, status, evidence):
        report['results'].append(dict(rule=rule, target=str(target), applicability='required', status=status, evidence=evidence))
    try:
        raw_project, raw_output = Path(args.project).absolute(), Path(args.output).absolute()
        no_links(raw_project)
        no_links(raw_output)
        project, output = raw_project.resolve(), raw_output.resolve()
        if output.is_relative_to(project) or project.is_relative_to(output):
            raise ValueError('output 必须位于工程外且不能包含工程')
        if output.exists() and any(output.iterdir()):
            raise ValueError('output 必须为全新或空目录，避免复用旧证据')
        if not (project / 'project.godot').is_file():
            raise ValueError('缺少 project.godot')
        if sys.platform not in ('win32', 'linux'):
            raise ValueError('当前只在 Windows/Linux 支持不修改 HOME 的用户目录隔离；此平台未执行')
        before = snapshot(project)
        if any(Path(rel).name.startswith('_gdev_') for rel in before):
            raise ValueError('工程占用 _gdev_ 探针保留名称')
        contract_path = Path(args.contract).resolve() if args.contract else project / 'game-dev-contract.json'
        no_links(contract_path)
        contract = json.loads(contract_path.read_text(encoding='utf-8-sig')) if contract_path.is_file() else {}
        if not isinstance(contract, dict):
            raise ValueError('契约必须是 JSON 对象')
        if contract_path.is_file():
            validate_contract(contract)
        else:
            report['not_checked'].append('contract-schema: no contract file')
        runtime = contract.get('runtime', {})
        validate_runtime(runtime)
        output.mkdir(parents=True, exist_ok=True)
        created = True
        copied = output / 'project'
        copied.mkdir()
        for rel in before:
            dest = copied / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(project / rel, dest)
        # 强制复制品使用普通 user://，防止自定义目录名通过 .. 逃出隔离根。
        overrides = copied / 'override.cfg'
        existing = overrides.read_text(encoding='utf-8-sig') if overrides.is_file() else ''
        overrides.write_text(existing + '\n[application]\nconfig/use_custom_user_dir=false\nconfig/custom_user_dir_name="gdev-inspect"\n', encoding='utf-8')
        report['source_sha256'] = before
        report['contract_sha256'] = sha(contract_path) if contract_path.is_file() else None
        env = os.environ.copy()
        # 各平台的 user://、缓存和临时目录均指向输出根，保留 HOME 原值。
        for key in ('APPDATA', 'LOCALAPPDATA', 'XDG_DATA_HOME', 'XDG_CONFIG_HOME', 'XDG_CACHE_HOME', 'TMPDIR', 'TMP', 'TEMP'):
            target = output / 'user' / key
            target.mkdir(parents=True, exist_ok=True)
            env[key] = str(target)
        godot = Path(shutil.which(args.godot) or args.godot).resolve()
        if not godot.is_file():
            raise ValueError('找不到 Godot 可执行程序')
        def run(name, command):
            report['commands'].append(command)
            log = output / (name + '.log')
            try:
                proc = subprocess.run(command, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=90)
                log.write_text(proc.stdout + proc.stderr, encoding='utf-8')
            except subprocess.TimeoutExpired as error:
                log.write_bytes((error.stdout or b'') + (error.stderr or b''))
                raise ValueError(f'{name} 超时，见 {log}') from error
            return proc, log
        version, _ = run('version', [str(godot), '--version'])
        if version.returncode != 0 or not version.stdout.strip():
            raise ValueError('Godot --version 失败，见 version.log')
        report['engine'] = {'version': version.stdout.strip(), 'sha256': sha(godot), 'path': str(godot)}
        wanted = contract.get('engine_version')
        if wanted:
            actual = report['engine']['version']
            # 与 check_project 的版本规则相同：允许官方构建后缀，不接受其他补丁版本。
            matches = actual == wanted or actual.startswith(wanted + '.')
            result('engine-version', 'engine_version', 'pass' if matches else 'fail', {'expected': wanted, 'actual': actual})
            if not matches:
                raise EngineVersionMismatch()
        else:
            report['not_checked'].append('engine-version: no version constraint declared')
        probe = Path(__file__).with_name('inspect_runtime.gd')
        shutil.copyfile(probe, copied / '_gdev_inspect_runtime.gd')
        (copied / '_gdev_runtime.json').write_text(json.dumps(runtime, ensure_ascii=False), encoding='utf-8')
        imported, log = run('import', [str(godot), '--headless', '--path', str(copied), '--log-file', str(output / 'import.engine.log'), '--editor', '--import'])
        def engine_errors(log):
            content = log.read_text(encoding='utf-8')
            return any(marker in content for marker in ('SCRIPT ERROR:', 'ERROR:'))
        imported_ok = imported.returncode == 0 and not engine_errors(log)
        result('runtime-import', 'res://', 'pass' if imported_ok else 'fail', str(log))
        if imported_ok:
            command = [str(godot)] + ([] if args.render else ['--headless']) + ['--path', str(copied), '--log-file', str(output / 'runtime.engine.log'), '--script', 'res://_gdev_inspect_runtime.gd', '--', str(output / 'probe.json')]
            proc, log = run('runtime', command)
            probe_file = output / 'probe.json'
            if probe_file.is_file():
                data = json.loads(probe_file.read_text(encoding='utf-8'))
                report['results'].extend(data['results'])
                report['not_checked'].extend(data['not_checked'])
                user_data = Path(data.get('user_data_dir', '')).resolve()
                result('runtime-user-isolation', user_data, 'pass' if user_data.is_relative_to(output / 'user') else 'fail', '引擎报告实际 user:// 路径')
            failed = proc.returncode != 0 or not probe_file.is_file() or engine_errors(log)
            result('runtime-process', 'Godot', 'fail' if failed else 'pass', str(log))
        else:
            report['not_checked'].append('runtime-probe: import failed')
        result('source-unchanged', project, 'pass' if snapshot(project) == before else 'fail', 'sha256 before/after')
        report['mode'] = 'render' if args.render else 'headless-logic-only'
        if not args.render:
            report['not_checked'].append('GPU rendering/performance: headless logic timing only')
        code = int(any(r['status'] == 'fail' for r in report['results']))
    except EngineVersionMismatch:
        report['not_checked'].append('engine import/runtime: engine-version mismatch')
        code = 1
    except (ValueError, OSError, json.JSONDecodeError) as error:
        result('runtime-setup', args.project, 'fail', str(error))
        code = 2
    report['exit_code'] = code
    if created:
        (output / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    return code, report


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project', 'godot', 'output'):
        parser.add_argument('--' + name, required=True)
    parser.add_argument('--contract')
    parser.add_argument('--render', action='store_true')
    args = parser.parse_args()
    code, report = inspect(args)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    sys.exit(main())
