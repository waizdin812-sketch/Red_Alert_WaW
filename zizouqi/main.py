import argparse,asyncio
from .assets import AssetStore
from .network import Server

def main():
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
 sub.add_parser('assets'); s=sub.add_parser('server');s.add_argument('--host',default='0.0.0.0');s.add_argument('--port',type=int,default=8765)
 a=p.parse_args()
 if a.cmd=='assets':print(AssetStore().summary())
 else:
  async def go():
   srv=Server(a.host,a.port);server=await srv.run();print(f'listening on {a.host}:{a.port}');
   async with server: await server.serve_forever()
  asyncio.run(go())
if __name__=='__main__':main()
