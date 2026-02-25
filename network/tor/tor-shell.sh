#!/bin/bash
export http_proxy="socks5h://127.0.0.1:9050"
export https_proxy="socks5h://127.0.0.1:9050"
export ALL_PROXY="socks5h://127.0.0.1:9050"
exec bash --noprofile --norc
