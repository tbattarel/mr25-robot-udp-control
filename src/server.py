#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
-----------------------------------------------------------------------------------
Fichier     : robot_main_server.py
Description : Serveur UDP pour robot MR25. Gère la communication et
              l'intelligence autonome (suivi de mur/esquive).
Auteur      : Tao Battarel & Co-auteur (anonymisé)
Date        : 19/01/2026
-----------------------------------------------------------------------------------
"""

import socket
import sys, os
import json
from threading import Thread
import time
import MR25

sys.path.append(os.path.abspath(".."))

# Configuration Réseau
BIND_IP = os.getenv("ROBOT_BIND_IP", "0.0.0.0")
PORT = int(os.getenv("ROBOT_PORT", "8888"))
BUFFER_SIZE = 1024


class CerveauAutonome(Thread):
    """
    Thread de pilotage en tâche de fond.
    Gère la boucle capteurs -> décision -> moteurs.
    """

    def __init__(self):
        """Init des variables d'état et des constantes de pilotage."""
        super().__init__()
        self.en_marche = True
        self.mode_auto = False

        # --- PARAMÈTRES DE PERFORMANCE  ---
        self.vitesse_max = 100  # Sera mis à jour par le client
        self.distance_max_vue = 255  # Distance max considérée pour le lissage
        self.agressivite_virage = 1.5  # Gain proportionnel
        self.seuil_esquive_critique = 95
        self.vitesse_mini_roue = 35  # Maintien de couple minimum
        self.force_corde_gauche = 50  # Biais pour longer à gauche

        # Historique pour debug
        self.historique = []
        self.action_actuelle = "STOP"
        self.temps_debut_action = 0

    def _appliquer_et_enregistrer(self, action, v_gauche, v_droite):
        """
        Envoie les commandes aux moteurs.
        Clamp les valeurs (0-100) et log les changements d'action significatifs.
        """
        # Sécurité bornes moteurs
        v_gauche = max(0, min(100, v_gauche))
        v_droite = max(0, min(100, v_droite))

        MR25.motorLeft(1 if v_gauche >= 0 else -1, abs(int(v_gauche)))
        MR25.motorRight(1 if v_droite >= 0 else -1, abs(int(v_droite)))

        # Logique d'historique (évite le spam si l'action est la même)
        if action != self.action_actuelle:
            duree = time.time() - self.temps_debut_action
            if self.action_actuelle != "STOP" and duree > 0.05:
                v_moyenne = int((v_gauche + v_droite) / 2)
                self.historique.append({"cmd": self.action_actuelle, "vit": v_moyenne, "t": duree})

                # Nettoyage buffer si trop gros
                if len(self.historique) > 1000:
                    self.historique.pop(0)

            self.action_actuelle = action
            self.temps_debut_action = time.time()
            print(self.historique)

    def run(self):
        """
        Boucle principale.
        Priorités : 1. Esquive d'urgence / 2. Suivi de trajectoire.
        """
        print("Démarré")
        while self.en_marche:
            try:
                if self.mode_auto:
                    d = MR25.proxSensorAll()
                    # Normalisation des valeurs capteurs
                    s = [min(val if val != 255 else self.distance_max_vue, self.distance_max_vue) for val in d]

                    # 1. ANALYSE CARTOGRAPHIQUE
                    espace_gauche = (s[0] * 2.0) + s[1]
                    espace_droit = (s[4] * 2.0) + s[3]

                    # 2. ESQUIVE (Prioritaire)
                    if s[2] < self.seuil_esquive_critique:
                        print("ESQUIVE")
                        if espace_gauche > espace_droit:
                            # Pivot gauche
                            self._appliquer_et_enregistrer("ESQUIVE_G", 0, 100)
                        else:
                            # Pivot droit
                            self._appliquer_et_enregistrer("ESQUIVE_D", 100, 0)

                    # 3. PILOTAGE (Suivi de mur)
                    else:
                        print("PILOTE")
                        # Calcul erreur (-1.0 à 1.0)
                        diff = (espace_droit - (espace_gauche + self.force_corde_gauche)) / (
                                    self.distance_max_vue * 3.0)

                        if abs(diff) < 0.05:
                            # Tout droit à la vitesse demandée
                            self._appliquer_et_enregistrer("FULL_SPEED", self.vitesse_max, self.vitesse_max)
                        else:
                            # Correction trajectoire
                            facteur_proximite = 1.0 + (self.distance_max_vue - s[2]) / self.distance_max_vue
                            correction = diff * self.agressivite_virage * facteur_proximite

                            if correction > 0:  # Droite
                                v_d = max(self.vitesse_mini_roue, self.vitesse_max * (1.0 - abs(correction)))
                                self._appliquer_et_enregistrer("RACE_DROITE", self.vitesse_max, v_d)
                            else:  # Gauche
                                v_g = max(self.vitesse_mini_roue, self.vitesse_max * (1.0 - abs(correction)))
                                self._appliquer_et_enregistrer("RACE_GAUCHE", v_g, self.vitesse_max)

                    time.sleep(0.01)

                else:
                    # Repos quand pas en mode auto
                    time.sleep(0.1)

            except Exception as e:
                print(f"Erreur run: {e}")
                time.sleep(0.1)

    def activer_auto(self, etat, vitesse_consigne):
        """Active/Désactive le mode course et applique la vitesse du slider."""
        self.mode_auto = etat
        if etat:
            # On récupère la vitesse envoyée par le client
            self.vitesse_max = int(vitesse_consigne)
            self.historique.clear()
            self.temps_debut_action = time.time()
            print(f"MODE AUTO ACTIF (Vitesse max: {self.vitesse_max}%)")
        else:
            self.action_actuelle = "STOP"
            MR25.stop()

    def arreter(self):
        """Signal d'arrêt propre pour le thread."""
        self.en_marche = False


