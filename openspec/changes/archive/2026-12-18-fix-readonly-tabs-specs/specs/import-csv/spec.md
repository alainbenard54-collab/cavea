## ADDED Requirements

### Requirement: Import interdit en lecture seule
En lecture seule (SyncReadOnly, verrou détenu par un autre appareil), l'application SHALL
n'offrir aucun moyen d'écrire des bouteilles en base par import, quel que soit le chemin :
import d'un fichier CSV depuis l'onglet Données, boutons d'import de l'écran de cave vide,
import des données exemple. L'interdiction vaut sur toutes les plateformes.

#### Scenario: Onglet Données en lecture seule
- **WHEN** l'utilisateur ouvre l'onglet Données en SyncReadOnly
- **THEN** la section Import n'affiche qu'un message indiquant que l'import est indisponible car la cave est verrouillée par un autre appareil, sans sélecteur de fichier ni bouton d'import

#### Scenario: Cave vide en lecture seule
- **WHEN** la cave est vide et l'application est en SyncReadOnly
- **THEN** l'écran Stock n'affiche ni bouton "Importer mes données" ni bouton "Importer les données exemple"

#### Scenario: Retour en mode écriture
- **WHEN** l'application quitte la lecture seule et repasse en mode écriture
- **THEN** les chemins d'import redeviennent disponibles
