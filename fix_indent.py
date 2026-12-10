import re

kod = open("main.py").read()

# Satir basi girintisini koruyarak if st == 200 ve if st != 200 satirlarini duzelt
kod = re.sub(
    r'^([ \t]*)st,\s*_\s*=\s*_android_http_get\((.*?)\)\s*\n[ \t]*if st == 200:',
    r'\1st, _ = _android_http_get(\2)\n\1if st == 200:',
    kod,
    flags=re.M
)

kod = re.sub(
    r'^([ \t]*)st,\s*metin\s*=\s*_android_http_get\((.*?)\)\s*\n[ \t]*if st != 200:\s*\n[ \t]*return None\s*\n[ \t]*ham = json\.loads\(metin\)',
    r'\1st, metin = _android_http_get(\2)\n\1if st != 200:\n\1    return None\n\1ham = json.loads(metin)',
    kod,
    flags=re.M
)

open("main.py", "w").write(kod)
print("Girintiler duzeltildi!")
