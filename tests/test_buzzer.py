import MR25
import time

# --- 1. Définition des fréquences des notes (en Hz) ---
RE4  = 294
MI4  = 330
FA_D4 = 370 # Fa Dièse
SOL4 = 392
LA4  = 440
SI4  = 494
DO5  = 523
RE5  = 587

# --- 2. Configuration du Tempo ---
# Durée d'une noire (un temps) en millisecondes
TEMPO = 400

# Fonction utilitaire pour jouer une note et attendre
def jouer(frequence, duree_ms):
    MR25.buzzer(frequence, duree_ms)
    # On attend la durée de la note + une petite pause pour détacher les notes
    time.sleep(duree_ms / 1000.0)
    time.sleep(0.05) # Petite pause silencieuse entre les notes

# --- 3. La Mélodie (La Marseillaise) ---

# "Al-lons" (Re - Re)
jouer(RE4, int(TEMPO/2))  # Croche
jouer(RE4, int(TEMPO/2))  # Croche

# "en-fants" (Sol - Sol)
jouer(SOL4, TEMPO)        # Noire
jouer(SOL4, TEMPO)        # Noire

# "de la" (La - La)
jouer(LA4, TEMPO)         # Noire
jouer(LA4, TEMPO)         # Noire

# "Pa-tri-" (Re - Si)
jouer(RE5, TEMPO * 2)     # Blanche (note longue)
jouer(SI4, TEMPO)         # Noire

# "e !" (Sol)
jouer(SOL4, int(TEMPO/2)) # Croche

# "Le jour" (Sol - Si)
jouer(SOL4, TEMPO)        # Noire
jouer(SI4, TEMPO)         # Noire

# "de gloire" (La - Re)
jouer(LA4, TEMPO)         # Noire
jouer(RE4, TEMPO)         # Noire

# "est ar-ri-" (Sol - Fa# - Sol)
jouer(SOL4, int(TEMPO * 1.5)) # Noire pointée
jouer(FA_D4, int(TEMPO/2))    # Croche
jouer(SOL4, TEMPO)            # Noire

# "vé !" (La)
jouer(LA4, int(TEMPO * 2))    # Blanche finale