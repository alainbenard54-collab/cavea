## MODIFIED Requirements

### Requirement: Layout adaptatif
L'application SHALL choisir sa barre de navigation principale d'abord selon la plateforme,
puis selon la largeur : sur Android (écran présumé petit), toujours en bas de l'écran,
quelles que soient la largeur et l'orientation ; sur desktop Windows et Linux, une barre
latérale à gauche dès 600 px de large, en bas de l'écran en dessous. Les deux barres
donnent accès aux mêmes onglets.

#### Scenario: Affichage desktop
- **WHEN** l'application tourne sous Windows ou Linux et la fenêtre fait au moins 600 px de large
- **THEN** une barre de navigation latérale est visible sur le côté gauche, et aucune barre de navigation n'est affichée en bas

#### Scenario: Affichage mobile
- **WHEN** l'application tourne sous Windows ou Linux et la fenêtre fait moins de 600 px de large
- **THEN** la barre de navigation est affichée en bas de l'écran, et aucune barre latérale n'est visible

#### Scenario: Android en portrait
- **WHEN** l'application tourne sous Android en orientation portrait
- **THEN** la barre de navigation est affichée en bas de l'écran

#### Scenario: Android en paysage
- **WHEN** l'application tourne sous Android en orientation paysage, avec une largeur d'écran d'au moins 600 dp
- **THEN** la barre de navigation reste affichée en bas de l'écran, et aucune barre latérale n'est visible

#### Scenario: Seuil tableau vs liste
- **WHEN** la largeur disponible du contenu (hors barre de navigation latérale) est ≥ 640px
- **THEN** le tableau desktop est affiché ; en dessous, la liste mobile est affichée (mesuré via LayoutBuilder)
