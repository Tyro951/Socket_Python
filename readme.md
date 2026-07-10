# ⚡ OnlyChat 


# 🚀 Comment lancer le projet ?

L'application nécessite l'utilisation de **deux terminaux différents** ouverts dans le dossier du projet.

# Étape 1 : Démarrer le Serveur

Ouvre un terminal et lance le script du serveur. Il va s'occuper de gérer la mémoire en tâche de fond, le routage des messages et la base de données.

```bash
python server.py

```


# Étape 2 : Démarrer le(s) Client(s)

Ouvre un ou plusieurs autres terminaux en parallèle et lance l'interface graphique :

```bash
python client.py

```

# 👑 Note Admin :

le premier utilisateur à se connecter sur le chat général est considéré comme admin (créateur.)

---

# 🎮 Guide d'utilisation & Commandes

Une fois ton pseudonyme choisi, tu arrives dans le salon principal nommé **General**. Toutes les commandes commencent par un slash `/`.

# 💬 Commandes Utilisateur (`USER`)

/help : Affiche la liste complète des commandes d'aide dans la fenêtre de chat.
/clear : nettoie localement le chat.
/ping: affiche la latence réseau.
/time : affiche l'heure exact.
/nick <nouveau_pseudo> : change de pseudo
/msg <pseudo> <message> : Envoie un message privé à un utilisateur.

# 🏠 Gestion des Salons (Rooms)

/rooms : Liste tous les salons
/create <nom_du_salon> : crée un salon (room)
/join <nom_du_salon> : Bascule dans une autre room (salon)
/leave : quitte le salon secondaire ou actuel.
/quit : Ferme proprement la connexion réseau et éteint le client.

---

# 🛡️ Commandes de Modération (`MOD` / `ADMIN`)

Les utilisateurs disposant des privilèges nécessaires peuvent taper des commandes de gestion de communauté directement dans la zone de saisie textuelle :

/mute <pseudo> : only Mute l'utilisateur (ne peux plus parler dans le chat)
/unmute <pseudo> : demute l'utilisateur
/kick <pseudo> : Kick un user de la room
/ban <pseudo> : Admin Only Banni un user
/setadmin <pseudo> /setmodo <pseudo> : Admin Only met au grade d'admin / modérateur quelqu'un.
/remadmin <pseudo> /remmodo <pseudo> : Admin Only Rétrograde un modérateur ou un administrateur au rang de user.