from unittest.mock import Mock
import struct
from launcher_lib.core.lobby_discovery import GameLobbyDiscovery,AVATAR_PACKET_PREFIX

def test_online_profile_change_broadcasts_new_name_and_avatar():
    peer=GameLobbyDiscovery(my_name='old',my_ip='10.1.1.1')
    peer._send_sock=Mock()
    peer._avatar_sent_to.add('10.1.1.2')
    peer.update_profile('new',b'jpeg')
    assert peer.my_name=='new' and peer.avatar_data==b'jpeg'
    assert not peer._avatar_sent_to
    packets=[c.args[0] for c in peer._send_sock.sendto.call_args_list]
    assert len(packets)==2
    assert packets[1].startswith(AVATAR_PACKET_PREFIX) and packets[1].endswith(b'jpeg')

def test_refresh_request_asks_peer_to_resend_profile():
    peer=GameLobbyDiscovery(my_name='peer',my_ip='10.1.1.2')
    peer._send_sock=Mock()
    peer._process_datagram(b'WAW_PROFILE_REFRESH_V1',('10.1.1.1',19852))
    assert peer._send_sock.sendto.call_count==4

def test_default_avatar_clear_is_delivered():
    peer=GameLobbyDiscovery(my_name='peer',my_ip='10.1.1.2')
    received=[]
    peer.lobby_avatar_received.connect(lambda name,data:received.append((name,data)))
    name=b'new'
    peer._handle_avatar_packet(AVATAR_PACKET_PREFIX+struct.pack('<BH',len(name),0)+name)
    assert received==[('new',b'')]
