"""python -m probalis.site.emails generate

Écrit les modèles des e-mails (supabase/functions/_shared/emails.json) et leurs aperçus (docs/emails/). Depuis le
22/12/2026, plus de commande « daily » (e-mails du jour) ni « test » : les e-mails quotidiens sont remplacés par les
notifications, et Probalis Office a son propre bouton « M'envoyer un test ».
"""
from __future__ import annotations

import argparse
import sys

from . import generate


def main() -> int:
    ap = argparse.ArgumentParser(prog="python -m probalis.site.emails", description="E-mails Probalis")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("generate", help="écrit les modèles pour les fonctions Supabase et les aperçus (docs/emails/)")
    ap.parse_args()
    generate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
