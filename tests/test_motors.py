#!/usr/bin/python
import MR25
import time, sys

vitesse:int = 20
tempo:float = 0.5
while vitesse <= 100:
    MR25.motorRight(1,vitesse)
    MR25.motorLeft(1,vitesse)
    time.sleep(tempo)
    vitesse+=10


# MR25.back(vitesse)
time.sleep(tempo)
# MR25.turnRight(vitesse)
# time.sleep(tempo)
# MR25.turnLeft(vitesse)
# time.sleep(tempo)
MR25.motorLeft(0,0)
MR25.motorRight(0,0)
#End of file