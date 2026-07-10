import socket
import threading
import os
import json
import datetime
import time

SERVER = "127.0.0.1"
PORT = 58999
ADDR = (SERVER, PORT)
FORMAT = 'utf-8'
DISCONNECT_MESSAGE = "/quit"
USER_DATA_FILE_NAME = "user_data.json"
TIMEOUT_DURATION = 600.0

RESET = "\033[0m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
GRAY = "\033[90m" 

active_clients = {}
rooms = {"General": []}

json_lock = threading.Lock()

def load_users_file():
    if os.path.exists(USER_DATA_FILE_NAME):
        try:
            with open(USER_DATA_FILE_NAME, "r", encoding=FORMAT) as file:
                return json.load(file)
        except json.JSONDecodeError:
            return []
    return []

def save_users_file(users_list):
    with open(USER_DATA_FILE_NAME, "w", encoding=FORMAT) as file:
        json.dump(users_list, file, indent=4, ensure_ascii=False)

def get_user_profile(username):
    with json_lock:
        users = load_users_file()
        for user in users:
            if user["username"].lower() == username.lower():
                return user
        
        role = "admin" if len(users) == 0 else "user"
        
        new_user = {
            "username": username,
            "role": role,
            "banned": False
        }
        users.append(new_user)
        save_users_file(users)
        return new_user

def update_user_profile(username, key, value):
    with json_lock:
        users = load_users_file()
        for user in users:
            if user["username"].lower() == username.lower():
                user[key] = value
                break
        save_users_file(users)

def broadcast(message, room="General", sender_conn=None):
    timestamp = datetime.datetime.now().strftime("%H:%M:%S")
    formatted_msg = f"{GRAY}[{timestamp}]{RESET} {message}"
    
    target_conns = rooms.get(room, [])
    for conn in target_conns:
        try:
            conn.sendall(formatted_msg.encode(FORMAT))
        except:
            pass

