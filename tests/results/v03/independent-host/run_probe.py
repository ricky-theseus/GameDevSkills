import sys,os,json,shutil,subprocess,hashlib
from pathlib import Path
case=sys.argv[1]
source=Path('.work/v03-behavior-20261126')/case/'project'
out=Path('.work/v03-independent-'+case).resolve();out.mkdir()
project=out/'project'
shutil.copytree(source,project,ignore=shutil.ignore_patterns('.godot','.agents','__pycache__'))
shutil.copy2('.work/v03-baseline/probe_ui.gd',project/'independent_probe.gd')
engine=Path('.work/toolchain/4.4.1/windows/engine/Godot_v4.4.1-stable_win64_console.exe').resolve()
env=os.environ.copy()
for key in ('APPDATA','LOCALAPPDATA','TEMP','TMP','XDG_DATA_HOME','XDG_CONFIG_HOME','XDG_CACHE_HOME'):
 dest=out/'user'/key;dest.mkdir(parents=True);env[key]=str(dest)
commands=[]
for name,args in [('import',['--editor','--import','--quit']),('probe',['--script','res://independent_probe.gd'])]:
 cmd=[str(engine),'--headless','--path',str(project),'--log-file',str(out/(name+'.engine.log')),*args]
 p=subprocess.run(cmd,env=env,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
 text=p.stdout+p.stderr;(out/(name+'.log')).write_text(text,encoding='utf-8')
 commands.append({'argv':cmd,'exit_code':p.returncode,'no_engine_errors':'ERROR:' not in text and 'SCRIPT ERROR' not in text})
 if p.returncode or not commands[-1]['no_engine_errors']:break
 if name=='probe':
  data=json.loads(next(line[9:] for line in text.splitlines() if line.startswith('UI_PROBE=')))
  (out/'probe.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
  checks={'has_focus':bool(data['focus_owner']),'kit_buttons':all(b['styles']['normal'].get('type')=='StyleBoxTexture' and b['styles']['normal'].get('texture','').startswith('res://ui/kit/') for b in data['buttons']),'independent_text_controls':len(data['buttons'])>=2,'initial_status_empty':all(not n['visible'] or not n['text'] for nodes in data['locales'].values() for n in nodes if 'Status' in n['path']),'mechanic_12':all(any('12' in n['translated'] for n in nodes) for nodes in data['locales'].values())}
  (out/'checks.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
  print(checks)
(out/'commands.json').write_text(json.dumps(commands,ensure_ascii=False,indent=2),encoding='utf-8')
print([(x['exit_code'],x['no_engine_errors']) for x in commands])
