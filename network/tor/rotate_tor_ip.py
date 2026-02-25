# rotate_tor_ip.py
from stem import Signal
from stem.control import Controller

with Controller.from_port(port=9051) as c:
    c.authenticate()  # cookie auth
    c.signal(Signal.NEWNYM)
    print("Tor identity rotated")

