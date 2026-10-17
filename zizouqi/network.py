"""Small internet-ready relay/host prototype using asyncio newline JSON."""
import asyncio,json,uuid
class Room:
 def __init__(self): self.players={}; self.state={"phase":"waiting"}
class Server:
 def __init__(self,host='0.0.0.0',port=8765): self.host=host;self.port=port;self.rooms={}
 async def client(self,reader,writer):
  pid=str(uuid.uuid4()); room=None
  async def send(x): writer.write((json.dumps(x,separators=(',',':'))+'\n').encode()); await writer.drain()
  try:
   await send({'type':'hello','player_id':pid})
   async for raw in reader:
    msg=json.loads(raw); typ=msg.get('type')
    if typ=='create': room=Room(); code=uuid.uuid4().hex[:6].upper(); self.rooms[code]=room;room.players[pid]=writer;await send({'type':'room','code':code,'slot':0})
    elif typ=='join':
     room=self.rooms.get(msg.get('code','').upper());
     if room is None or len(room.players)>=2: await send({'type':'error','message':'room unavailable'});continue
     room.players[pid]=writer;await send({'type':'room','code':msg['code'].upper(),'slot':1});
     for w in room.players.values(): w.write(b'{"type":"ready"}\n');await w.drain()
    elif typ=='state' and room:
     room.state=msg.get('state',{});await asyncio.gather(*(self._write(w,{'type':'state','state':room.state}) for w in room.players.values()))
  finally:
   if room:room.players.pop(pid,None)
   writer.close();await writer.wait_closed()
 async def _write(self,w,x): w.write((json.dumps(x)+'\n').encode());await w.drain()
 async def run(self): return await asyncio.start_server(self.client,self.host,self.port)
