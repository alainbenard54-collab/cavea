---
paths:
  - "lib/**"
  - "test/**"
  - "docs/sample/**"
---

<!-- Règle issue de la scission de CLAUDE.md (trace complète : .claude/CLAUDE.md.initial). -->

## Modèle de données

Table unique `bouteilles`. Une ligne = une bouteille physique.

Champs principaux : `id` (UUID), `domaine`, `appellation`, `millesime`, `couleur`, `cru`, `contenance`, `emplacement`, `date_entree`, `date_sortie`, `prix_achat`, `garde_min`, `garde_max`, `commentaire_entree`, `note_degus`, `commentaire_degus`, `fournisseur_nom`, `fournisseur_infos`, `producteur`, `updated_at`.

**Règles métier :**
- `date_sortie` vide → bouteille en stock
- `date_sortie` renseignée → bouteille consommée / sortie
- Déplacer une bouteille = mettre à jour `emplacement` — ce n'est **pas** une sortie
- `emplacement` est une hiérarchie validée : `Niveau1` ou `Niveau1 > Niveau2 > Niveau3`. Chaque niveau : lettres (accentuées comprises), chiffres, espaces internes, underscore `_`, tiret `-` ; doit commencer par un caractère alphanumérique. Séparateur : ` > ` (espace-chevron-espace). Validé par le `EmplacementValidator` partagé (`lib/shared/emplacement_validator.dart`), utilisé par le formulaire Déplacer (unitaire + lot), l'édition de bouteille, l'ajout en lot et l'import CSV.
- Maturité calculée à l'exécution : `millesime + garde_min/max` comparé à `DateTime.now().year`
- Niveaux de maturité : `tropJeune` (bleu) / `optimal` (vert) / `aBoireUrgent` (rouge) / `sansDonnee` (gris)
- Au sein de chaque niveau de maturité, tri d'urgence = `age - gardeMax` décroissant (plus élevé = plus en retard)

**Règles de protection des champs — déterminantes pour les formulaires d'édition :**

Ces champs ne doivent **jamais** apparaître dans un formulaire d'édition générique. Ils ne sont modifiables que par des actions dédiées :

| Champ | Protégé par |
|---|---|
| `id` | Jamais modifiable (clé primaire) |
| `updated_at` | Géré automatiquement par l'application |
| `date_sortie` | Uniquement via l'action « Consommer » |
| `note_degus` | Uniquement via l'action « Consommer » |
| `commentaire_degus` | Uniquement via l'action « Consommer » |

Tous les autres champs sont modifiables dans le formulaire d'édition complète d'une bouteille (fonctionnalité V1, pas MVP).

---

## Données exemple (cave vide)

Quand la cave est vide (sans filtre actif), l'état vide affiche deux boutons :
1. **"Importer les données exemple"** (FilledButton, principal) — télécharge et importe un CSV exemple depuis une URL publique (GitHub Pages). URL configurée via `dart-defines.json` : `SAMPLE_DATA_URL_FR` et `SAMPLE_DATA_URL_EN`. Si l'URL n'est pas configurée (`String.fromEnvironment` vide), seul le bouton CSV personnel est affiché.
2. **"Importer mes données"** (OutlinedButton) — navigue vers l'onglet `…` (Import/Export)

Fichier sample : `docs/sample/cavea_sample_fr.csv` et `docs/sample/cavea_sample_en.csv` — publiés sur `https://cavea.abapps.fr/sample/`. La langue de l'URL est choisie d'après `Localizations.localeOf(context).languageCode`.

Service : `lib/features/import_csv/sample_data_service.dart` — `SampleDataService.isConfigured` (bool statique) pilote l'affichage du bouton.

## Réinitialisation de la base

Accessible depuis le menu `…` → Import/Export, section **"Zone de danger"** en bas de l'écran (invisible en mode lecture seule). Dialogue de confirmation avant suppression. Appelle `BouteilleDao.deleteAll()`.

Choix de placement : l'onglet `…` (Données) gère les *opérations sur les données* (import, export, reset) ; les Paramètres gèrent la *configuration* (chemin, mode, langue). La réinitialisation est sémantiquement une opération sur les données, pas un paramètre.
