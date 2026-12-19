import ast
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

def method(name):
 p=Path('launcher_lib/ui/singleplayer_window.py')
 tree=ast.parse(p.read_text(encoding='utf-8-sig'))
 node=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name==name)
 ns={}
 exec(compile(ast.Module(body=[node],type_ignores=[]),str(p),'exec'),ns)
 return ns[name]

def test_challenge_starts_hidden_page_build():
 timer=Mock()
 page=SimpleNamespace(_content_ready=False,isVisible=lambda:False,_build_timer=timer)
 page._start_content_build=lambda:method('_start_content_build')(page)
 method('prepare_today_challenge')(page)
 assert page._build_for_challenge
 timer.start.assert_called_once()

def test_normal_hidden_page_keeps_lazy_build_paused():
 timer=Mock()
 page=SimpleNamespace(_content_ready=False,isVisible=lambda:False,_build_timer=timer)
 method('_start_content_build')(page)
 timer.start.assert_not_called()

def test_ready_challenge_does_not_rebuild():
 page=SimpleNamespace(_content_ready=True,_start_content_build=Mock())
 method('prepare_today_challenge')(page)
 page._start_content_build.assert_not_called()
