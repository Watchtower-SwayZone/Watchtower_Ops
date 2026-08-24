import os
print("Current working directory:", os.getcwd())
for root, dirs, files in os.walk('.'):
    for file in files:
        if 'MyActivity.json' in file or 'Takeout' in root:
            print(os.path.join(root, file))
