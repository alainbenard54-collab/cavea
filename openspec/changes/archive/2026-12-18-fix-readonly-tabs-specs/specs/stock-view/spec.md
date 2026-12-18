## MODIFIED Requirements

### Requirement: Affichage de la liste des bouteilles en stock
L'application SHALL afficher la liste de toutes les bouteilles dont `date_sortie` est NULL ou vide, via un stream réactif. La liste SHALL se mettre à jour automatiquement en cas de modification de la base. Quand le filtre maturité est actif, la liste SHALL être triée par urgence au lieu du tri par colonne. Quand la cave est vide, les boutons d'import proposés par l'écran SHALL être absents en lecture seule (SyncReadOnly).

#### Scenario: Affichage initial
- **WHEN** l'utilisateur ouvre l'écran stock
- **THEN** la liste affiche toutes les bouteilles en stock triées par domaine puis millésime

#### Scenario: Base vide
- **WHEN** aucune bouteille n'est en stock, aucun filtre n'est actif et l'application n'est pas en lecture seule
- **THEN** un message "Aucune bouteille en stock" est affiché avec un bouton d'accès à l'import CSV ("Importer mes données") et, si l'URL des données exemple est configurée, un bouton "Importer les données exemple"

#### Scenario: Base vide en lecture seule
- **WHEN** aucune bouteille n'est en stock et l'application est en SyncReadOnly
- **THEN** seul le message "Aucune bouteille en stock" est affiché : ni bouton d'import CSV, ni bouton de données exemple

#### Scenario: Mise à jour réactive
- **WHEN** une bouteille est ajoutée ou consommée en base
- **THEN** la liste se met à jour sans rechargement manuel
