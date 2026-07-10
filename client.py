import socket
import threading
import sys
import os
import time
import re
import tkinter as tk
from tkinter import messagebox, scrolledtext

SERVER = "127.0.0.1"
PORT = 58999
ADDR = (SERVER, PORT)
FORMAT = 'utf-8'
DISCONNECT_MESSAGE = "/quit"

# Regex de nettoyage des balises de couleur ANSI pour l'affichage Tkinter
ANSI_CLEANER = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

class ChatClientGUI:
    def __init__(self):
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        
        self.root = tk.Tk()
        self.root.title("A3 Core Chat - Tkinter Client")
        self.root.geometry("450x600")
        self.root.configure(bg="#202225")
        self.root.resizable(False, False)

        self.bg_dark = "#202225"
        self.bg_chat = "#36393f"
        self.bg_entry = "#40444b"
        self.text_white = "#ffffff"
        self.accent_blue = "#5865F2"
        self.accent_green = "#3ba55d"

        self.build_login_screen()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def build_login_screen(self):
        self.login_frame = tk.Frame(self.root, bg=self.bg_dark)
        self.login_frame.pack(expand=True, fill="both")

        title_label = tk.Label(
            self.login_frame, text="⚡ OnlyChat ⚡", 
            font=("Segoe UI", 18, "bold"), fg=self.accent_blue, bg=self.bg_dark
        )
        title_label.pack(pady=(40, 20))

        sub_label = tk.Label(
            self.login_frame, text="Projet socket python - IIM A3", 
            font=("Segoe UI", 9, "italic"), fg="#b9bbbe", bg=self.bg_dark
        )
        sub_label.pack(pady=(0, 40))

        entry_label = tk.Label(
            self.login_frame, text="Choisir un pseudonyme :", 
            font=("Segoe UI", 11), fg=self.text_white, bg=self.bg_dark
        )
        entry_label.pack(pady=10)

        self.name_entry = tk.Entry(
            self.login_frame, font=("Segoe UI", 12), bg=self.bg_entry, 
            fg=self.text_white, bd=0, insertbackground="white", justify="center"
        )
        self.name_entry.pack(pady=10, ipady=8, ipadx=20)
        self.name_entry.focus()
        
        self.name_entry.bind("<Return>", lambda event: self.connect_to_server())

        connect_btn = tk.Button(
            self.login_frame, text="Rejoindre un Chat", font=("Segoe UI", 10, "bold"),
            bg=self.accent_green, fg=self.text_white, activebackground="#2e854b",
            activeforeground="white", bd=0, cursor="hand2", command=self.connect_to_server
        )
        connect_btn.pack(pady=30, ipady=10, ipadx=20)

    def connect_to_server(self):
        username = self.name_entry.get().strip()
        if not username:
            messagebox.showwarning("Erreur", "Le pseudo ne peut pas être vide.")
            return

        try:
            self.client.connect(ADDR)
            self.client.sendall(username.encode(FORMAT))
            
            self.login_frame.destroy()
            self.build_chat_screen(username)
            
            recv_thread = threading.Thread(target=self.receive_messages)
            recv_thread.daemon = True
            recv_thread.start()
            
        except ConnectionRefusedError:
            messagebox.showerror("Échec", "Serveur introuvable. Lancez 'server.py' d'abord !")

    def build_chat_screen(self, username):
        self.root.geometry("600x650")

        header_frame = tk.Frame(self.root, bg=self.bg_dark, height=50)
        header_frame.pack(fill="x", side="top")
        
        user_info = tk.Label(
            header_frame, text=f"🟢 Connecté en tant que : {username}", 
            font=("Segoe UI", 10, "bold"), fg=self.accent_green, bg=self.bg_dark
        )
        user_info.pack(side="left", padx=15, pady=15)

        self.chat_area = scrolledtext.ScrolledText(
            self.root, wrap=tk.WORD, font=("Segoe UI", 11), 
            bg=self.bg_chat, fg=self.text_white, bd=0, state="disabled"
        )
        self.chat_area.pack(padx=15, pady=10, fill="both", expand=True)

        input_frame = tk.Frame(self.root, bg=self.bg_dark)
        input_frame.pack(fill="x", side="bottom", padx=15, pady=15)

        self.msg_entry = tk.Entry(
            input_frame, font=("Segoe UI", 11), bg=self.bg_entry, 
            fg=self.text_white, bd=0, insertbackground="white"
        )
        self.msg_entry.pack(side="left", fill="x", expand=True, ipady=10, padx=(0, 10))
        self.msg_entry.focus()
        
        self.msg_entry.bind("<Return>", lambda event: self.send_message())

        send_btn = tk.Button(
            input_frame, text="ENVOYER", font=("Segoe UI", 10, "bold"),
            bg=self.accent_blue, fg=self.text_white, activebackground="#4752c4",
            activeforeground="white", bd=0, cursor="hand2", command=self.send_message
        )
        send_btn.pack(side="right", ipady=8, ipadx=15)

    def send_message(self):
        message = self.msg_entry.get().strip()
        if not message:
            return

        self.msg_entry.delete(0, tk.END)

        if message.lower() == "/clear":
            self.chat_area.config(state="normal")
            self.chat_area.delete("1.0", tk.END)
            self.chat_area.config(state="disabled")
            return

        if message.lower() == "/ping":
            start_time = time.time()
            self.client.sendall(message.encode(FORMAT))
            time.sleep(0.05)
            latency = round((time.time() - start_time) * 1000, 2)
            self.append_message_to_area(f"[PING UI] Latence réseau estimée : {latency} ms")
            return

        try:
            self.client.sendall(message.encode(FORMAT))
        except:
            self.append_message_to_area("[ERREUR] Impossible de transmettre le message.")

        if message == DISCONNECT_MESSAGE:
            self.root.quit()

    def receive_messages(self):
        while True:
            try:
                data = self.client.recv(1024)
                if not data:
                    break
                
                raw_msg = data.decode(FORMAT)
                
                if "__TOKEN_QUIT__" in raw_msg:
                    clean_msg = raw_msg.replace("__TOKEN_QUIT__", "").strip()
                    if clean_msg:
                        self.append_message_to_area(ANSI_CLEANER.sub('', clean_msg))
                    break
                
                clean_msg = ANSI_CLEANER.sub('', raw_msg)
                self.append_message_to_area(clean_msg)
                
            except:
                break
        
        self.client.close()
        self.root.destroy()
        sys.exit(0)

    def append_message_to_area(self, message):
        if self.chat_area.winfo_exists():
            self.chat_area.config(state="normal")
            self.chat_area.insert(tk.END, message + "\n")
            self.chat_area.config(state="disabled")
            self.chat_area.yview(tk.END)

    def on_closing(self):
        try:
            self.client.sendall(DISCONNECT_MESSAGE.encode(FORMAT))
        except:
            pass
        self.root.destroy()
        sys.exit(0)

if __name__ == "__main__":
    gui = ChatClientGUI()
    gui.root.mainloop()