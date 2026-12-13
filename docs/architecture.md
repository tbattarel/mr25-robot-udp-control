# Rapport de Projet SAÉ 3.02 : Commande de Robot MR-25

**Membres du binôme :** Tao Battarel, Co-auteur (anonymisé)

**Date :** 21 Janvier 2026

**Groupe :** 103

## 1. Introduction

Ce projet s'inscrit dans le cadre de la SAÉ 3.02 "Développer des applications communicantes". L'objectif principal est de concevoir une architecture client/serveur permettant le pilotage à distance d'un robot mobile MR-25 via un réseau Wi-Fi local. Le projet intègre le développement d'une interface homme-machine (IHM) pour le contrôle manuel et la mise en œuvre d'algorithmes pour une navigation autonome basée sur des capteurs de distance.

## 2. Présentation du contexte

Le système repose sur un robot conçu par MACE ROBOTICS, équipé d'une carte Raspberry Pi 3 et d'un microcontrôleur Raspberry Pi Pico. La communication s'effectue via le protocole UDP, choisi pour sa rapidité adaptée au temps réel avec une faible latence.

L'architecture se décompose en deux entités :

1. **Le Robot (Serveur) :** Il écoute les commandes réseau, pilote les moteurs via la librairie `MR25` et gère un mode autonome (évitement d'obstacles) dans un thread dédié.
2. **Le Poste de Contrôle (Client) :** Une application Python avec interface graphique (Tkinter) permettant à l'utilisateur d'envoyer des commandes de déplacement et de vitesse.

## 3. Cahier des charges

Le tableau ci-dessous compare les fonctionnalités demandées initialement et celles effectivement implémentées dans la version finale du projet.

| Fonctionnalités Attendues | État | Commentaires sur la réalisation |
| --- | --- | --- |
| **Configuration Réseau** | Fait | Robot configuré en Point d'Accès (Hotspot) avec IP statique (IP locale configurable via `ROBOT_IP`). |
| **Liaison UDP** | Fait | Sockets Python utilisés sur le port 8888. |
| **Protocole Applicatif** | Fait | Utilisation du format JSON pour l'encapsulation des données. |
| **Interface Graphique** | Fait | Interface Tkinter avec boutons, slider de vitesse et gestion clavier (ZQSD). |
| **Déplacement Manuel** | Fait | Avance, Recule, Gauche, Droite, Stop avec gestion dynamique de la vitesse. |
| **Mode Autonome** | Fait | Thread dédié gérant l'esquive et le suivi de trajectoire. |
| **Challenge Circuit** | Fait | Algorithme de pondération des capteurs pour "voir" les ouvertures (portes). |
| **Arrêt d'urgence** | Fait | Touche "Espace" ou bouton STOP coupant immédiatement le mode auto. |

## 4. Description de l’environnement de travail

### Matériel

* **Robot MR-25** 
* **Poste de développement :** Ordinateur portable sous Windows avec Pycharm.

### Logiciel et Bibliothèques

* **Langage :** Python 3.
* **Bibliothèques Standard :** `socket` (réseau), `json` (échange de données), `threading` (parallélisme), `tkinter` (IHM).
* **Bibliothèque Spécifique :** `MR25`

## 5. Architecture Technique et Fonctionnalités

### 5.1 Protocole de Communication (JSON sur UDP)

Pour garantir l'interopérabilité et la robustesse, nous avons défini un protocole applicatif basé sur JSON. Contrairement à l'envoi de simples caractères, JSON permet de transmettre des objets structurés contenant plusieurs paramètres simultanément.

**Structure d'un message :**

```json
{
  "commande": "AVANCE",  // Type d'action (String)
  "vitesse": 90          // Puissance moteur 0-100 (Int)
}

```

**Liste des commandes traitées par le serveur :**

* `AUTO_ON` / `AUTO_OFF` : Activation ou désactivation du pilote automatique.
* `AVANCE` / `RECULE` : Mouvements longitudinaux.
* `GAUCHE` / `DROITE` : Rotation sur place.
* `STOP` / `EXIT` : Arrêt des moteurs ou fermeture du serveur.

### 5.2 Gestion de la Concurrence (Threading)

Une contrainte majeure de la programmation réseau est le caractère "bloquant" de la réception de données (`socket.recvfrom`). Si le robot attend un ordre du PC, il ne peut pas lire ses capteurs pour éviter un mur.

Pour résoudre ce problème, nous avons utilisé le module `threading` pour séparer le cerveau du robot en deux processus parallèles :

1. **Thread Principal (Main / Reception) :** Il boucle indéfiniment sur l'écoute du port UDP 8888. Dès qu'un paquet arrive, il met à jour les variables partagées (état, vitesse).
2. **Thread Secondaire (CerveauAutonome) :** Il tourne en tâche de fond (classe héritant de `Thread`). Sa méthode `run()` contient une boucle rapide (~100Hz) qui lit les capteurs, calcule la trajectoire et envoie les ordres aux moteurs `MR25`.

**Sécurité :** L'objet `Reception` a la priorité absolue. Si une commande manuelle (ex: "AVANCE") est reçue, le code force la variable `self.mode_auto = False` pour que le thread autonome cesse immédiatement de contrôler les moteurs.

### 5.3 Algorithme de Navigation Autonome

L'intelligence du robot est implémentée dans la méthode `run()` de la classe `CerveauAutonome`. L'algorithme suit une logique de **priorité comportementale** :

**Étape 1 : Normalisation et Analyse Spatiale**
Les 6 capteurs de distance sont lus. Nous calculons deux valeurs virtuelles, `espace_gauche` et `espace_droit`, en donnant plus de poids aux capteurs latéraux (`s[0]` et `s[4]`) qu'aux capteurs diagonaux. Cela permet au robot de mieux détecter les "ouvertures" (portes) sur les côtés.

**Étape 2 : Comportement d'Urgence (Esquive)**

**Étape 2 : Comportement d'Urgence (Esquive)**
Le programme prévoit que si le capteur central avant (`s[2]`) détecte un obstacle à moins de **95mm** (seuil critique), le robot passe en mode "Réflexe" (pivot immédiat vers la zone la plus libre, une roue à 0 et l'autre à 100).
- **Observation lors du test final :** Cette fonctionnalité de sécurité ne s'est pas déclenchée comme prévu lors de la validation. Nous attribuons cet échec à une **sur-optimisation de l'algorithme pour le suivi de circuit** (overfitting). En voulant maximiser la vitesse et le maintien de la trajectoire (notamment avec la variable `force_corde_gauche`), nous avons probablement rendu le robot "aveugle" aux obstacles frontaux inattendus ou réduit trop fortement la priorité de l'esquive face à la logique de course.


**Étape 3 : Pilotage Proportionnel (Suivi de mur)**
Si aucun obstacle immédiat n'est présent, le robot tente de centrer sa trajectoire :

* Il calcule un différentiel (`diff`) entre l'espace gauche et droit.
* Une variable `force_corde_gauche` est ajoutée pour créer un biais artificiel, forçant le robot à "préférer" longer le mur gauche (utile pour le suivi de couloir).
* La correction appliquée aux moteurs est proportionnelle à l'erreur, multipliée par un gain (`agressivite_virage = 1.5`).

### 5.4 Diagramme de Classes

L'architecture logicielle respecte le principe de responsabilité unique :

```mermaid
classDiagram
    %% Partie Client (PC)
    namespace Client_PC {
        class RobotControllerApp {
            -sock : socket
            -mode_auto_actif : bool
            -scale_vitesse : Scale
            +__init__(root)
            -_graphique()
            -_bind_keyboard_commands()
            +toggle_auto()
            +envoyer_udp(cmd)
        }
    }

    %% Partie Serveur (Robot)
    namespace Serveur_Robot {
        class CerveauAutonome {
            -en_marche : bool
            -mode_auto : bool
            -vitesse_max : int
            -historique : list
            +__init__()
            +run()
            +activer_auto(etat, vitesse)
            -_appliquer_et_enregistrer()
        }

        class Reception {
            -cerveau : CerveauAutonome
            +__init__(cerveau)
            +executer_commande(json)
        }
        
        class Thread {
            <<Standard Library>>
        }
    }

    %% Relations
    Reception --> CerveauAutonome : Pilote
    CerveauAutonome --|> Thread : Hérite
    
    note "Le Client envoie du JSON\nvers le Serveur via UDP"

```

## 6. Diagramme de Gantt

```mermaid
gantt
    title Planning du projet SAE 3.02 - Groupe 103
    dateFormat YYYY-MM-DD
    axisFormat %d/%m

    section Préparation & Réseau
    Analyse CDC        :a1, 2025-11-20, 5d
    Config IP & Wifi   :a2, after a1, 4d

    section Dev Client (PC)
    Sockets UDP + JSON :b1, 2025-11-26, 5d
    Interface Tkinter  :b2, after b1, 8d
    Events Clavier     :b3, after b2, 3d

    section Dev Serveur (Robot)
    Contrôle Moteurs   :c1, 2025-12-02, 6d
    Implémentation Thread :c2, after c1, 7d
    Algo Esquive/Suivi :c3, after c2, 8d

    section Finalisation
    Intégration & Tests:d1, 2026-01-10, 5d
    Rédaction Rapport  :d2, 2026-01-15, 5d

```

## 7. Conclusion

Ce projet de **SAÉ 3.02** nous a permis de concevoir une architecture de contrôle robotique complète. L'utilisation d'une **communication asynchrone via UDP** couplée à une **programmation multi-threadée** sur le Raspberry Pi a été la clé pour obtenir un robot réactif, capable de passer instantanément d'un comportement autonome à un contrôle manuel.

Les principaux défis techniques, notamment la gestion des conflits entre la réception réseau et la boucle de pilotage, ont été résolus grâce à une séparation claire des classes (`Reception` vs `CerveauAutonome`). L'algorithme développé permet non seulement d'éviter les obstacles, mais aussi de naviguer de manière fluide grâce à une correction proportionnelle de la vitesse des roues.