#!/bin/bash
while true; do
  echo -e 'AUTHENTICATE ""\nSIGNAL NEWNYM\nQUIT' | nc localhost 9051
  sleep 60
done
