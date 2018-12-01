#!/usr/bin/env python3

import os
import subprocess

EMACS_DIR = os.environ.get('EMACS_DIR') or "../emacs"
REMACS_DIR = os.environ.get('REMACS_DIR') or "../remacs"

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
    output = subprocess.check_output("wc -l {}/src/*.c".format(dir), shell=True).decode()
    for line in output.split('\n'):
        line = line.strip()
        if line:
            count, filename = line.split(' ')
            if filename != "total":
                _, filename = os.path.split(filename)
                data[name]['lines'][filename] = int(count)

    output = subprocess.check_output("grep -c -e '^DEFUN (\"' {}/src/*.c".format(dir), shell=True).decode()
    for line in output.split('\n'):
        line = line.strip()
        if line:
            _, filename = os.path.split(line)
            filename, count = filename.split(':')
            data[name]['defuns'][filename] = int(count)

emacs_total = sum(data['emacs']['defuns'].values())

with open("remaining_defuns.csv", "w") as fp:
    print("name,count", file=fp)
    for filename, count in sorted(data['remacs']['defuns'].items(), key=lambda x: x[1], reverse=True):
        if count > 0:
            base, _ = os.path.splitext(filename)
            print("{},{}".format(base, count), file=fp)

ported = []
ported_total = 0
for filename, count in data['emacs']['defuns'].items():
    if count > 0:
        base, _ = os.path.splitext(filename)
        delta = count - data['remacs']['defuns'].get(filename, 0)
        if delta > 0:
            ported.append((base, delta))
            ported_total += delta

ported.sort(key=lambda x: x[1], reverse=True)

with open("ported_defuns.csv", "w") as fp:
    print("name,count", file=fp)
    print("remaining,{}".format(emacs_total - ported_total), file=fp)
    for name, count in ported:
        print("{},{}".format(name, count), file=fp)
