# Kay

Jwèt kay lontan an, sou entènèt, ak paryaj jeton vityèl ak yon mòd demo kont konpyoutè.

Règ yo: ou simen grenn yo; si dènye grenn nan tonbe nan yon twou ki gen grenn, ou ranmase yo epi kontinye; tou a fini nan yon twou vid. Chak twou ou fè rive 4 grenn, ou manje l, kit li bò kote w kit li bò advèsè a. Gade `game.py` pou tout detay yo.

## Lanse l

```
pip install -r requirements.txt
python server.py
```

Ouvri http://localhost:8080. Pou moun sou menm Wi-Fi a jwe, yo ouvri `http://<IP òdinatè w>:8080`.

## Kijan li mache

- Chak nouvo jwè kòmanse ak **1000 jeton**. Si yon moun tonbe anba 10, li jwenn 200 jeton bonis yon fwa pa jou.
- Yon jwè kreye yon match epi chwazi konbyen li parye. Jeton yo bloke touswit.
- Yon lòt jwè ki gen ase jeton aksepte: jeton pa l bloke tou, epi match la kòmanse (sò chwazi ki moun ki kòmanse).
- Moun ki genyen an pran tout jeton ki sou tab la. Si match la nil, chak moun jwenn jeton pa l tounen.
- Si yon jwè pa jwe nan 90 segonn, oswa si li dekonekte plis pase 60 segonn, li pèdi.
- Sèvè a fè tout kalkil yo (règ, jeton), kidonk yon moun pa ka triche nan navigatè a.

## Fichye yo

- `game.py`: règ jwèt la
- `server.py`: sèvè wèb + WebSocket, lobi, paryaj
- `static/index.html`: paj jwèt la
- `test_game.py`: tès règ yo (`python -m unittest test_game`)
- `data/users.json`: kont jwè yo ak jeton yo (kreye otomatikman)
