"""Offline filters shared by profile editors and the multiplayer lobby."""
from functools import lru_cache
import logging
from pathlib import Path
import re
import unicodedata

from opencc import OpenCC

_WORDS = Path(__file__).resolve().parents[1] / 'data/tencent-sensitive-words/sensitive_words_lines.txt'
# Ignore only these exact dictionary entries. Longer matching phrases still apply.
_GAME_TERMS = frozenset('测试 美国 伊拉克 核弹 导弹 恐怖分子 解放军 中国人民解放军 人民 黄色 控制器 系统 开房 npc tnt test is cn gm ice cs qq mm kg mg'.split())
_EXTRA = ('nmsl', 'cnm', '傻屌')
_SEPARATORS = re.compile(r'[\W_]+')
_ASCII_TOKEN = re.compile('[a-z0-9]+')
_NAME = re.compile(r'[\u4e00-\u9fffA-Za-z0-9_-]+')
NAME_FORMAT_ERROR = '昵称只能包含中英文、数字、下划线和中划线，中文按2字符计算，总长度不超过16。'
NAME_BLOCKED = '昵称含有敏感词，请更换昵称。'
CHAT_BLOCKED = '消息含有敏感词，未发送。请修改后重试。'
UNAVAILABLE = '敏感词库不可用，请检查启动器安装文件。'


def _normalize(text):
    return unicodedata.normalize('NFKC', text).casefold()


@lru_cache(maxsize=1)
def _index():
    # A prefix usually has only one possible length, even in the full dictionary.
    lengths = {}
    words = set()
    short_tokens = set()
    try:
        lines = _WORDS.read_text(encoding='utf-8-sig').splitlines()
        if not lines:
            raise ValueError('empty word list')
        for entry in lines + list(_EXTRA):
            word = _SEPARATORS.sub('', _normalize(entry))
            if not word or word in _GAME_TERMS:
                continue
            if len(word) == 1:
                # The original list even includes "B", "比" and "杀".
                if word in '屄肏':
                    words.add(word)
                continue
            if word.isascii() and len(word) <= 3:
                short_tokens.add(word)
                continue
            words.add(word)
            lengths.setdefault(word[:2], set()).add(len(word))
        if not lengths:
            raise ValueError('no usable entries')
        return lengths, words, short_tokens, OpenCC('t2s')
    except (OSError, ValueError):
        logging.exception('无法加载本地敏感词库')
        return None


def _matched(text, lengths, words, short_tokens):
    if any(token in short_tokens for token in _ASCII_TOKEN.findall(text)):
        return True
    compact = _SEPARATORS.sub('', text)
    if compact in short_tokens:
        return True
    for i, char in enumerate(compact):
        if char in words:
            return True
        for length in lengths.get(compact[i:i+2], ()):
            if compact[i:i+length] in words:
                return True
    return False


def moderation_error(text, *, nickname=False):
    if not text:
        return ''
    index = _index()
    if index is None:
        return UNAVAILABLE
    lengths, words, short_tokens, converter = index
    normalized = _normalize(text)
    if _matched(normalized, lengths, words, short_tokens):
        return NAME_BLOCKED if nickname else CHAT_BLOCKED
    if not normalized.isascii():
        simplified = converter.convert(normalized)
        if simplified != normalized and _matched(simplified, lengths, words, short_tokens):
            return NAME_BLOCKED if nickname else CHAT_BLOCKED
    return ''


@lru_cache(maxsize=512)
def visible_name(name):
    """Hide old disallowed nicknames without overwriting a saved profile."""
    return '' if blocked(name) else name


def blocked(text):
    return bool(moderation_error(text))


@lru_cache(maxsize=512)
def nickname_error(name):
    if (not _NAME.fullmatch(name)
            or sum(1 if char.isascii() else 2 for char in name) > 16):
        return NAME_FORMAT_ERROR
    return moderation_error(name, nickname=True)
