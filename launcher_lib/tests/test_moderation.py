import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from launcher_lib.core.lobby_discovery import GameLobbyDiscovery, CMD_CHAT, build_packet
from launcher_lib.core.mp_network import RoomServer, ROOM_PROTOCOL_VERSION
from launcher_lib.core.user_config import UserConfig
from launcher_lib.ui.multiplayer_window import MultiPlayerWindow


@pytest.mark.parametrize('text', ['傻逼', '玩家傻_逼', 'ＦｕＣＫ', '买 卖 毒\u200b品', '賭博',
                                  '你。妈。的', '色情网站', 'SB', '一起赌博吗', '美国大兵傻逼'])
def test_rejected(text):
    from launcher_lib.core.moderation import blocked
    assert blocked(text)


@pytest.mark.parametrize('text', ['Boss2', 'Player_01-Test', '谁来开房', '玩家ABC_12', '八个中文测试名字', 'World at War',
                                  'Guest', 'Classic', '测试玩家', '新昵称', '新手求带',
                                  '我选美国，你选伊拉克', '小心核弹和防空导弹', '大家好，准备好了！',
                                  '黄色玩家先去打电脑', '我去操作一下', '1v1', '来打红警吗'])
def test_normal_game_words(text):
    from launcher_lib.core.moderation import blocked
    assert not blocked(text)


def test_reject_before_echo_and_keep_draft():
    ui = Mock(player_name='玩家')
    ui._lobby_chat_input.text.return_value = '傻 逼'
    MultiPlayerWindow._on_send_lobby_chat(ui)
    ui._add_lobby_chat_system_msg.assert_called_once()
    ui._lobby_chat_input.clear.assert_not_called()
    ui._game_lobby_discovery.send_lobby_chat.assert_not_called()
    ui._add_lobby_chat_msg.assert_not_called()
    ui._lobby_chat_input.text.return_value = '大家好'
    MultiPlayerWindow._on_send_lobby_chat(ui)
    ui._add_lobby_chat_msg.assert_called_once_with('玩家', '大家好')
    ui._game_lobby_discovery.send_lobby_chat.assert_called_once_with('大家好')


def test_legacy_peer_and_direct_broadcast():
    peer = GameLobbyDiscovery(my_name='玩家', my_ip='10.1.1.1')
    peer._send_sock = Mock()
    peer.send_lobby_chat('傻逼')
    peer.update_profile('傻-逼', b'')
    assert peer.my_name == '玩家'
    peer._send_sock.sendto.assert_not_called()
    messages = []
    peer.lobby_chat_received.connect(lambda *args: messages.append(args))
    for i, (name, body) in enumerate([('傻逼', '你好'), ('Guest', '傻逼'), ('Guest', '你好')]):
        peer._process_datagram(build_packet(CMD_CHAT, name + '\0' + body, i + 1),
                               ('10.1.1.2', 19852))
    assert messages == [('Guest', '你好')]


def test_invalid_existing_name_is_not_published(tmp_path):
    path = tmp_path / 'user_config.json'
    path.write_text(json.dumps({'display_name': '傻逼', 'kbn_catalog_version': 1113}))
    config = UserConfig(SimpleNamespace(src_dir=str(tmp_path)))
    config.load()
    assert not config.get('display_name', '')
    assert json.loads(path.read_text())['display_name'] == '傻逼'
    message = dict(protocol_version=ROOM_PROTOCOL_VERSION, player_id='client_'+'a'*32)
    assert RoomServer._join_request_error(dict(message, player_name='傻逼'))
    assert not RoomServer._join_request_error(dict(message, player_name='测试玩家'))


def test_nickname_rules():
    from launcher_lib.core.moderation import nickname_error
    assert nickname_error('傻_逼')
    assert nickname_error('玩家' * 5)
    assert nickname_error('a b')
    assert not nickname_error('中文Player_1')


def test_legacy_room_stays_visible_with_hidden_names():
    from launcher_lib.core.mp_network import RoomDiscovery
    discovery = RoomDiscovery()
    data = dict(host_name='傻逼', players=['Guest', {'name': '傻逼', 'ip': '10.1.1.3'}])
    assert discovery.process_message(dict(type='room_info', data=data), ('10.1.1.2', 1234))
    room = discovery._rooms['10.1.1.2']['info']
    assert room['host_name'] == '匿名玩家'
    assert room['players'] == ['Guest', {'name': '匿名玩家', 'ip': '10.1.1.3'}]


def test_unavailable_dictionary_prevents_send(monkeypatch):
    from launcher_lib.core import moderation
    monkeypatch.setattr(moderation, '_index', lambda: None)
    assert moderation.moderation_error('大家好') == moderation.UNAVAILABLE
