## MODIFIED Requirements

### Requirement: Onglet Emplacements dans la navigation principale
L'application SHALL afficher un onglet "Emplacements" (`Icons.shelves`, index 2) dans la
navigation principale (barre choisie selon « Layout adaptatif » de `stock-view`). En
SyncReadOnly, l'onglet Emplacements reste consultable, seul Ajouter (index 1) est
indisponible dans la navigation, et l'import CSV reste interdit (voir `csv-export`).

#### Scenario: Onglet visible sur Windows
- **WHEN** l'app est ouverte sur Windows ou Linux (Mode 1 ou Mode 2), dans une fenêtre d'au moins 600 px de large
- **THEN** la barre latérale affiche une entrée "Emplacements" avec `Icons.shelves`

#### Scenario: Onglet visible sur Android
- **WHEN** l'app est ouverte sur Android (Mode 2 ou Mode 3), en portrait ou en paysage
- **THEN** la barre du bas affiche une icône "Emplacements"

#### Scenario: Onglet accessible en lecture seule
- **WHEN** l'app est en SyncReadOnly
- **THEN** l'onglet Emplacements reste accessible, seul l'onglet Ajouter est indisponible dans la navigation, et aucun import CSV n'est possible : l'onglet Données reste ouvert pour l'export, mais sa section Import affiche seulement un message de verrou et la réinitialisation de la base y est masquée

### Requirement: Widget unique avec navigation interne
L'écran Emplacements SHALL être implémenté comme un seul `ConsumerStatefulWidget`
(`LocationTreeScreen`) gérant toute la navigation en interne via `List<String> _path`,
sans `Navigator.push`. La barre de navigation principale (latérale ou du bas) reste
visible à tous les niveaux de l'arbre.

#### Scenario: Navigation sans couvrir le shell
- **WHEN** l'utilisateur descend dans l'arbre (Niveau1 → Niveau2 → liste bouteilles)
- **THEN** la barre de navigation principale affichée (latérale ou du bas, selon « Layout adaptatif » de `stock-view`) reste visible à tous les niveaux

#### Scenario: Données toujours fraîches
- **WHEN** l'utilisateur déplace ou consomme une bouteille depuis la liste d'un emplacement
- **THEN** les stats de l'arbre se mettent à jour en temps réel (stream drift reconstruit le nœud à chaque rebuild)
