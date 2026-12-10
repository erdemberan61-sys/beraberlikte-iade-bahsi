kod = open("main.py").read()

# Arka plan thread yerine Kivy ana dongusunde (Clock.schedule_once) calistir
kod = kod.replace(
    'threading.Thread(target=self._arka_plan_tara, daemon=True).start()',
    'Clock.schedule_once(lambda dt: self._arka_plan_tara(), 0.2)'
)

open("main.py", "w").write(kod)
print("Ag istegi ana thread uzerine alindi!")
