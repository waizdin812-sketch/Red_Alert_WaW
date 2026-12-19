import struct
import pytest
from launcher_lib.core.lobby_discovery import (build_packet,parse_packet,extract_name_offset24,
    GameLobbyDiscovery,CMD_PLAYER_HERE,AVATAR_PACKET_PREFIX,GLOBAL_PACKET_MAX_SIZE,COMM_HEADER_SIZE)

@pytest.mark.parametrize('name',['测试玩家','玩家ABC_12','English','八个中文测试名字'])
def test_unicode_presence_and_avatar_use_same_name(name):
    packet=build_packet(CMD_PLAYER_HERE,name,1)
    assert len(packet)==COMM_HEADER_SIZE+GLOBAL_PACKET_MAX_SIZE
    assert parse_packet(packet)[1].name==name
    assert extract_name_offset24(packet)==name
    peer=GameLobbyDiscovery(my_name='other',my_ip='10.1.1.2')
    avatars=[]
    peer.lobby_avatar_received.connect(lambda n,b:avatars.append((n,b)))
    peer._process_datagram(packet,('10.1.1.1',12345))
    encoded=name.encode('utf-8')
    peer._handle_avatar_packet(AVATAR_PACKET_PREFIX+struct.pack('<BH',len(encoded),4)+encoded+b'jpeg')
    assert peer._lobby_players['10.1.1.1']['name']==avatars[0][0]==name


def test_long_unicode_name_keeps_fixed_packet_and_valid_utf8():
    packet=build_packet(CMD_PLAYER_HERE,'中'*500,1)
    assert len(packet)==COMM_HEADER_SIZE+GLOBAL_PACKET_MAX_SIZE
    name=parse_packet(packet)[1].name
    assert name and set(name)=={'中'}


@pytest.mark.parametrize('name', ['Player', 'ABCxyz0123456789', 'Player_01-Test', 'abcdefghijklmnop'])
def test_ascii_packet_bytes_remain_compatible(name):
    packet = build_packet(CMD_PLAYER_HERE, name, 123)
    legacy_payload = bytearray(GLOBAL_PACKET_MAX_SIZE)
    struct.pack_into('<I', legacy_payload, 0, CMD_PLAYER_HERE)
    encoded = name.encode('ascii')
    legacy_payload[4:4 + len(encoded)] = encoded
    assert packet[COMM_HEADER_SIZE:] == bytes(legacy_payload)
    assert parse_packet(packet)[1].name == name
    assert extract_name_offset24(packet) == name


def test_ascii_and_chinese_players_coexist():
    peer = GameLobbyDiscovery(my_name='Local', my_ip='10.1.1.3')
    peer._process_datagram(build_packet(CMD_PLAYER_HERE, 'Player_01-Test', 1), ('10.1.1.1', 12345))
    peer._process_datagram(build_packet(CMD_PLAYER_HERE, '中文玩家', 2), ('10.1.1.2', 12345))
    assert peer._lobby_players['10.1.1.1']['name'] == 'Player_01-Test'
    assert peer._lobby_players['10.1.1.2']['name'] == '中文玩家'
