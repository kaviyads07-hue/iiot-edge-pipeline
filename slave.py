import asyncio
import random
import struct
from pymodbus.server import StartAsyncTcpServer
from pymodbus.datastore import ModbusSequentialDataBlock, ModbusServerContext

try:
    from pymodbus.datastore import ModbusDeviceContext as DevCtx
except ImportError:
    from pymodbus.datastore import ModbusSlaveContext as DevCtx

block = ModbusSequentialDataBlock(0,[0]*10)
store = DevCtx(hr=block)
context = ModbusServerContext(store,single=True)


async def update_machine():
    count = 0
    seconds = 0
    while True:
        await asyncio.sleep(1)
        seconds += 1
        if seconds % 5 == 0:
            count += 1
        temp = random.uniform(68.5, 85.2)
        hi, lo = struct.unpack(">HH", struct.pack(">f", temp))
        context[0].setValues(3,1,[1,count,hi,lo])
        print("State=1 Count=X", count, "Temp=7x.xx", round(temp, 2))


async def main():
    asyncio.create_task(update_machine())
    print("Fake machine running on port 5020...")
    await StartAsyncTcpServer(context=context, address=("127.0.0.1", 5020))


asyncio.run(main())
