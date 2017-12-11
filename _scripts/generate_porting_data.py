#!/usr/bin/env python

import os
import subprocess

EMACS_DIR = "/home/shaleh/repos/opensource/emacs"
REMACS_DIR = "/home/shaleh/repos/mine/remacs"

data = {
    'emacs': {
        'lines': {},
        'defuns': {},
    },
    'remacs': {
        'lines': {},
        'defuns': {},
    },
}

for name, dir in (('emacs', EMACS_DIR), ('remacs', REMACS_DIR)):
    output = subprocess.check_output("wc -l {}/src/*.c".format(dir), shell=True)
    for line in output.split('\n'):
        line = line.strip()
        if line:
            count, filename = line.split(' ')
            if filename != "total":
                _, filename = os.path.split(filename)
                data[name]['lines'][filename] = int(count)

    output = subprocess.check_output("grep -c -e '^DEFUN' {}/src/*.c".format(dir), shell=True)
    for line in output.split('\n'):
        line = line.strip()
        if line:
            _, filename = os.path.split(line)
            filename, count = filename.split(':')
            data[name]['defuns'][filename] = int(count)

emacs_total = sum(data['emacs']['defuns'].values())

ported = []
ported_total = 0
for filename, count in data['emacs']['defuns'].items():
    base, _ = os.path.splitext(filename)
    delta = count - data['remacs']['defuns'].get(filename, 0)
    if delta > 0:
        ported.append((base, delta))
        ported_total += delta

ported.sort(key=lambda x: x[1], reverse=True)

print("name,count")
print("remaining,{}".format(emacs_total - ported_total))
for name, count in ported:
    print("{},{}".format(name, count))
