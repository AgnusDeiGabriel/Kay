# Kay

Jwèt kay lontan an, sou entènèt, ak paryaj jeton vityèl ak yon mòd demo kont konpyoutè.

Règ yo: ou simen grenn yo; si dènye grenn nan tonbe nan yon twou ki gen grenn, ou ranmase yo epi kontinye; tou a fini nan yon twou vid. Chak twou ou fè rive 4 grenn, ou manje l, kit li bò kote w kit li bò advèsè a. Si rete sèlman 4 grenn sou tablo a, moun ki manje plis lan genyen. Gade `game.py` pou tout detay yo.

## Lanse l

```
pip install -r requirements.txt
python server.py
```

Ouvri http://localhost:8080. Pou moun sou menm Wi-Fi a jwe, yo ouvri `http://<IP òdinatè w>:8080`.

## Mete l sou Proxmox ak Docker

### 1. Prepare yon machin sou Proxmox

Kreye yon VM (Debian 12 oswa Ubuntu 24.04), oswa yon LXC Debian 12 ak opsyon **Nesting** ak **keyctl** aktive
(Options → Features). Apre sa, enstale Docker ladan l:

```
apt update && apt install -y curl git
curl -fsSL https://get.docker.com | sh
```

Yon ti machin ak 1 CPU, 512 MB RAM, ak 4 GB disk ase.

### 2. Voye kòd la sou machin nan

Swa ak git (si kòd la sou GitHub), swa depi Windows ak `scp`:

```
ssh root@<IP-machin-nan> mkdir -p /opt/kay
scp -r game.py server.py static requirements.txt Dockerfile .dockerignore docker-compose.yml .env.example root@<IP-machin-nan>:/opt/kay/
```

### 3. Lanse l (tinel la vini otomatikman)

```
cd /opt/kay
docker compose up -d --build
docker compose logs kay
```

Pa gen anyen pou konfigire: yon tinel Cloudflare demare pou kont li, epi lyen piblik la parèt nan log yo:

```
  Lyen piblik: https://xxxx-xxxx-xxxx.trycloudflare.com
```

Lyen an parèt tou nan lobi jwèt la (kat "Envite zanmi w", ak bouton Kopye ak WhatsApp), epi li sere nan
`/data/public_url.txt`. Li rete menm jan menm si w mete jwèt la ajou (`docker compose up -d --build kay`);
li chanje sèlman si kontenè `quick-tunnel` la relanse (pa egzanp si machin nan reboute).

### 4. (Opsyonèl) Lyen pèmanan ak pwòp domèn ou

Ou bezwen yon domèn ki jere sou Cloudflare (pa egzanp `ou-domèn.com`).

1. Ale sou https://one.dash.cloudflare.com → **Networks** → **Tunnels** → **Create a tunnel**.
2. Chwazi **Cloudflared**, bay li yon non (pa egzanp `kay`), epi klike **Save tunnel**.
3. Nan paj "Install and run connector", chwazi **Docker** epi kopye token an (tèks long ki vin apre `--token`).
4. Nan **Public Hostname**, mete:
   - **Subdomain:** `kay` (oswa sa w vle), **Domain:** domèn ou
   - **Service:** `HTTP` → `kay:8080`
5. Sove.

Sou machin Proxmox la:

```
cd /opt/kay
cp .env.example .env
nano .env          # kole token an apre TUNNEL_TOKEN=, epi mete domèn ou nan PUBLIC_URL=
docker compose down
docker compose up -d --build kay tunnel
```

Jwèt la ap disponib sou `https://kay.ou-domèn.com`. WebSocket yo mache sou tinel Cloudflare san okenn lòt konfigirasyon.

### Kòmand itil

```
docker compose logs -f kay            # wè sa k ap pase
docker compose up -d --build          # mete ajou apre w chanje kòd la
docker compose cp data/users.json kay:/data/users.json && docker compose restart kay   # enpòte ansyen kont yo
docker compose cp kay:/data/users.json ./backup-users.json                            # fè yon backup
```

Kont jwè yo sere nan volim Docker `kay-data`, kidonk yo pa pèdi lè w mete kontenè a ajou.
Pa relanse sèvè a pandan gen match paryaj k ap jwe: jeton ki bloke nan match sa yo ta pèdi.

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
- `data/users.json`: kont jwè yo ak jeton yo (kreye otomatikman; nan Docker se `/data/users.json`)
- `Dockerfile`, `docker-compose.yml`, `.env.example`: pou Docker ak tinel Cloudflare la
