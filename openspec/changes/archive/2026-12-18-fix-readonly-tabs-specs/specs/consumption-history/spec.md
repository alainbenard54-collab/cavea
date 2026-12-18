## MODIFIED Requirements

### Requirement: Onglet Historique dans la navigation principale
L'application SHALL afficher un onglet "Historique" (`Icons.history`, index 3) dans la
navigation principale (barre choisie selon « Layout adaptatif » de `stock-view`). Ordre :
Stock (0), Ajouter (1), Emplacements (2), Historique (3), Données (4), Paramètres (5). En
SyncReadOnly, l'Historique reste consultable, seul Ajouter est indisponible dans la
navigation, et l'import CSV reste interdit (voir `csv-export`).

#### Scenario: Onglet visible sur Windows
- **WHEN** l'app est ouverte sur Windows, dans une fenêtre d'au moins 600 px de large
- **THEN** la barre latérale affiche une entrée "Historique" avec `Icons.history` à l'index 3

#### Scenario: Onglet visible sur Linux
- **WHEN** l'app est ouverte sur Linux, dans une fenêtre d'au moins 600 px de large
- **THEN** la barre latérale affiche une entrée "Historique" avec `Icons.history` à l'index 3

#### Scenario: Onglet visible sur Android
- **WHEN** l'app est ouverte sur Android, en portrait ou en paysage
- **THEN** la barre du bas affiche une icône "Historique" à l'index 3

#### Scenario: Onglet accessible en lecture seule
- **WHEN** l'app est en SyncReadOnly
- **THEN** l'onglet Historique reste accessible (consultation possible, actions d'écriture désactivées), seul l'onglet Ajouter est indisponible dans la navigation, et aucun import CSV n'est possible : l'onglet Données reste ouvert pour l'export, mais sa section Import affiche seulement un message de verrou et la réinitialisation de la base y est masquée
