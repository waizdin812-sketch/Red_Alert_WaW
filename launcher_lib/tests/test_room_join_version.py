from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from test_multiplayer_paths import method
from PyQt5.QtCore import Qt
from launcher_lib.core import mp_network as network


@pytest.mark.parametrize('local,remote', [('1.43','1.42'),('1.43_test','1.43'),('1.43',''),('','1.43')])
def test_join_version_blocks_before_room_build(local,remote):
    item=Mock(); item.data.side_effect=lambda role: '10.0.0.2' if role==Qt.UserRole else 'waiting'
    owner=SimpleNamespace(_room_list_widget=Mock(currentItem=Mock(return_value=item)),
        _find_room_by_ip=lambda ip: {'game_version':remote}, _is_current_room=lambda ip:False,
        _is_in_room=False,_local_game_version=lambda:local,_room_page=None,prepare_room_page=Mock())
    warning=Mock()
    method('_on_join_room',Qt=Qt,LOBBY_ROOM_ITEM_ID='lobby',_msg_warning=warning)(owner)
    warning.assert_called_once()
    owner.prepare_room_page.assert_not_called()


def test_host_rejects_mismatched_handshake(monkeypatch):
    message=dict(type='join_request',protocol_version=network.ROOM_PROTOCOL_VERSION,
        player_id='client_'+'a'*32,player_name='Player',game_version='1.42')
    monkeypatch.setattr(network,'recv_message',lambda *a,**k:(message,False))
    send=Mock();monkeypatch.setattr(network,'send_message',send)
    server=network.RoomServer(game_version='1.43')
    sock=Mock()
    server._handle_client(sock,('10.0.0.2',1234))
    response=send.call_args.args[1]
    assert response['success'] is False
    assert '版本不一致' in response['reason']
    assert not server._clients
    sock.close.assert_called()
