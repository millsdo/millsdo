#!/usr/bin/env python3
"""Build 2m8.html from 2m8-src.html, copying the aircraft model tables (FLEET, TYPE_SCALE, ANCH, SPIN) from index.html so both pages stay in step."""
import re
src = open('index.html').read()
def grab(start, end):
    i = src.index(start); j = src.index(end, i) + len(end); return src[i:j]
fleet = grab('const FLEET = [', '\n];')
scale = grab('const TYPE_SCALE = {', '};')
spin = grab('const ROTOR = {', '\n};')   # spinning rotor and propeller parts
anch = re.search(r'^const ANCH = \{.*?\};$', src, re.M).group(0)
page = open('2m8-src.html').read().replace('//@@FLEET@@', '\n'.join([fleet, scale, anch, spin]))
open('2m8.html', 'w').write(page)
print('2m8.html', len(page))