class Reception:
    """Gestion des commandes entrantes (JSON)."""

    def __init__(self, cerveau):
        self.cerveau = cerveau

    def executer_commande(self, donnees_json):
        """
        Traite le paquet JSON.
        Récupère 'vitesse' (int) et 'commande' (str).
        """
        cmd = donnees_json.get("commande", "STOP")
        # On cast en int car le slider peut envoyer des float
        try:
            vitesse = int(donnees_json.get("vitesse", 100))
        except ValueError:
            vitesse = 100

        if cmd == "AUTO_ON":
            self.cerveau.activer_auto(True, vitesse)
        elif cmd == "AUTO_OFF":
            self.cerveau.activer_auto(False, 0)

        elif cmd in ["AVANCE", "RECULE", "GAUCHE", "DROITE", "STOP"]:
            # Sécurité : le manuel coupe l'auto
            self.cerveau.mode_auto = False

            if cmd == "AVANCE":
                MR25.forward(vitesse)
            elif cmd == "RECULE":
                MR25.back(vitesse)
            elif cmd == "DROITE":
                MR25.turnRight(vitesse)
            elif cmd == "GAUCHE":
                MR25.turnLeft(vitesse)
            elif cmd == "STOP":
                MR25.stop()


def demarrer_serveur():
    """Init socket UDP et boucle d'écoute principale."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((BIND_IP, PORT))

    cerveau = CerveauAutonome()
    cerveau.start()

    pilote = Reception(cerveau)
    print(f"Serveur Robot Race prêt sur {BIND_IP}:{PORT}")

    serveur_actif = True

    try:
        # Boucle contrôlée par variable
        while serveur_actif:
            data, _ = sock.recvfrom(BUFFER_SIZE)
            try:
                msg = json.loads(data.decode('utf-8'))
                pilote.executer_commande(msg)

                if msg.get("commande") == "EXIT":
                    serveur_actif = False
            except:
                pass

    finally:
        # Extinction propre
        cerveau.arreter()
        cerveau.join()
        MR25.stop()
        sock.close()


if __name__ == "__main__":
    demarrer_serveur()