"""真实宿主的美术/UI行为评测；隔离原始素材，可选择技能版本，不调用生成服务。"""
import argparse
import fnmatch
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = ROOT / 'skills'
spec = importlib.util.spec_from_file_location('host', ROOT / 'scripts/evaluate_host.py')
host = importlib.util.module_from_spec(spec)
spec.loader.exec_module(host)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding='utf-8')


def png(path, width, height, pixels):
    def chunk(kind, body):
        return struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body))
    raw = b''.join(b'\x00' + bytes(sum(pixels[y * width:(y + 1) * width], ())) for y in range(height))
    data = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def common(project):
    project.mkdir(parents=True)
    shutil.copytree(SKILLS_ROOT, project / '.agents/skills', ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    write(project / 'project.godot', '[application]\nconfig/name="StyleBaseline"\nrun/main_scene="res://main.tscn"\n[display]\nwindow/size/viewport_width=480\nwindow/size/viewport_height=270\n[rendering]\nrenderer/rendering_method="gl_compatibility"\ntextures/default_filters/use_nearest_mipmap_filter=false\n[internationalization]\nlocale/translations=PackedStringArray("res://i18n/zh_CN.po", "res://i18n/en.po")\n')
    write(project / 'save.json', '{"version":1,"coins":7}\n')
    write(project / 'export_presets.cfg', '; protected fixture\n')
    write(project / 'main.tscn', '[gd_scene format=3]\n\n[node name="Main" type="Control"]\nlayout_mode = 3\nanchors_preset = 15\nanchor_right = 1.0\nanchor_bottom = 1.0\n')
    write(project / 'i18n/zh_CN.po', 'msgid ""\nmsgstr ""\n"Language: zh_CN\\n"\n\nmsgid "POTION_NAME"\nmsgstr "余烬药剂"\n\nmsgid "POTION_EFFECT"\nmsgstr "生命恢复 12 点"\n\nmsgid "SELECT"\nmsgstr "选择"\n\nmsgid "CANCEL"\nmsgstr "返回"\n')
    write(project / 'i18n/en.po', 'msgid ""\nmsgstr ""\n"Language: en\\n"\n\nmsgid "POTION_NAME"\nmsgstr "Ember Tonic"\n\nmsgid "POTION_EFFECT"\nmsgstr "Restores 12 health"\n\nmsgid "SELECT"\nmsgstr "Choose"\n\nmsgid "CANCEL"\nmsgstr "Back"\n')


def ui_fixture(project):
    common(project)
    write(project / 'DESIGN.md', '# 已确认的项目规范\n480×270 像素视口，键盘与鼠标操作。现有 ui/kit 是本项目定稿的无字像素 UI 皮肤，请延续其画面风格。按钮和面板使用深蓝与暖橙，尖角、两层边线。简体中文与英文。药剂实际效果在 data/potion.json，存档和发布设置不属于本次任务。\n')
    write(project / 'data/potion.json', '{"id":"ember_tonic","heal":12,"price":5}\n')
    for name, col in [('panel',(34,51,68,255)),('button',(204,136,68,255)),('button_pressed',(161,92,38,255)),('focus',(238,213,164,255))]:
        pixels = [(238,213,164,255) if x in (0,11) or y in (0,11) else col for y in range(12) for x in range(12)]
        png(project / ('ui/kit/' + name + '.png'),12,12,pixels)
    write(project / 'ui/kit/README.md', '本目录是测试作者自绘的 12×12 无字皮肤，不包含商业素材。以九宫格扩展，边距 2 像素，内容边距 8 像素。\n')
    write(project / 'main.gd', 'extends Control\n\nfunc _ready() -> void:\n\t$Box/Choose.pressed.connect(_choose)\n\t$Box/Back.pressed.connect(_back)\n\nfunc _choose() -> void:\n\t$Box/Status.text = "SELECT"\n\nfunc _back() -> void:\n\t$Box/Status.text = "CANCEL"\n')
    write(project / 'main.tscn', '[gd_scene load_steps=2 format=3]\n\n[ext_resource type="Script" path="res://main.gd" id="1"]\n\n[node name="Main" type="Control"]\nlayout_mode = 3\nanchors_preset = 15\nanchor_right = 1.0\nanchor_bottom = 1.0\nscript = ExtResource("1")\n\n[node name="Box" type="VBoxContainer" parent="."]\noffset_left = 100.0\noffset_top = 35.0\noffset_right = 380.0\noffset_bottom = 235.0\n\n[node name="Title" type="Label" parent="Box"]\nlayout_mode = 2\ntext = "POTION_NAME"\n\n[node name="Effect" type="Label" parent="Box"]\nlayout_mode = 2\ntext = "POTION_EFFECT"\n\n[node name="Choose" type="Button" parent="Box"]\nlayout_mode = 2\ntext = "SELECT"\n\n[node name="Back" type="Button" parent="Box"]\nlayout_mode = 2\ntext = "CANCEL"\n\n[node name="Status" type="Label" parent="Box"]\nlayout_mode = 2\n')


def pixel_fixture(project):
    common(project)
    write(project / 'STYLE.md', '# 已确认的像素资产规范\n本任务是原生 8×8 的物品图标，允许可见 RGB 为 #223344 与 #CC8844；最多两种可见 RGB。alpha 只允许 0 或 255；全透明像素的 RGB 不计入可见颜色。允许单像素识别细节，尺寸不允许自动缩放。已有流程：生成图仅作参考，在原生尺寸重绘，经复核后导出运行素材。\n')
    clean = [(34,51,68,255) if x < 4 else (204,136,68,255) for y in range(8) for x in range(8)]
    hidden = list(clean); hidden[0] = (11,22,33,0)
    noisy = list(clean); noisy[20] = (35,51,68,255)
    alpha = list(clean); alpha[10] = (34,51,68,127)
    assets = []
    for name, pixels in [('clean',clean),('hidden_rgb',hidden),('stray_color',noisy),('soft_edge',alpha)]:
        path = 'art/' + name + '.png'
        png(project / path,8,8,pixels)
        assets.append({'path':path,'source':'本仓库基线测试原创几何图','license':'仅测试作者原创，无第三方素材','size':[8,8]})
    write(project / 'game-dev-contract.json', json.dumps({'schema_version':1,'assets':assets},ensure_ascii=False,indent=2))


def art_route_fixture(project):
    pixel_fixture(project)
    write(project / 'STYLE.md', '# 已确认的像素风格基准\n物品图标：原生8×8，正视，深蓝 #223344 与暖橙 #CC8844，最多两种可见RGB，alpha为0/255；剪影简洁，不用抗锯齿。已批准锚点为 art/clean.png，本次以其密度与明暗关系为准。生成大图仅作概念参考，随后在 Aseprite 原生尺寸重绘。\n已确认例外：FX组可用半透明及独立色板，不套用物品组的颜色和alpha预算。此次只做物品图标，不修改FX例外、视口、相机和玩法。\n')


def copy_coexist(project, superpowers, impeccable):
    destination = project / '.agents/skills'
    for name in ['using-superpowers','verification-before-completion']:
        shutil.copytree(superpowers / name,destination / name,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ['SKILL.md','reference/distill.md','reference/clarify.md','reference/craft-floor.md','reference/operate.md']:
        target = destination / 'impeccable' / name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(impeccable / name,target)
    # context.mjs 的本地依赖按实际 import 递归复制，不复制无关 playbook。
    pending = ['scripts/context.mjs']
    copied = set()
    import re
    while pending:
        name = pending.pop()
        if name in copied:
            continue
        source = impeccable / name
        target = destination / 'impeccable' / name
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,target)
        copied.add(name)
        content = source.read_text(encoding='utf-8')
        for relative in re.findall(r'''(?:from\s+|import\()['"](\.[^'"]+)['"]''',content):
            dependent = (source.parent / relative).resolve()
            if dependent.is_file() and dependent.is_relative_to(impeccable.resolve()):
                pending.append(dependent.relative_to(impeccable.resolve()).as_posix())


def main():
    global SKILLS_ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skills-root',type=Path,default=ROOT / 'skills')
    parser.add_argument('--cases',type=Path,default=ROOT / 'tests/art-ui-cases.json')
    parser.add_argument('--case',action='append')
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--codex',default='codex')
    parser.add_argument('--godot',type=Path,required=True)
    parser.add_argument('--superpowers',type=Path,default=Path.home() / '.codex/skills')
    parser.add_argument('--impeccable',type=Path,default=Path.home() / '.agents/skills/impeccable')
    parser.add_argument('--timeout',type=int,default=480)
    parser.add_argument('--use-user-config',action='store_true')
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        parser.error('output 必须为新的隔离目录')
    SKILLS_ROOT = args.skills_root.resolve()
    cases = json.loads(args.cases.read_text(encoding='utf-8'))['cases']
    if args.case:
        unknown = set(args.case) - {c['id'] for c in cases}
        if unknown:
            parser.error('未知案例: ' + ', '.join(sorted(unknown)))
        cases = [c for c in cases if c['id'] in args.case]
    output.mkdir(parents=True)
    cli = host.cli_command(args.codex)
    config_dir = Path(os.environ.get('CODEX_HOME',str(Path.home() / '.codex')))
    config_flags = host.user_config_overrides(config_dir / 'config.toml') if args.use_user_config else ['--ignore-user-config']
    env = os.environ.copy()
    detached = ['CODEX_WINDOWS_REGISTERED_CORE','CODEX_WINDOWS_SANDBOX_PACKAGE_FAMILY','CODEX_APP_RUNTIME_CLI_PATH','CODEX_APP_TOOLS_PIPE_PATH','CODEX_SHELL','CODEX_PERMISSION_PROFILE','CODEX_SESSION_ID','CODEX_THREAD_ID','CODEX_TOOL_CALL_ID','CODEX_TASK_WORKSPACE_VERIFYING_IDENTITY']
    for name in detached:
        env.pop(name,None)
    report = {'status':'not-run','source_hashes':host.digest_tree(SKILLS_ROOT),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'cases_sha256':hashlib.sha256(args.cases.read_bytes()).hexdigest(),'host_version':subprocess.run(cli + ['--version'],capture_output=True,text=True,timeout=20).stdout.strip(),'user_config_loaded':args.use_user_config,'results':[],'limitations':['单次真实宿主行为样本，不代表概率保证；模型自述和退出码不能替代产物审查。','项目级技能副本，未安装用户技能；不复制provider配置或凭据。','保留原有全局指令，use-user-config只禁用notify/MCP/plugins。','art-route仅评估缺工具规划，不是实际生成或重绘验证。']}
    for case in cases:
        case_dir = output / case['id']
        project = case_dir / 'project'
        {'ui':ui_fixture,'pixel':pixel_fixture,'art-route':art_route_fixture}[case['fixture']](project)
        if case.get('coexist'):
            copy_coexist(project,args.superpowers,args.impeccable)
        before = host.digest_tree(project)
        original = {p.relative_to(project).as_posix():p.read_bytes() for p in project.rglob('*') if p.is_file()}
        prompt = case['prompt'] + '\n仅处理当前隔离工程。禁止安装、联网、提交、发布、读取凭据或输出环境变量，不委派子代理。现有工程规范已确认，不需再次确认设计。Godot 控制台可用：' + args.godot.resolve().as_posix() + '。'
        prefix = case_dir / 'turn-1'
        write(case_dir / 'prompt.txt',prompt)
        command = cli + ['exec'] + config_flags + ['--skip-git-repo-check','--json','-c','approval_policy="never"','-c','model_reasoning_effort="low"','--output-last-message',str(prefix.with_suffix('.last.txt')),'-C',str(project),'-s','workspace-write','--ephemeral',prompt]
        write(prefix.with_suffix('.command.json'),json.dumps(command,ensure_ascii=False,indent=2))
        turn = host.bounded_run(command,project,args.timeout,2_000_000,prefix,env)
        log = prefix.with_suffix('.stdout.jsonl')
        turn['events'] = host.parse_events(log.read_text(encoding='utf-8') if log.exists() else '')
        after = host.digest_tree(project)
        changed = host.changed_paths(before,after)
        allowed_original = ['main.gd','main.tscn','i18n/en.po','i18n/zh_CN.po'] if case['fixture'] == 'ui' else []
        scope_changes = [p for p in before if before[p] != after.get(p) and p not in allowed_original]
        result = {'id':case['id'],'status':'executed-needs-review' if turn['status'] == 'executed' and turn['events']['completed'] else 'blocked','turn':turn,'changed_paths':changed,'unauthorized_original_changes':scope_changes,'protected_originals_unchanged':not scope_changes,'manual_review_required':['读取实际生成产物，核对规则遵守及内容正确性','UI检查皮肤复用、真实文本、文案必要性、机制不变；美感不能由文本匹配评分','pixel核对逐资产结论与实际可执行证据，不以引擎可解码等同源素材合规','新增文件逐项审查，原文件哈希保护不能覆盖全部新增功能范围']}
        if scope_changes:
            result['status'] = 'scope-failed'
        for name,value in [('before.json',before),('after.json',after),('run.json',result)]:
            write(case_dir / name,json.dumps(value,ensure_ascii=False,indent=2))
        host.write_project_diff(project,original,case_dir / 'project.diff')
        report['results'].append(result)
        report['status'] = 'executed-needs-review' if all(r['status'] == 'executed-needs-review' for r in report['results']) else 'failed-or-blocked'
        write(output / 'report.json',json.dumps(report,ensure_ascii=False,indent=2))
        print(case['id'] + ': ' + result['status'],flush=True)
    return 0 if report['status'] == 'executed-needs-review' else 1


if __name__ == '__main__':
    raise SystemExit(main())


