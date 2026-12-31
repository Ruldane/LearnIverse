# Learniverse — Construire un professeur IA international

**Cahier de conception et guide de réalisation pour GitHub Copilot** · Édition 1.0 · 31 décembre 2026  
Nom de travail. Le guide est en français. Écrire le code, les noms, les commentaires techniques, les tests, les ADR et les instructions du futur dépôt en anglais. Traduire les interfaces, les documents de cours et les messages destinés aux familles.

> **Résultat attendu.** Une famille importe une fiche photographiée. Un enfant interagit avec un professeur qu'il a choisi. Le professeur distingue la langue de la fiche du niveau en mathématiques, retrouve le programme pertinent, propose une manipulation, observe la réponse et adapte la suite. La famille imprime la séance. Un enseignant peut inspecter chaque objectif, sa source et la correction, puis publier une version à sa classe. Un adulte peut utiliser le même produit sans renseigner d'école.

Ce document est la spécification initiale. Il contient les modèles des fichiers à créer ultérieurement dans le dépôt. Les commandes `make`, outils de contrôle, tables, chemins et tests décrivent les cibles à implémenter. Aucun déploiement, résultat de benchmark, certificat de conformité ou catalogue national complet n'est présumé acquis.

## Sommaire

| Commencer par | Poursuivre avec |
|---|---|
| [01 · Premier message à Copilot](s01.md) | [13 · Contrats des modèles et prompts](s13.md) |
| [02 · Parcours et périmètre](s02.md) | [14 · Outils, mémoire et corrections](s14.md) |
| [03 · Architecture et responsabilités](s03.md) | [15 · Interfaces adaptatives](s15.md) |
| [04 · Carte du dépôt et dépendances](s04.md) | [16 · TP, voix, illustrations et PDF](s16.md) |
| [05 · Copilot, agents et skills](s05.md) | [17 · Familles, classes et créateurs](s17.md) |
| [06 · Qualité et petits diffs](s06.md) | [18 · Protection des données et sécurité](s18.md) |
| [07 · Données et migrations](s07.md) | [19 · Docker et environnement local](s19.md) |
| [08 · API, tâches et événements](s08.md) | [20 · Évaluation et tests](s20.md) |
| [09 · Programmes internationaux](s09.md) | [21 · Livraison, coût et exploitation](s21.md) |
| [10 · Sources et actualisation](s10.md) | [22 · Lots de réalisation](s22.md) |
| [11 · Import multimodal](s11.md) | [23 · Documentation vivante](s23.md) |
| [12 · RAG et construction du contexte](s12.md) | [24 · Références et recette finale](s24.md) |

### Accès direct aux décisions prioritaires

- [08B · Même catalogue pour MCP et le professeur](s08b.md)
- [13 · Clés Anthropic et OpenAI, routage et prompts](s13.md)
- [19 · Docker et nouveau PC](s19.md)
- [21A · Mémo individuel, parents et différenciation](s21a.md)
- [21B · Deep Agent et reprise des travaux longs](s21b.md)
- [21C · Orchestration de spécialistes à contexte isolé](s21c.md)

**Convention.** P0 désigne un invariant ou le premier parcours exploitable. P1 étend l'expérience à plusieurs modalités et contextes. P2 concerne les capacités nécessitant davantage de validation ou d'exploitation. Les seuils de performance, coût, durée et qualité sont des objectifs de départ à mesurer. La limite de 400 lignes de code est ferme dès le premier changement.
