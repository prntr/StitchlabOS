# Agent-Kontrakt -- siehe ~/Code/_std/AGENTS.base.md
.PHONY: setup dev sim build test test-intake test-pico test-wifi test-jogd test-image klipper-drift lint check status help
.DEFAULT_GOAL := help

# Meta-Repo fuer StitchLabOS: ein Raspberry-Pi-Image, das Klipper, Moonraker,
# eine angepasste Mainsail-Oberflaeche und TurtleStitch buendelt.
#
# mainsail/, turtlestitch/ und stitchlabos-config/ sind Submodule,
# virtual-klipper-printer/ ist ein einfacher Klon ausserhalb der Versionierung.
# In allen vier Faellen gilt: Aenderungen werden DORT committet -- ein Commit
# hier haelt bei Submodulen nur den Zeiger fest, nie den Inhalt.
#
# Das Image selbst wird nicht lokal gebaut, sondern von CustomPiOS auf GitHub
# Actions: ein Tag-Push (v*) erzeugt das .img.xz als Release-Artefakt.

setup:   ## Submodule holen, Abhaengigkeiten der Mainsail-Oberflaeche
	git submodule update --init
	cd mainsail && npm ci

dev:     ## Mainsail-Oberflaeche lokal ausliefern
	cd mainsail && npm run serve

sim:     ## virtuellen Klipper-Drucker starten (Docker)
	cd virtual-klipper-printer && docker compose up -d

build:   ## Mainsail-Oberflaeche nach mainsail/dist/ bauen (wie in CI)
	cd mainsail && npm run build

INTAKE = stitchlabos/image/src/modules/stitchlab-intake
PICO = stitchlabos/image/src/modules/pico-firmware

# Cypress prueft, was `vite preview` aus mainsail/dist/ ausliefert. Ohne den
# Build davor testet das Tor einen veralteten Stand und meldet falsche Fehler.
test: test-intake test-pico test-wifi test-jogd test-image build  ## Tests: Intake, Pico-Werkzeuge, WLAN-Verwaltung, live_jogd, Image-Skripte, dann die frisch gebaute Mainsail-Oberflaeche
	cd mainsail && npm test

test-intake:  ## Tests des G-Code-Intake (pytest in uv, Python wie auf dem Pi)
	cd $(INTAKE) && uv run --no-project --python 3.13 --with pytest \
	  --with-requirements filesystem/home/pi/stitchlab_intake/requirements.txt \
	  pytest -q tests

test-pico:  ## Tests der Pico-Flash-Werkzeuge (pytest in uv, ohne Hardware)
	cd $(PICO) && PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.13 --with pytest \
	  pytest -q -p no:cacheprovider tests

test-wifi:  ## Tests der WLAN-Verwaltung (Moonraker-Komponente und Skripte, ohne NetworkManager)
	cd stitchlabos-config && PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.13 --with pytest \
	  pytest -q -p no:cacheprovider tests

JOGD = stitchlabos/image/src/modules/live-jogd

test-jogd:  ## Tests des live_jogd-Daemons (pytest in uv, ohne Dongle)
	cd $(JOGD) && PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.13 --with pytest --with pytest-asyncio \
	  --with-requirements filesystem/home/pi/live_jogd/requirements.txt \
	  pytest -q -p no:cacheprovider tests

test-image:  ## Tests der Image-Skripte (stitchlabos-, klipper- und accesspopup-Modul, os_list-Vorlage, Drift-Auswertung; pytest in uv, ohne Pi, ohne Netz)
	cd stitchlabos && PYTHONDONTWRITEBYTECODE=1 uv run --no-project --python 3.13 \
	  --with pytest pytest -q -p no:cacheprovider image/src/modules/stitchlabos/tests \
	  image/src/modules/klipper/tests image/src/modules/accesspopup/tests \
	  image/tests drift/tests

klipper-drift:  ## Klipper-Drift: unsere Configs und Beispieljobs am Pin und an Upstream-master (Docker, Netz; Bericht in .local/klipper-drift/)
	@stitchlabos/drift/run.sh

lint:    ## Mainsail-Linter + tote Verweise in der Doku
	cd mainsail && npm run lint
	@~/Code/_std/bin/check-links docs

check: lint test  ## Tor vor jedem Commit (Hausregel: lint + test)

status:  ## Zustand aller Unter-Repos auf einen Blick
	@for r in . mainsail turtlestitch stitchlabos-config virtual-klipper-printer; do \
	  printf "  %-26s %-34s %s\n" "$$r" "$$(git -C $$r branch --show-current 2>/dev/null)" \
	    "$$(git -C $$r status --porcelain 2>/dev/null | wc -l | tr -d ' ') geaendert"; done

help:
	@grep -E '^[a-z][a-z-]*:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  make %-10s %s\n", $$1, $$2}'
