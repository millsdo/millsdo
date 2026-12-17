import sys
p = sys.stdin.read().strip()
if not p: sys.exit("no password given")
f = '/home/ubuntu/millsdo/relay/relay.properties'
lines = open(f).read().split('\n')
lines = [('jms.password=' + p.replace('\\', '\\\\')) if l.startswith('jms.password=') else l for l in lines]
open(f, 'w').write('\n'.join(lines))
print('password saved')
