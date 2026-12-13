# Pilotage Client/Serveur UDP & Navigation Autonome — Robot MR-25

Architecture client/serveur Python sur **UDP/JSON** pour le pilotage temps réel et la navigation autonome d'un robot mobile **MACE Robotics MR-25** (Raspberry Pi 3 + Raspberry Pi Pico).

## Architecture technique et concepts mis en œuvre

- **Communication réseau temps réel (`UDP` + `JSON`)** : échanges asynchrones à faible latence via sockets `AF_INET` / `SOCK_DGRAM` (`ROBOT_IP`, `ROBOT_PORT` configurables par variables d'environnement). Protocole applicatif JSON supportant les ordres `AUTO_ON`, `AUTO_OFF`, `AVANCE`, `RECULE`, `GAUCHE`, `DROITE`, `STOP` et `EXIT` avec consigne de vitesse (`0–100 %`).
- **Interface matériel / liaison série** : côté robot, les commandes haut niveau s'appuient sur l'API constructeur `MR25` (liaison série `pyserial` vers le Raspberry Pi Pico pilotant les moteurs CC avec encodeurs magnétiques, les 5 capteurs laser Time-of-Flight `VL6180X`, le buzzer et le moniteur batterie I2C `INA219`).
- **Concurrence multi-threadée (`threading`)** :
  - Thread principal (`Reception`) : écoute UDP non bloquante des ordres opérateur, avec **préemption prioritaire** du contrôle manuel sur le mode autonome.
  - Thread embarqué (`CerveauAutonome`) : boucle d'asservissement à ~100 Hz (`time.sleep(0.01)`) effectuant l'acquisition des 5 capteurs ToF, le calcul de trajectoire et l'envoi des consignes différentielles aux roues gauche/droite.
- **Algorithme de suivi de mur & évitement** :
  - Pondération spatiale asymétrique des capteurs latéraux et diagonaux (`espace_gauche`, `espace_droit`) pour détecter les ouvertures dans un circuit.
  - Commande proportionnelle différentielle intégrant un facteur d'anticipation de proximité frontale (`s[2]`) et un seuil critique d'esquive (`95 mm`).
- **IHM opérateur (`Tkinter`)** : interface graphique permettant le réglage dynamique de la puissance, l'activation du mode autonome, le pilotage au clavier (`ZQSD` / flèches) et l'arrêt d'urgence (`Espace`).

> **Note sur les dépendances matérielles :** les bibliothèques constructeur `MR25` et `INA219` installées sur l'image système du robot ne sont pas redistribuées dans ce dépôt.

## Arborescence

```text
mr25-robot-udp-control/
├── src/
│   ├── client.py           # IHM Tkinter et émetteur de commandes UDP/JSON
│   └── server.py           # Serveur UDP multi-threadé + navigation autonome (CerveauAutonome)
├── tests/
│   ├── test_buzzer.py      # Script de test fréquentiel du buzzer embarqué
│   └── test_motors.py      # Rampe de test des actionneurs gauche/droite
├── docs/
│   └── architecture.md     # Dossier d'architecture (diagramme de classes, Gantt, bilan critique)
├── requirements.txt        # Dépendance pyserial
└── .gitignore
```

## Exécution

### 1. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 2. Lancer le serveur sur le robot (Raspberry Pi 3 avec `MR25` dans le `PYTHONPATH`)

```bash
export ROBOT_BIND_IP=0.0.0.0
export ROBOT_PORT=8888
python3 src/server.py
```

### 3. Lancer l'IHM cliente sur le poste de contrôle

```bash
export ROBOT_IP=192.168.4.1   # Adresse IP locale du robot
export ROBOT_PORT=8888
python src/client.py
```
