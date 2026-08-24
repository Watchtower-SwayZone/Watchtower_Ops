import os
for p in ['/D', '/D/SwayZone_Ops', '/mnt/data']:
    print(p, os.path.exists(p))
    if os.path.exists(p):
        print(os.listdir(p))
