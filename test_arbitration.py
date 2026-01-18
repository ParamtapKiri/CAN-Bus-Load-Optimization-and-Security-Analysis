import can
import time
from threading import Thread, Event

stop_event = Event()

def receive_messages(bus, duration):
    start = time.time()
    while time.time() - start < duration and not stop_event.is_set():
        msg = bus.recv(timeout=0.1)
        if msg:
            print(f"RECV: ID={hex(msg.arbitration_id)} DATA={msg.data.hex()}")

def main():
    bus = can.interface.Bus(channel='vcan0', interface='socketcan')

    receiver_thread = Thread(target=receive_messages, args=(bus, 5))
    receiver_thread.start()

    time.sleep(0.5)  # allow receiver to start

    msg_low = can.Message(arbitration_id=0x300, data=[1,2,3], is_extended_id=False)
    msg_high = can.Message(arbitration_id=0x100, data=[4,5,6], is_extended_id=False)

    print("Sending messages for arbitration test...")
    bus.send(msg_low)
    bus.send(msg_high)

    receiver_thread.join()   # WAIT for receiver to finish
    stop_event.set()

    bus.shutdown()           # CLOSE bus AFTER threads are done
    print("Arbitration test complete.")

if __name__ == "__main__":
    main()
