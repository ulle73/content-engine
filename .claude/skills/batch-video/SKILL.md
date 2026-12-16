---
name: batch-video
description: Många filmer i ett svep ("gör 20 videor", "gör 10 reels till farsdag") med materialet i REKLAMMATERIAL och referensfilmerna i 06 Inspiration – sortera inkorgen, hämta och bryt ner nya referenser, planera N olika filmer, skriv en storyboard per film och visa alla på ett översiktsark. Stannar där: inget renderas och inget betalt genereras förrän Jonas valt vilka som ska byggas. Använd ALLTID när Jonas ber om flera filmer på en gång.
---

Läs och följ `skills/batch-video/SKILL.md` i repots rot – den fullständiga instruktionen.

Snabbstart:

```bash
python scripts/material.py sortera --flytta && python scripts/material.py index   # → work/_material/MATERIAL.md
python scripts/material.py referenser                                             # status för 06 Inspiration
python scripts/batch.py planera <namn> --antal 20 --bestallning "<beställningen>"
python scripts/batch.py ark <namn>                                                # översiktsark → Jonas väljer
python scripts/batch.py godkann <namn> 1,4,7 --av Jonas                           # bara efter Jonas ja
```
