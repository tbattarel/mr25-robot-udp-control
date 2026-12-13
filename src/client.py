#!/usr/bin/python
# -*- coding: utf-8 -*-
"""
-----------------------------------------------------------------------------------
Fichier     : robot_main_client.py
Description : Interface de contrôle (IHM) pour Robot MR25 via UDP.
              Permet le pilotage manuel et l'activation du mode autonome.
Auteur      : Tao Battarel & Co-auteur (anonymisé)
Date        : 19/01/2026
-----------------------------------------------------------------------------------
"""

import os
import socket
import json
import tkinter as tk
from tkinter import ttk

# --- Configuration ---
IP_ROBOT = os.getenv("ROBOT_IP", "192.168.4.1")
PORT_ROBOT = int(os.getenv("ROBOT_PORT", "8888"))


class RobotControllerApp:
    """
    Classe principale de l'IHM.
    Gère l'envoi UDP et l'état de l'interface (Manuel vs Auto).
    """

    def __init__(self, root):
        """Initialisation de la fenêtre, du socket et des widgets."""
        self.root = root
        self.root.title("Robot 103 - Groupe 2A1")
        self.root.geometry("450x650")
        self.root.configure(bg="#f0f0f0")

        # Init Réseau
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # État interne
        self.mode_auto_actif = False

        # Construction IHM
        self._graphique()
        self._bind_keyboard_commands()

    def _graphique(self):
        """Construction de tous les éléments graphiques."""
        # 1. EN-TÊTE
        lbl_titre = tk.Label(self.root, text="PILOTAGE MR-25", font=("Impact", 20), bg="#f0f0f0", fg="#333")
        lbl_titre.pack(pady=15)

        # 2. SECTION VITESSE
        frame_speed = tk.LabelFrame(self.root, text="Réglage Puissance", padx=15, pady=10, bg="#f0f0f0")
        frame_speed.pack(fill=tk.X, padx=20, pady=5)

        self.lbl_vitesse = tk.Label(frame_speed, text="Vitesse Cible : 90%", font=("Arial", 12, "bold"), fg="blue",
                                    bg="#f0f0f0")
        self.lbl_vitesse.pack()

        # Slider (0-100)
        self.scale_vitesse = ttk.Scale(frame_speed, from_=0, to=100, orient=tk.HORIZONTAL,
                                       command=self.update_vitesse_lbl)
        self.scale_vitesse.set(90)
        self.scale_vitesse.pack(fill=tk.X, pady=5)

        # 3. SECTION INTELLIGENCE
        frame_auto = tk.LabelFrame(self.root, text="Mode Autonome", padx=15, pady=15, bg="#e6f3ff")
        frame_auto.pack(fill=tk.X, padx=20, pady=15)

        self.btn_auto = tk.Button(frame_auto, text="DÉMARRER MODE COURSE\n(Suivi Couloir & Portes)",
                                  bg="#4CAF50", fg="white", font=("Arial", 11, "bold"), height=2,
                                  command=self.toggle_auto)
        self.btn_auto.pack(fill=tk.X, pady=5)

        # 4. SECTION MANUEL
        frame_man = tk.LabelFrame(self.root, text="Contrôle Manuel (Prioritaire)", padx=15, pady=10, bg="#f0f0f0")
        frame_man.pack(pady=10)

        # Grille de boutons directionnels
        btn_w, btn_h = 8, 2

        # Ligne 0
        tk.Button(frame_man, text="▲", width=btn_w, height=btn_h,
                  command=lambda: self.envoyer_commande("AVANCE")).grid(row=0, column=1, padx=5, pady=5)
        # Ligne 1
        tk.Button(frame_man, text="◄", width=btn_w, height=btn_h,
                  command=lambda: self.envoyer_commande("GAUCHE")).grid(row=1, column=0, padx=5, pady=5)

        tk.Button(frame_man, text="STOP", bg="red", fg="white", width=btn_w, height=btn_h,
                  command=self.stop_urgence).grid(row=1, column=1, padx=5, pady=5)

        tk.Button(frame_man, text="►", width=btn_w, height=btn_h,
                  command=lambda: self.envoyer_commande("DROITE")).grid(row=1, column=2, padx=5, pady=5)
        # Ligne 2
        tk.Button(frame_man, text="▼", width=btn_w, height=btn_h,
                  command=lambda: self.envoyer_commande("RECULE")).grid(row=2, column=1, padx=5, pady=5)

    def _bind_keyboard_commands(self):
        """Association des touches clavier aux commandes."""
        self.root.bind('<KeyPress-z>', lambda e: self.envoyer_commande("AVANCE"))
        self.root.bind('<KeyPress-s>', lambda e: self.envoyer_commande("RECULE"))
        self.root.bind('<KeyPress-q>', lambda e: self.envoyer_commande("GAUCHE"))
        self.root.bind('<KeyPress-d>', lambda e: self.envoyer_commande("DROITE"))

        self.root.bind('<Up>', lambda e: self.envoyer_commande("AVANCE"))
        self.root.bind('<Down>', lambda e: self.envoyer_commande("RECULE"))
        self.root.bind('<Left>', lambda e: self.envoyer_commande("GAUCHE"))
        self.root.bind('<Right>', lambda e: self.envoyer_commande("DROITE"))

        self.root.bind('<space>', lambda e: self.stop_urgence())

    def update_vitesse_lbl(self, val):
        """Callback visuel du slider."""
        v = int(float(val))
        self.lbl_vitesse.config(text=f"Vitesse : {v}%")

    def toggle_auto(self):
        """Bascule entre mode Course et mode Repos."""
        self.mode_auto_actif = not self.mode_auto_actif

        if self.mode_auto_actif:
            self.btn_auto.config(text="⏹ STOP", bg="#ffcccc", fg="black")
            self.envoyer_udp("AUTO_ON")
        else:
            self.btn_auto.config(text="🏁 DÉMARRER", bg="#4CAF50", fg="white")
            self.envoyer_udp("AUTO_OFF")

    def stop_urgence(self):
        """Force l'arrêt et reset l'UI."""
        self.reset_ui_manual()
        self.envoyer_udp("STOP")

    def reset_ui_manual(self):
        """Désactive visuellement le mode auto (appelé si on touche au manuel)."""
        self.mode_auto_actif = False
        self.btn_auto.config(text="DÉMARRER", bg="#4CAF50", fg="white")

    def envoyer_commande(self, cmd):
        """Pour l'envoi manuel (coupe le mode auto)."""
        if self.mode_auto_actif and cmd != "STOP":
            self.reset_ui_manual()

        self.envoyer_udp(cmd)

    def envoyer_udp(self, cmd):
        """Construction du JSON et envoi socket."""
        # On récupère la vitesse actuelle du slider
        payload = {
            "commande": cmd,
            "vitesse": self.scale_vitesse.get()
        }
        print(f"Envoi: {payload}")

        try:
            self.sock.sendto(json.dumps(payload).encode(), (IP_ROBOT, PORT_ROBOT))
        except OSError as e:
            print(f"Erreur transmission UDP: {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = RobotControllerApp(root)
    root.mainloop()