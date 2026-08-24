import os
print(os.listdir('/'))
for d in ['/D', '/mnt', '/workspace', '.']:
    if os.path.exists(d):
        print(f"Contents of {d}:", os.listdir(d))
