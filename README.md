# ALERO HYLT S.R.L. - Python scraper

Scraper pentru joburile **ALERO HYLT S.R.L.** (CIF 39040710), brand **HyltMED**, publicate pe
[pagina de cariere a firmei](https://hyltmed.ro/cariere/). Joburile sunt trimise către
[peviitor.ro](https://peviitor.ro).

Proprietatea site-ului este confirmată pe `hyltmed.ro/finantare-europeana`:
*„Beneficiar: ALERO HYLT SRL … www.hyltmed.ro”* (proiect UE, cod SMIS 329997).

## How it works

1. Descarcă pagina de cariere (`GET`) și găsește tab-urile WPBakery care au un panou HTML corespunzător.
2. Fiecare tab e un anunț de angajare: **MEDICI** și **Asistenti medicali** (la data verificării).
3. Tab-urile au ancore HTML reale (`id="1455600…"`), folosite ca URL unic per job:
   `https://hyltmed.ro/cariere/#1455600…`.
4. Citește data modificării paginii din API-ul WordPress al site-ului (`GET /wp-json/wp/v2/pages?slug=cariere`)
   și o raportează, dar nu o folosește ca filtru.
5. Nu colectează date personale: formularul miniCRM și CV-urile nu sunt citite.
6. Afișează joburile în format peviitor; le trimite doar cu `--upload`.

> **Excepție aprobată de coordonator (2026-11-28):** pagina nu are URL separat per job și nici
> `datePosted` / `validThrough` — anunțurile sunt fișe de post permanente, refolosite la fiecare
> angajare. Regula celor 180 de zile nu se aplică; pagina era nemodificată din `2024-02-27` la
> data verificării.

## Run

```
python scraper.py            # dry run - nimic nu se trimite
python scraper.py --upload   # trimite joburile către peviitor
```

## Tests

```
python -m unittest discover tests -v
```

No external dependencies - Python 3 standard library only.