def handle_client(conn, addr):
    print(f"[SERVER] Nouvelle connexion brute : {addr}")
    conn.settimeout(TIMEOUT_DURATION)
    
    username = None
    current_room = "General"
    
    try:
        while True:
            data = conn.recv(1024)
            if not data:
                return
            chosen_name = data.decode(FORMAT).strip()
            
            chosen_name = "".join(c for c in chosen_name if c.isalnum() or c in ['_', '-'])[:15]
            
            if not chosen_name:
                conn.sendall(f"{RED}Pseudo invalide. Réessaye : {RESET}".encode(FORMAT))
                continue
                
            already_online = any(info["username"].lower() == chosen_name.lower() for info in active_clients.values())
            if already_online:
                conn.sendall(f"{RED}Ce pseudo est déjà utilisé actuellement. Réessaye : {RESET}".encode(FORMAT))
                continue
            
            profile = get_user_profile(chosen_name)
            if profile.get("banned", False):
                conn.sendall(f"{RED}Tu es banni de ce serveur. Connexion refusée.{RESET}\n__TOKEN_QUIT__".encode(FORMAT))
                conn.close()
                return
            
            username = profile["username"]
            role = profile["role"]
            break

        active_clients[conn] = {
            "username": username,
            "addr": addr,
            "room": current_room,
            "muted": False,
            "role": role
        }
        rooms["General"].append(conn)
        
        conn.sendall(f"{GREEN}Bienvenue {username} ! Rôle: [{role.upper()}] | Salon: General.{RESET}\nTape /help pour voir les commandes.".encode(FORMAT))
        broadcast(f"{BLUE}➔ {username} a rejoint le salon General !{RESET}", room="General", sender_conn=conn)
        
        while True:
            data = conn.recv(1024)
            if not data:
                break
                
            msg = data.decode(FORMAT).strip()
            if not msg:
                continue
                
            if msg.startswith("/"):
                parts = msg.split(" ", 2)
                cmd = parts[0].lower()
                
                if cmd == "/quit":
                    conn.sendall("__TOKEN_QUIT__".encode(FORMAT))
                    break
                    
                elif cmd == "/help":
                    help_text = (
                        f"\n{YELLOW}--- COMMANDES DISPONIBLES ---{RESET}\n"
                        f"/quit : Se déconnecter\n"
                        f"/nick <nouveau> : Changer de pseudo\n"
                        f"/msg <pseudo> <msg> : Message privé\n"
                        f"/time : Afficher l'heure du serveur\n"
                        f"/ping : Tester la latence\n"
                        f"/create <salon> : Créer un salon\n"
                        f"/join <salon> : Rejoindre un salon\n"
                        f"/leave : Quitter le salon actuel et retourner au Général\n"
                        f"/rooms : Lister les salons actifs\n"
                        f"{RED}--- COMMANDES MODO/ADMIN ---{RESET}\n"
                        f"/kick/ban/mute/unmute <pseudo>\n"
                        f"/setadmin/setmodo/remadmin/remmodo <pseudo>\n"
                    )
                    conn.sendall(help_text.encode(FORMAT))
                    
                elif cmd == "/time":
                    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    conn.sendall(f"{CYAN}[SERVEUR TIME] {now}{RESET}".encode(FORMAT))
                    
                elif cmd == "/ping":
                    conn.sendall("PONG".encode(FORMAT))
                    
                elif cmd == "/nick":
                    if len(parts) < 2:
                        conn.sendall(f"{RED}Usage: /nick <nouveau_pseudo>{RESET}".encode(FORMAT))
                        continue
                    new_nick = "".join(c for c in parts[1] if c.isalnum() or c in ['_', '-'])[:15]
                    if not new_nick or any(info["username"].lower() == new_nick.lower() for info in active_clients.values()):
                        conn.sendall(f"{RED}Pseudo invalide ou déjà pris.{RESET}".encode(FORMAT))
                    else:
                        old_nick = username
                        update_user_profile(old_nick, "username", new_nick)
                        username = new_nick
                        active_clients[conn]["username"] = new_nick
                        conn.sendall(f"{GREEN}Pseudo changé avec succès en : {new_nick}{RESET}".encode(FORMAT))
                        broadcast(f"{YELLOW}• {old_nick} a changé son pseudo en {new_nick}{RESET}", room=current_room)
                        
                elif cmd == "/msg":
                    if len(parts) < 3:
                        conn.sendall(f"{RED}Usage: /msg <pseudo> <message>{RESET}".encode(FORMAT))
                        continue
                    target_name = parts[1]
                    private_msg = parts[2]
                    
                    target_conn = None
                    for c, info in active_clients.items():
                        if info["username"].lower() == target_name.lower():
                            target_conn = c
                            break
                    if target_conn:
                        target_conn.sendall(f"{MAGENTA}[MP de {username}]: {private_msg}{RESET}".encode(FORMAT))
                        conn.sendall(f"{MAGENTA}[MP à {target_name}]: {private_msg}{RESET}".encode(FORMAT))
                    else:
                        conn.sendall(f"{RED}Utilisateur '{target_name}' introuvable ou hors ligne.{RESET}".encode(FORMAT))

                elif cmd == "/create":
                    if len(parts) < 2:
                        conn.sendall(f"{RED}Usage: /create <nom_du_salon>{RESET}".encode(FORMAT))
                        continue
                    r_name = parts[1]
                    if r_name not in rooms:
                        rooms[r_name] = []
                        conn.sendall(f"{GREEN}Salon '{r_name}' créé ! Utilisez /join {r_name} pour y entrer.{RESET}".encode(FORMAT))
                    else:
                        conn.sendall(f"{YELLOW}Ce salon existe déjà.{RESET}".encode(FORMAT))
                        
                elif cmd == "/join":
                    if len(parts) < 2:
                        conn.sendall(f"{RED}Usage: /join <nom_du_salon>{RESET}".encode(FORMAT))
                        continue
                    target_room = parts[1]
                    if target_room in rooms:
                        rooms[current_room].remove(conn)
                        broadcast(f"{RED}⇠ {username} a quitté le salon.{RESET}", room=current_room)
                        
                        current_room = target_room
                        active_clients[conn]["room"] = current_room
                        rooms[current_room].append(conn)
                        
                        conn.sendall(f"{GREEN}Vous avez rejoint le salon: {current_room}{RESET}".encode(FORMAT))
                        broadcast(f"{BLUE}➔ {username} a rejoint le salon !{RESET}", room=current_room, sender_conn=conn)
                    else:
                        conn.sendall(f"{RED}Le salon '{target_room}' n'existe pas. Créez-le avec /create.{RESET}".encode(FORMAT))
                        
                elif cmd == "/leave":
                    if current_room == "General":
                        conn.sendall(f"{YELLOW}Tu es déjà dans le salon principal (General).{RESET}".encode(FORMAT))
                    else:
                        rooms[current_room].remove(conn)
                        broadcast(f"{RED}⇠ {username} a quitté le salon.{RESET}", room=current_room)
                        
                        current_room = "General"
                        active_clients[conn]["room"] = "General"
                        rooms["General"].append(conn)
                        
                        conn.sendall(f"{GREEN}Tu as réintégré le salon General.{RESET}".encode(FORMAT))
                        broadcast(f"{BLUE}➔ {username} est de retour !{RESET}", room="General", sender_conn=conn)
                        
                elif cmd == "/rooms":
                    conn.sendall(f"{CYAN}Salons actifs: {', '.join(rooms.keys())}{RESET}".encode(FORMAT))

                else:
                    my_role = active_clients[conn]["role"]
                    if my_role not in ["mod", "admin"]:
                        conn.sendall(f"{RED}Commande inconnue ou permissions insuffisantes.{RESET}".encode(FORMAT))
                        continue
                        
                    if len(parts) < 2:
                        conn.sendall(f"{RED}Usage: {cmd} <pseudo>{RESET}".encode(FORMAT))
                        continue
                        
                    target_name = parts[1]
                    target_conn = None
                    for c, info in active_clients.items():
                        if info["username"].lower() == target_name.lower():
                            target_conn = c
                            break
                            
                    if cmd == "/kick":
                        if target_conn:
                            try:
                                target_conn.sendall(f"{RED}Tu as été kické par un modérateur.{RESET}\n__TOKEN_QUIT__".encode(FORMAT))
                                target_conn.close()
                            except:
                                pass
                            conn.sendall(f"{GREEN}{target_name} a été kické.{RESET}".encode(FORMAT))
                        else:
                            conn.sendall(f"{RED}Joueur introuvable.{RESET}".encode(FORMAT))
                            
                    elif cmd == "/ban" and my_role == "admin":
                        update_user_profile(target_name, "banned", True)
                        if target_conn:
                            try:
                                target_conn.sendall(f"{RED}Tu as été BANNI définitivement par l'administrateur.{RESET}\n__TOKEN_QUIT__".encode(FORMAT))
                                target_conn.close()
                            except:
                                pass
                        conn.sendall(f"{GREEN}{target_name} a été banni définitivement du JSON.{RESET}".encode(FORMAT))
                        
                    elif cmd == "/mute":
                        if target_conn:
                            active_clients[target_conn]["muted"] = True
                            target_conn.sendall(f"{RED}Tu as été timeout. Tu ne peux plus envoyer de messages.{RESET}".encode(FORMAT))
                            conn.sendall(f"{GREEN}{target_name} est maintenant muté.{RESET}".encode(FORMAT))
                    
                    elif cmd in ["/unmute", "/demute"]:
                        if target_conn:
                            active_clients[target_conn]["muted"] = False
                            target_conn.sendall(f"{GREEN}Tu n'es plus timeout. Tu peux de nouveau parler !{RESET}".encode(FORMAT))
                            conn.sendall(f"{GREEN}{target_name} n'est plus muté.{RESET}".encode(FORMAT))
                        else:
                            conn.sendall(f"{RED}Joueur introuvable.{RESET}".encode(FORMAT))
                            
                    elif cmd == "/setadmin" and my_role == "admin":
                        update_user_profile(target_name, "role", "admin")
                        if target_conn: active_clients[target_conn]["role"] = "admin"
                        conn.sendall(f"{GREEN}{target_name} est maintenant ADMIN.{RESET}".encode(FORMAT))
                        
                    elif cmd == "/setmodo" and my_role == "admin":
                        update_user_profile(target_name, "role", "mod")
                        if target_conn: active_clients[target_conn]["role"] = "mod"
                        conn.sendall(f"{GREEN}{target_name} est maintenant MODÉRATEUR.{RESET}".encode(FORMAT))
                        
                    elif cmd in ["/remadmin", "/remmodo"] and my_role == "admin":
                        update_user_profile(target_name, "role", "user")
                        if target_conn: active_clients[target_conn]["role"] = "user"
                        conn.sendall(f"{GREEN}Rôle de {target_name} réinitialisé à USER.{RESET}".encode(FORMAT))
            
            else:
                if active_clients[conn]["muted"]:
                    conn.sendall(f"{RED}Impossible d'envoyer un message : vous êtes muté.{RESET}".encode(FORMAT))
                else:
                    print(f"[{current_room}][{username}] {msg}")
                    broadcast(f"{CYAN}{username}:{RESET} {msg}", room=current_room, sender_conn=conn)
                    
    except socket.timeout:
        print(f"[SERVER] Timeout atteint pour {addr}.")
        try: conn.sendall(f"{RED}Déconnexion automatique pour inactivité.{RESET}\n__TOKEN_QUIT__".encode(FORMAT))
        except: pass
    except (ConnectionResetError, OSError):
        print(f"[SERVER] Connexion fermée ou joueur déconnecté pour {addr}")
    finally:
        if conn in active_clients:
            user_info = active_clients[conn]
            r = user_info["room"]
            if conn in rooms.get(r, []):
                rooms[r].remove(conn)
            broadcast(f"{RED}⇠ {user_info['username']} a quitté la conversation.{RESET}", room=r)
            del active_clients[conn]
        try:
            conn.close()
        except:
            pass

def start():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        server.bind(ADDR)
    except Exception as e:
        print(f"[SERVER] Erreur critique de liaison au port : {e}")
        return
        
    server.listen()
    print(f"[SERVER] Serveur démarré et à l'écoute sur {ADDR}")

    while True:
        try:
            (conn, addr) = server.accept()
            thread = threading.Thread(target=handle_client, args=(conn, addr))
            thread.daemon = True
            thread.start()
        except KeyboardInterrupt:
            print("\n[SERVER] Fermeture du serveur.")
            break

if __name__ == "__main__":
    start()