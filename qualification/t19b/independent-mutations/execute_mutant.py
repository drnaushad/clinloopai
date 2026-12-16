import sys,types,pathlib,pytest
sys.path.insert(0,str(pathlib.Path.cwd()))
path=pathlib.Path(sys.argv[1]);name=sys.argv[2];original=sys.argv[3];selector=sys.argv[4]
module=types.ModuleType(name);module.__file__=original;module.__package__='src.clinloop_engine';sys.modules[name]=module
exec(compile(path.read_text(),original,'exec'),module.__dict__)
import src.clinloop_engine as parent
setattr(parent,name.rsplit('.',1)[-1],module)
raise SystemExit(pytest.main(['tests/test_t19b_independent.py','-q','-k',selector]))
