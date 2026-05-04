import sys, os, importlib, glob
root_pkg = 'pose6d_elon_win'
sys.path.insert(0, os.getcwd())
mods = [p.replace('\\','/').replace('/','.')[:-3] for p in glob.glob(f'{root_pkg}/**/*.py', recursive=True) if not p.endswith('__init__.py')]
mods = sorted(mods)
ok = True
for m in mods:
    try:
        importlib.import_module(m)
        print('[OK]', m)
    except Exception as e:
        ok = False
        print('[FAIL]', m, '->', type(e).__name__, e)
sys.exit(0 if ok else 1)

