"""Ore capacity must follow each unit's Storage, not global BailCount."""
import ast
from pathlib import Path

import pytest


def capacity(unit, rules):
    source = Path(__file__).resolve().parents[1] / 'launcher_lib/ui/waw_database.py'
    tree = ast.parse(source.read_text(encoding='utf-8-sig'))
    node = next(n for n in tree.body
                if isinstance(n, ast.FunctionDef) and n.name == 'get_harvester_capacity')
    namespace = {}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
    return namespace['get_harvester_capacity'](unit, rules)


@pytest.mark.parametrize('storage,expected', [('40', 1000), ('20', 500), ('0', 0)])
def test_individual_storage_determines_credit_capacity(storage, expected):
    assert capacity({'harvester': 'yes', 'storage': storage},
                    {'general': {'bailcount': '7'}}) == expected


@pytest.mark.parametrize('storage', ['', 'invalid', '-1', None])
def test_invalid_storage_does_not_fall_back_to_seven(storage):
    assert capacity({'harvester': 'yes', 'storage': storage}, {}) is None


def test_non_harvester_storage_is_not_mining_capacity():
    assert capacity({'storage': '40'}, {}) is None
