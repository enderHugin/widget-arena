# broker_ws.py (pruebas): broker MQTT local con TCP y WebSocket (amqtt), para t247
import asyncio, sys, logging
from amqtt.broker import Broker
logging.basicConfig(level=logging.WARNING)
tcp, ws = int(sys.argv[1]), int(sys.argv[2])
cfg = {'listeners': {'default': {'type': 'tcp', 'bind': '127.0.0.1:%d' % tcp},
                     'ws': {'type': 'ws', 'bind': '127.0.0.1:%d' % ws}},
       'sys_interval': 0, 'auth': {'allow-anonymous': True}, 'topic-check': {'enabled': False}}
async def main():
    b = Broker(cfg)
    await b.start()
    print('BROKER LISTO', flush=True)
    while True:
        await asyncio.sleep(3600)
asyncio.run(main())
