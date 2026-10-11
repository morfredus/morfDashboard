#!/usr/bin/env python3
"""
screenctl.py
Commande manuelle du rétroéclairage de morfDashboard.

    screenctl.py on       forçage allumé (l'écran reste à pleine lumière)
    screenctl.py off      forçage éteint (écran volontairement noir)
    screenctl.py auto     rend la main à la gestion automatique (présence/veille)
    screenctl.py active N    luminosité (%) en présence, 0-100
    screenctl.py standby N   luminosité (%) en veille, 0-100
    screenctl.py status   affiche le mode courant et les niveaux

Écrit une seule ligne (auto|on|off) dans le fichier d'état partagé avec le
service (voir backlight_control.py + config.BACKLIGHT_STATE_FILE). Le service
relit ce fichier à chaque tour de boucle : la commande prend effet en moins de
UPDATE_INTERVAL secondes, sans redémarrer le service.

Strictement local : aucune requête réseau, aucun port ouvert. Pilotable depuis
le Raspberry en SSH, ou via un alias shell. Le forçage « off » persiste tant
que « on » ou « auto » n'a pas été demandé, y compris après un redémarrage.
"""

import sys

from config import BACKLIGHT_STATE_FILE, BL_OFF
from backlight_control import (
    LEVELS_FILE,
    LEVEL_NAMES,
    read_levels,
    set_level,
    read_mode,
    set_mode,
    MODE_AUTO,
    MODE_ON,
    MODE_OFF,
    VALID_MODES,
)

USAGE = "usage : screenctl.py {on|off|auto|status|active N|standby N}"

def _describe(mode):
    """Description lisible d'un mode, avec les niveaux courants."""
    active, standby = read_levels()
    return {
        MODE_AUTO: f"gestion automatique (présence {active}% / veille {standby}%)",
        MODE_ON: f"forçage allumé ({active}%)",
        MODE_OFF: f"forçage éteint ({BL_OFF}%)",
    }[mode]


def _print_status():
    """Affiche le mode courant et l'emplacement des fichiers d'état."""
    mode = read_mode()
    print(f"mode : {mode} - {_describe(mode)}")
    print(f"état : {BACKLIGHT_STATE_FILE}")
    print(f"niveaux : {LEVELS_FILE}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) not in (1, 2):
        print(USAGE, file=sys.stderr)
        return 2

    action = argv[0].strip().lower()

    if action in LEVEL_NAMES:
        try:
            if len(argv) != 2:
                raise ValueError("pourcentage manquant")
            set_level(action, int(argv[1].strip().rstrip("%")))
        except ValueError as exc:
            print(exc, USAGE, sep="\n", file=sys.stderr)
            return 2
        except OSError as exc:
            print(f"Impossible d'écrire les niveaux ({LEVELS_FILE}) : {exc}",
                  file=sys.stderr)
            return 1
        _print_status()
        return 0

    if len(argv) != 1:
        print(USAGE, file=sys.stderr)
        return 2

    if action == "status":
        _print_status()
        return 0

    if action not in VALID_MODES:
        print(f"commande inconnue : {action!r}", file=sys.stderr)
        print(USAGE, file=sys.stderr)
        return 2

    try:
        set_mode(action)
    except PermissionError:
        # Le dossier d'état appartient au user du service (StateDirectory).
        # Si la CLI tourne sous un autre compte, l'écriture est refusée.
        print(f"Écriture refusée sur {BACKLIGHT_STATE_FILE}.", file=sys.stderr)
        print("Réessayer avec sudo, ou vérifier le propriétaire du dossier "
              "d'état (StateDirectory du service morfdashboard).", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"Impossible d'écrire l'état ({BACKLIGHT_STATE_FILE}) : {exc}",
              file=sys.stderr)
        return 1

    print(f"mode : {action} - {_describe(action)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
