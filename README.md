# Obsidia Harness Inter-IA (LOT01–LOT26)

Distribution canonique du Harness Inter-IA (sans environnements virtuels, caches, secrets ni dépôts Git imbriqués).

## Références mutualisées et preuves
- **Obsidia Tooling** : https://github.com/Eaubin08/obsidia-tooling (branche `integration/harness-lots01-14`, commit `a40da313e655e143794c479eeee2edb4317acc05`)
- **Obsidia Preuves** : https://github.com/Eaubin08/obsidia-preuves (branche `integration/capitalisation-scientifique`, commit `a666708f011ace646cd487a8523a51ddfb800cf1`)

## Restauration locale sans consommation de crédit IA
```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements-pinned.txt
.\.venv\Scripts\pip.exe install "git+https://github.com/Eaubin08/obsidia-tooling.git@a40da313e655e143794c479eeee2edb4317acc05#egg=obsidia-tooling[harness-crypto]"
.\.venv\Scripts\python.exe -B run_prequalification.py --max-seconds 1800
```
