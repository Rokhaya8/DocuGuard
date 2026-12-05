"""Teste le garde-fou sur les chiffres avec des cas connus."""
from docuguard.extract import numbers_are_faithful

preuve_75 = "75 États Membres ont soumis un rapport au Registre des armes classiques de l'ONU, contre 71 l'année précédente"
preuve_depenses = "Totalisant quelque 14,5 milliards de dollars, les dépenses ont diminué par rapport à 2024."

cas = [
    # (élément, preuve, résultat attendu)
    ("75 % des États Membres ont soumis un rapport.", preuve_75, False),
    ("75 États Membres ont soumis un rapport au Registre.", preuve_75, True),
    ("Les dépenses s'élèvent à environ 14,5 milliards de dollars.", preuve_depenses, True),
    ("Les dépenses de 2025 s'élèvent à 14,5 milliards.", preuve_depenses, False),
    ("L'Initiative ONU80 doit se poursuivre.", "3. Soutenir le partage des services.", True),
]

for element, preuve, attendu in cas:
    resultat = numbers_are_faithful(element, preuve)
    statut = "OK " if resultat == attendu else "ÉCHEC"
    print(f"{statut} | attendu {attendu}, obtenu {resultat} | {element}")