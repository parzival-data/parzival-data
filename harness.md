# Mon harness pour agents IA

[← Ma page](https://github.com/parzival-data) · [Mon second harness : la recherche de failles](#un-second-harness-pour-la-recherche-de-failles)

**L’agent travaille, des programmes contrôlent, je décide.**

Un modèle de langage sait écrire du code. Il sait aussi oublier une consigne, sortir de son sujet ou annoncer qu’il a fini trop tôt. Un harness, c’est tout ce qu’on met autour de lui pour en faire un agent fiable.

Dans le mien, les garde-fous ne sont pas des phrases dans une consigne. Ce sont des **programmes déterministes**, sans IA : la même situation donne toujours la même réponse, et l’agent ne peut pas les convaincre.

## La sécurité d’abord

Un agent qui lit tout peut tout mélanger, ou sortir ce qui devait rester privé. Je pars donc de l’inverse : **fermé par défaut**.

- **Chacun chez soi.** Un agent n’ouvre que son projet et ce que je lui ai ouvert. Il ne se promène pas dans mes autres fichiers ni dans les notes de mes autres projets.
- **Des liens, là où je les ouvre.** Certains projets se complètent. Je peux laisser un agent lire un autre projet, et seulement celui-là. Plus tard, des agents de projets différents pourront aussi échanger des idées, après un accord.
- **Un accès se demande.** S’il lui manque quelque chose, il pose la question, et c’est moi qui réponds.
- **Rien ne sort seul.** Son travail est contrôlé et relu, puis j’accepte ou non.

Aucune barrière n’est parfaite. Celle-ci réduit ce qu’un agent peut lire ou abîmer, et je garde la dernière décision.

## Le trajet d’un travail

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="images/harness-etroit.svg">
    <img src="images/harness.svg" width="100%" alt="Ma demande part vers un agent enfermé dans son projet par access-control ; un lien ouvert lui laisse lire un second projet, un troisième reste fermé. Un autre accès se demande, et je réponds. notes-reminder lui fait tenir les notes à jour. agent-runner sort ensuite le travail : contrôles sur une copie neuve, relecture par un agent neuf, puis mon oui ou mon non. Un oui envoie le travail. Plus tard, un orchestrateur répartira les tâches et une page montrera tout.">
  </picture>
</p>

1. **Je demande.** L’agent reçoit l’état du projet et travaille dans un espace fermé.
2. **Il travaille enfermé.** Il voit son projet et ceux que je lui ai ouverts. S’il lui manque un accès, il le demande, et c’est moi qui réponds.
3. **Il laisse des notes à jour.** S’il a changé des fichiers sans toucher aux notes, un programme le renvoie une fois vérifier.
4. **Son travail est contrôlé.** Les contrôles du projet tournent sur une copie neuve. Les fichiers de contrôle protégés y reprennent leur version d’avant : l’agent n’assouplit pas ses propres tests.
5. **Il est relu.** Un agent neuf, qui n’a rien écrit, compare le résultat à la demande. Son avis m’aide, il ne décide pas.
6. **Je dis oui ou non.** Ce qui part est exactement ce qui a été contrôlé, relu et accepté.

## Les briques

| Brique | Ce qu’elle fait | État |
| --- | --- | --- |
| `access-control` | Enferme chaque agent dans son projet, avec les liens que j’ouvre | En service |
| `agent-runner` | Sort le travail, le contrôle, le fait relire, me le propose | En service |
| `notes-reminder` | Fait tenir à jour les notes du projet | En service |
| Orchestrateur | Répartira les tâches, et laissera des agents se parler | Conçu, pas codé |
| Page de suivi | Montrera tous les travaux au même endroit | Maquette |
| Modèles ouverts | Feront le gros du travail sur ma machine | Choisis, pas reliés |

Les trois briques en service sont écrites en Rust.

## Ce qui le distingue

- **Plusieurs fournisseurs, les mêmes règles.** Je n’ai trouvé nulle part, tel quel, des agents de plusieurs fournisseurs enfermés selon les droits de chaque projet. C’est ce que je construis. Les vrais travaux sont faits avec un seul pour l’instant.
- **Une règle prouvée.** La règle des accès est démontrée par **vérification formelle**, avec Dafny, un langage de preuve. Le programme est ensuite comparé à cette règle sur des milliers de cas tirés au hasard. Le programme entier, lui, est testé, pas prouvé.
- **Des choix mesurés.** Avant de construire une équipe d’agents, j’ai comparé trois façons de faire : un agent seul, un agent relu, une équipe. 180 essais, sur 20 tâches inventées, avec un modèle ouvert et une règle de décision écrite d’avance. Face à l’agent seul, l’équipe n’a montré aucun gain prouvé et coûtait 1,5 fois plus par réussite. Je garde donc un seul agent par défaut.
- **Moins de pièces.** Je reprends ce qui existe quand c’est bon. Chaque brique doit servir sur un vrai projet avant la suivante.

## Où j’en suis

Commencé fin décembre 2026. Les premiers vrais travaux sont passés par le harness début janvier 2027. Il tourne sous Linux et sous Windows avec WSL ; le Mac vient ensuite.

Le code est privé pour l’instant.

Ce projet fait suite à [Mémoire IA](https://github.com/parzival-data/memoire-ia), arrêté après mesure.

---

## Un second harness, pour la recherche de failles

**L’IA propose, le code vérifie, un humain décide.**

Le même principe, dans un projet à part : chercher des failles de manière autonome dans du code open source, pour le bug bounty responsable. Commencé en janvier 2027.

L’idée est née d’un cas réel, avant ce projet. Après une vérification formelle de la règle centrale de mon programme, j’ai testé une bibliothèque logicielle qu’il utilisait, et j’y ai découvert une faille. Le harness lui-même **n’a encore cherché ni trouvé aucune faille vu qu'il est en construction et qu'il demande des LLM abliterated (donc de la puissance de calcul 💵 💵)**.

L’IA produit facilement des rapports de failles convaincants mais faux. Ils font perdre du temps aux mainteneurs, et des programmes ont suspendu leurs primes à cause d’eux. Ce qui est rare, ce n’est pas l’idée de faille, c’est la preuve. Ici, une hypothèse sans preuve reproductible est rejetée, avec la raison, et le nombre d’envois est volontairement plafonné.

**Fait**

- Un cœur en Rust, avec une base SQLite, qui suit chaque hypothèse de sa création à son classement et tient le journal des actions.
- Des budgets stricts et une validation humaine obligatoire : l’outil n’envoie jamais rien lui-même.
- La vérification des preuves citées et la détection des doublons avec des rapports publics.
- Des machines virtuelles jetables (QEMU/KVM), sans réseau et aux ressources limitées, essayées avec une application anodine.
- Un tableau de bord des indicateurs, une installation automatisée sur serveur Linux, et des tests automatiques sous Linux et Windows.
- Une étude statistique, en Python, de milliers de rapports et d’avis de sécurité déjà publics, validée dans le temps et comparée à des méthodes simples.

**En cours.** La relecture complète du code et des tests renforcés : entrées aléatoires, accès simultanés, coupures, code abîmé exprès pour vérifier que les tests le détectent. Des essais d’installation d’applications réelles dans les machines isolées.

**Prévu.** La validation automatique des résultats, avec une contre-vérification indépendante. Une évaluation à l’aveugle sur des failles publiques déjà corrigées. Puis des agents de recherche spécialisés et de premières recherches encadrées.

**Mes engagements.** Des tests uniquement en local, sur mes propres installations. Le respect du périmètre et des règles de chaque programme. Une relecture humaine avant tout envoi, et une divulgation responsable. Un usage de l’IA assumé et déclaré.

<sub>La méthode détaillée n’est pas publiée.</sub>
